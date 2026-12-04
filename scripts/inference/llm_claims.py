"""LLM 推断通道（本地 oMLX，OpenAI 兼容 /chat/completions）。

GPT 第十一轮裁决（组件 7）：

- HTTP 用 httpx；缓存用 sqlite3；输出校验用 jsonschema；**不配置自动重试**；
- 模型预热与正式推理**分开**；首次加载的读取超时必须大于实测冷启动时间并留余量；
- 失败状态机（9 种）一律 **ABSTAIN**，不得缓存成成功响应；
- LLM 结论**封顶 C 级**，且只能作**推断级前提**（观察级规则拒用 → 弃权）。

默认推理模型：**Ornith-1.5-35B-A3B-MLX-4bit**（用户 2026-12-04 指定）。
"""

import json
import os

import httpx

from inference.llm_cache import LLMCache, make_cache_key, sha256_json, sha256_text

DEFAULT_MODEL = 'Ornith-1.5-35B-A3B-MLX-4bit'
DEFAULT_BASE_URL = 'http://localhost:8000/v1'
DEFAULT_API_KEY = '12345678'

# 失败状态机（GPT 组件 7 表）：全部 → ABSTAIN。
FAILURE_CODES = {
    'HTTP_429': 'HTTP 429（配额/限流）→ 不重试',
    'HTTP_5XX': 'HTTP 5xx → 不重试',
    'CONNECTION_FAILED': '连接失败 → 不重试',
    'TIMEOUT': '超时 → 不重试',
    'INVALID_JSON': '模型输出不是合法 JSON',
    'SCHEMA_INVALID': '输出未通过 schema 校验',
    'UNKNOWN_EVIDENCE_ID': '引用了不存在的 evidence id',
    'MODEL_MISMATCH': '返回的模型标识与请求不符',
    'OUTPUT_SCHEMA_VERSION_MISMATCH': '输出 schema 版本不符',
}

DEFAULT_PARAMS = {'temperature': 0, 'seed': 1234, 'max_tokens': 2048}


def build_request(model, messages, params=None):
    """构造请求体与哈希（不含 API key）。"""
    params = dict(DEFAULT_PARAMS if params is None else params)
    body = {'model': model, 'messages': messages, **params}
    return body, sha256_json(body)


def warmup(base_url=DEFAULT_BASE_URL, api_key=DEFAULT_API_KEY, model=DEFAULT_MODEL,
           timeout=1800.0):
    """模型预热（与正式推理分开）。

    Returns:
        {'ok': bool, 'latency_s': float, 'error': str|None}
    """
    import time
    body, _ = build_request(model, [{'role': 'user', 'content': '只回答 JSON: {"ok":true}'}],
                             {**DEFAULT_PARAMS, 'max_tokens': 32})
    t0 = time.time()
    try:
        r = httpx.post(f'{base_url}/chat/completions', json=body,
                       headers={'Authorization': f'Bearer {api_key}'},
                       timeout=httpx.Timeout(timeout, connect=10.0))
        r.raise_for_status()
        data = r.json()
        return {'ok': True, 'latency_s': round(time.time() - t0, 2), 'error': None,
                'model': data.get('model')}
    except Exception as e:  # 预热失败不算推理失败，但必须记录
        return {'ok': False, 'latency_s': round(time.time() - t0, 2),
                'error': f'{type(e).__name__}: {str(e)[:200]}'}


