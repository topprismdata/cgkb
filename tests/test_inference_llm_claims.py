"""LLM 通道测试：缓存键七要素、失败状态机、失败不缓存、schema 校验、命中缓存不发请求。

这些测试**不真正调用** oMLX（用 httpx mock 桩替代），保证离线可跑且可复现。
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import httpx
import pytest

from inference import llm_claims
from inference.llm_claims import DEFAULT_MODEL, call_llm, make_cache, warmup
from inference.llm_cache import LLMCache, make_cache_key, sha256_json

def _install_mock(monkeypatch, handler):
    """用 MockTransport 替换 httpx.post。

    注意：顶层 ``httpx.post`` 不接受 ``transport`` 参数，必须走
    ``httpx.Client(transport=...)``；且替换时必须避开自引用（桩内部不再调 httpx.post）。
    """
    client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(llm_claims.httpx, 'post', client.post)


def _cache_key(**over):
    base = {'input_ledger_sha': 'a' * 64, 'object_id': 'X村|Y镇',
            'prompt_sha': 'b' * 64, 'model_artifact_sha': 'c' * 64,
            'omlx_version': 'omlx-1', 'params': {'temperature': 0},
            'output_schema_sha': 'd' * 64}
    base.update(over)
    return make_cache_key(**base)


def test_default_model_is_ornith():
    assert DEFAULT_MODEL == 'Ornith-1.5-35B-A3B-MLX-4bit'


def test_cache_key_changes_with_every_element():
    base = _cache_key()
    for field, value in (('input_ledger_sha', 'e' * 64), ('object_id', 'Z村|镇'),
                          ('prompt_sha', 'f' * 64), ('model_artifact_sha', '0' * 64),
                          ('omlx_version', 'omlx-2'),
                          ('params', {'temperature': 1}), ('output_schema_sha', '1' * 64)):
        assert _cache_key(**{field: value}) != base, field


def test_cache_roundtrip(tmp_path):
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    key = _cache_key()
    assert cache.get(key) is None
    cache.put(key, {'payload': {'ok': True}, 'response_sha256': 'x' * 64},
              model=DEFAULT_MODEL, object_id='X', prompt_sha='b' * 64,
              request_sha='r' * 64, response_sha='x' * 64, params={'temperature': 0})
    hit = cache.get(key)
    assert hit['payload'] == {'ok': True}
    assert cache.stats()['cached_responses'] == 1


def test_failure_is_not_cached_as_success(tmp_path):
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    key = _cache_key()
    cache.record_failure(key, 'HTTP_429', 'rate limited')
    assert cache.get(key) is None
    assert cache.stats()['recorded_failures'] == 1
    assert cache.stats()['cached_responses'] == 0


def _mock_response(monkeypatch, status_code=200, content='{"ok": true}', model=DEFAULT_MODEL):
    def handler(request):
        return httpx.Response(status_code=status_code, json={
            'model': model,
            'choices': [{'message': {'content': content}}],
        })
    transport = httpx.MockTransport(handler)
    _install_mock(monkeypatch, handler)


def test_successful_call_is_cached_and_second_call_hits_cache(tmp_path, monkeypatch):
    calls = {'n': 0}

    def handler(request):
        calls['n'] += 1
        return httpx.Response(status_code=200, json={
            'model': DEFAULT_MODEL,
            'choices': [{'message': {'content': '{"ok": true}'}}],
        })

    _install_mock(monkeypatch, handler)

    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r1 = call_llm('prompt', cache=cache, cache_key=_cache_key(), model=DEFAULT_MODEL)
    assert r1['abstain'] is False
    assert r1['payload'] == {'ok': True}
    assert calls['n'] == 1

    r2 = call_llm('prompt', cache=cache, cache_key=_cache_key(), model=DEFAULT_MODEL)
    assert r2['cache_hit'] is True
    assert calls['n'] == 1, '缓存命中不得再发网络请求'


@pytest.mark.parametrize('status,expect', [
    (429, 'HTTP_429'), (500, 'HTTP_5XX'), (503, 'HTTP_5XX'), (400, 'CONNECTION_FAILED'),
])
def test_http_failures_map_to_abstain_codes(tmp_path, monkeypatch, status, expect):
    def handler(request):
        return httpx.Response(status_code=status, json={})
    _install_mock(monkeypatch, handler)
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r = call_llm('p', cache=cache, cache_key=_cache_key())
    assert r['abstain'] is True
    assert r['abstain_code'] == expect
    assert cache.get(_cache_key()) is None


def test_invalid_json_abstains(tmp_path, monkeypatch):
    def handler(request):
        return httpx.Response(status_code=200, json={
            'model': DEFAULT_MODEL,
            'choices': [{'message': {'content': 'not json'}}],
        })
    _install_mock(monkeypatch, handler)
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r = call_llm('p', cache=cache, cache_key=_cache_key())
    assert r['abstain'] is True
    assert r['abstain_code'] == 'INVALID_JSON'


def test_schema_violation_abstains(tmp_path, monkeypatch):
    schema = {'type': 'object', 'required': ['verdict'],
              'properties': {'verdict': {'type': 'string'}}}
    def handler(request):
        return httpx.Response(status_code=200, json={
            'model': DEFAULT_MODEL,
            'choices': [{'message': {'content': '{"other": 1}'}}],
        })
    _install_mock(monkeypatch, handler)
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r = call_llm('p', cache=cache, cache_key=_cache_key(), schema=schema)
    assert r['abstain'] is True
    assert r['abstain_code'] == 'SCHEMA_INVALID'


def test_unknown_evidence_id_abstains(tmp_path, monkeypatch):
    def handler(request):
        return httpx.Response(status_code=200, json={
            'model': DEFAULT_MODEL,
            'choices': [{'message': {'content': '{"evidence_ids": ["E-999"]}'}}],
        })
    _install_mock(monkeypatch, handler)
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r = call_llm('p', cache=cache, cache_key=_cache_key(), known_evidence_ids=['E-1'])
    assert r['abstain'] is True
    assert r['abstain_code'] == 'UNKNOWN_EVIDENCE_ID'


def test_model_mismatch_abstains(tmp_path, monkeypatch):
    def handler(request):
        return httpx.Response(status_code=200, json={
            'model': 'some-other-model',
            'choices': [{'message': {'content': '{"ok": true}'}}],
        })
    _install_mock(monkeypatch, handler)
    cache = make_cache(str(tmp_path / 'llm.sqlite3'))
    r = call_llm('p', cache=cache, cache_key=_cache_key())
    assert r['abstain'] is True
    assert r['abstain_code'] == 'MODEL_MISMATCH'


def test_warmup_returns_structured_result(monkeypatch):
    def handler(request):
        return httpx.Response(status_code=200, json={
            'model': DEFAULT_MODEL, 'choices': [{'message': {'content': '{"ok":true}'}}]})
    _install_mock(monkeypatch, handler)
    res = warmup()
    assert res['ok'] is True
    assert res['model'] == DEFAULT_MODEL
