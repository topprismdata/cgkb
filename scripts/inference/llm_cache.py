"""LLM 调用缓存（SQLite 标准库；GPT 组件 7 裁决：缓存用 sqlite3，不引入 DiskCache）。

缓存键**不能**只含 prompt 哈希——必须同时绑定：输入账本哈希、对象 id、prompt 哈希、
模型工件哈希、oMLX 版本、参数哈希、输出 schema 版本。否则换模型权重或规则输入后，
可能错误复用旧结果。

同时遵循两条纪律：
- 失败**不得**缓存成成功的模型响应（失败只写运行日志，不进缓存表）；
- 缓存命中即**不发起网络调用**，保证推理管线重跑字节可复现（IN08 / IN11）。
"""

import hashlib
import json
import os
import sqlite3

CACHE_SCHEMA_VERSION = 'r12-llm-cache/1'


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def sha256_json(obj):
    return sha256_text(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':')))


def make_cache_key(*, input_ledger_sha, object_id, prompt_sha, model_artifact_sha,
                    omlx_version, params, output_schema_sha):
    """构造缓存键（GPT 指定的七要素）。

    Args:
        input_ledger_sha: 输入冻结账本哈希。
        object_id: 推理对象 id。
        prompt_sha: prompt 哈希。
        model_artifact_sha: 模型工件哈希。
        omlx_version: oMLX 服务版本标识。
        params: 解码参数（字典）。
        output_schema_sha: 输出 schema 哈希。

    Returns:
        64 位十六进制字符串。
    """
    payload = {
        'cache_schema_version': CACHE_SCHEMA_VERSION,
        'input_ledger_sha': input_ledger_sha,
        'object_id': object_id,
        'prompt_sha': prompt_sha,
        'model_artifact_sha': model_artifact_sha,
        'omlx_version': omlx_version,
        'params_sha': sha256_json(params),
        'output_schema_sha': output_schema_sha,
    }
    return sha256_json(payload)


class LLMCache:
    """SQLite 缓存（键 → 成功响应）。"""

    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_db()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._conn() as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS llm_cache (
                                cache_key TEXT PRIMARY KEY,
                                model TEXT,
                                object_id TEXT,
                                prompt_sha TEXT,
                                request_sha TEXT,
                                response_sha TEXT,
                                params_json TEXT,
                                payload_json TEXT,
                                created_at TEXT
                            )''')
            conn.execute('''CREATE TABLE IF NOT EXISTS llm_failures (
                                cache_key TEXT PRIMARY KEY,
                                failure_code TEXT,
                                detail TEXT,
                                created_at TEXT
                            )''')

    def get(self, cache_key):
        """命中返回 payload；未命中返回 None。"""
        with self._conn() as conn:
            row = conn.execute('SELECT payload_json FROM llm_cache WHERE cache_key = ?',
                                (cache_key,)).fetchone()
        if not row:
            return None
        return json.loads(row[0])

    def put(self, cache_key, payload, *, model=None, object_id=None, prompt_sha=None,
            request_sha=None, response_sha=None, params=None):
        """写入成功响应。失败不得走这个入口。"""
        from datetime import datetime, timezone
        with self._conn() as conn:
            conn.execute(
                'INSERT OR REPLACE INTO llm_cache '
                '(cache_key, model, object_id, prompt_sha, request_sha, response_sha, '
                ' params_json, payload_json, created_at) VALUES (?,?,?,?,?,?,?,?,?)',
                (cache_key, model, object_id, prompt_sha, request_sha, response_sha,
                 json.dumps(params or {}, ensure_ascii=False, sort_keys=True),
                 json.dumps(payload, ensure_ascii=False),
                 datetime.now(timezone.utc).isoformat(timespec='seconds')))

    def record_failure(self, cache_key, failure_code, detail=''):
        """记录失败（**不**写入成功缓存表，避免把失败伪装成成功响应）。"""
        from datetime import datetime, timezone
        with self._conn() as conn:
            conn.execute(
                'INSERT OR REPLACE INTO llm_failures (cache_key, failure_code, detail, created_at) '
                'VALUES (?,?,?,?)',
                (cache_key, failure_code, str(detail)[:500],
                 datetime.now(timezone.utc).isoformat(timespec='seconds')))

    def stats(self):
        with self._conn() as conn:
            hits = conn.execute('SELECT COUNT(*) FROM llm_cache').fetchone()[0]
            fails = conn.execute('SELECT COUNT(*) FROM llm_failures').fetchone()[0]
        return {'cached_responses': hits, 'recorded_failures': fails}