def call_llm(prompt, *, model=DEFAULT_MODEL, base_url=DEFAULT_BASE_URL,
             api_key=DEFAULT_API_KEY, params=None, cache=None, cache_key=None,
             schema=None, known_evidence_ids=None, timeout=1800.0,
             input_ledger_sha=None, object_id=None, model_artifact_sha=None,
             omlx_version=None, output_schema_sha=None):
    """调用 LLM 并按失败状态机返回。

    Returns:
        {
          'abstain': bool,
          'abstain_code': str,      # '' 或 FAILURE_CODES 的键
          'abstain_reason': str,
          'payload': dict|None,     # 通过校验时的结构化输出
          'llm_model': str,
          'llm_cache_key': str,
          'prompt_sha256': str,
          'request_sha256': str,
          'response_sha256': str,
          'params': dict,
          'cache_hit': bool,
        }
    """
    params = dict(DEFAULT_PARAMS if params is None else params)
    messages = [{'role': 'user', 'content': prompt}]
    body, request_sha = build_request(model, messages, params)
    prompt_sha = sha256_text(prompt)

    key = cache_key or make_cache_key(
        input_ledger_sha=input_ledger_sha or '', object_id=object_id or '',
        prompt_sha=prompt_sha, model_artifact_sha=model_artifact_sha or '',
        omlx_version=omlx_version or '', params=params,
        output_schema_sha=output_schema_sha or '')

    # 1) 缓存优先：命中即不发网络请求（保证重跑可复现）
    if cache is not None:
        hit = cache.get(key)
        if hit is not None:
            return {'abstain': False, 'abstain_code': '', 'abstain_reason': '',
                    'payload': hit.get('payload'), 'llm_model': model,
                    'llm_cache_key': key, 'prompt_sha256': prompt_sha,
                    'request_sha256': request_sha,
                    'response_sha256': hit.get('response_sha256'),
                    'params': params, 'cache_hit': True,
                    'model_artifact_sha': model_artifact_sha,
                    'omlx_version': omlx_version,
                    'output_schema_version': output_schema_sha}

    def fail(code, detail=''):
        if cache is not None:
            cache.record_failure(key, code, detail)
        return {'abstain': True, 'abstain_code': code,
                'abstain_reason': FAILURE_CODES.get(code, code) + (f'：{detail}' if detail else ''),
                'payload': None, 'llm_model': model, 'llm_cache_key': key,
                'prompt_sha256': prompt_sha, 'request_sha256': request_sha,
                'response_sha256': None, 'params': params, 'cache_hit': False,
                'model_artifact_sha': model_artifact_sha, 'omlx_version': omlx_version,
                'output_schema_version': output_schema_sha}

    # 2) 网络调用（不重试）
    try:
        r = httpx.post(f'{base_url}/chat/completions', json=body,
                       headers={'Authorization': f'Bearer {api_key}'},
                       timeout=httpx.Timeout(timeout, connect=10.0))
    except httpx.TimeoutException as e:
        return fail('TIMEOUT', str(e)[:160])
    except httpx.HTTPError as e:
        return fail('CONNECTION_FAILED', str(e)[:160])
    except Exception as e:
        return fail('CONNECTION_FAILED', f'{type(e).__name__}: {str(e)[:160]}')

    if r.status_code == 429:
        return fail('HTTP_429', f'status={r.status_code}')
    if r.status_code >= 500:
        return fail('HTTP_5XX', f'status={r.status_code}')
    if r.status_code >= 400:
        return fail('CONNECTION_FAILED', f'status={r.status_code}')

    try:
        data = r.json()
    except Exception as e:
        return fail('INVALID_JSON', f'response not json: {str(e)[:120]}')

    if data.get('model') and data.get('model') != model:
        return fail('MODEL_MISMATCH', f"got {data.get('model')}")

    content = ((data.get('choices') or [{}])[0].get('message') or {}).get('content') or ''
    response_sha = sha256_text(content)

    # 3) 输出校验：JSON → schema → evidence id
    try:
        payload = json.loads(content)
    except Exception as e:
        return fail('INVALID_JSON', f'{type(e).__name__}: {str(e)[:120]}')

    if schema is not None:
        from jsonschema import Draft202012Validator
        errors = sorted(Draft202012Validator(schema).iter_errors(payload),
                        key=lambda e: e.path)
        if errors:
            return fail('SCHEMA_INVALID', '; '.join(e.message for e in errors)[:200])

    if known_evidence_ids is not None:
        cited = set()
        def _walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in ('evidence_ids', 'evidence_id') and isinstance(v, list):
                        cited.update(x for x in v if isinstance(x, str))
                    elif k == 'evidence_id' and isinstance(v, str):
                        cited.add(v)
                    else:
                        _walk(v)
            elif isinstance(node, list):
                for x in node:
                    _walk(x)
        _walk(payload)
        unknown = sorted(cited - set(known_evidence_ids))
        if unknown:
            return fail('UNKNOWN_EVIDENCE_ID', ','.join(unknown[:5]))

    result = {'abstain': False, 'abstain_code': '', 'abstain_reason': '',
              'payload': payload, 'llm_model': model, 'llm_cache_key': key,
              'prompt_sha256': prompt_sha, 'request_sha256': request_sha,
              'response_sha256': response_sha, 'params': params, 'cache_hit': False,
              'model_artifact_sha': model_artifact_sha, 'omlx_version': omlx_version,
              'output_schema_version': output_schema_sha}

    # 4) 成功才入缓存
    if cache is not None:
        cache.put(key, {'payload': payload, 'response_sha256': response_sha},
                  model=model, object_id=object_id, prompt_sha=prompt_sha,
                  request_sha=request_sha, response_sha=response_sha, params=params)
    return result


def make_cache(db_path):
    """构造 SQLite 缓存实例。"""
    return LLMCache(db_path)
