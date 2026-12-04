"""推理运行协议：只读边界、运行状态（VALID / INVALID）与 manifest。

GPT 第十一轮裁决的硬要求：

1. 推理运行时先记录冻结工件 SHA256，只读加载冻结输入；
2. 在**独立输出目录**执行，不写入 ``build-output/changsha-rural-preflight-r01/``；
3. 产出后再算一次冻结工件 SHA256——任一变化则整轮标记为 ``INVALID``，
   **所有推理结论作废**（注意：``INVALID`` 是运行完整性失败，与单个判断证据不足的
   ``ABSTAIN`` 是两件事，不可混用）；
4. manifest 同时记录**文件字节哈希**与 **RFC 8785 规范化 JSON 内容哈希**——
   二者含义不同，不得混用（R12 冻结工件继续使用原字节级 SHA256 口径，历史哈希不变）。

本模块无网络访问、无 LLM 调用、无副作用（除显式写文件）。
"""

import hashlib
import json
import os
from datetime import datetime, timezone

import rfc8785

ENGINE_VERSION = 'inference-engine/0.1.0'
MANIFEST_SCHEMA_VERSION = 'r12-inference-manifest/1'

# 冻结层工件（只读）。路径相对仓库根。
FROZEN_ARTIFACTS = (
    'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json',
    'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-validation-v3.4.json',
    'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-semantic-diff-v3.3-v3.4.json',
    'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-content-digest-v3.4.json',
    'build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.8.json',
    'build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.8-validation.json',
)

# 推理产物输出根目录（与冻结层分离）。
INFERENCE_OUTPUT_ROOT = 'build-output/r12-inference'
RUNS_SUBDIR = 'runs'
MANIFEST_DIR = 'manifests'


def byte_sha256(path):
    """文件字节级 SHA256（与 R12 冻结线口径一致）。"""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def jcs_sha256(obj):
    """RFC 8785 规范化 JSON 后的内容哈希（与字节哈希不同口径，不得混用）。"""
    return hashlib.sha256(rfc8785.dumps(obj)).hexdigest()


def snapshot_frozen(root, paths=FROZEN_ARTIFACTS):
    """记录冻结工件的字节哈希快照。

    Args:
        root: 仓库根目录。
        paths: 相对路径元组。

    Returns:
        {相对路径: sha256}
    """
    return {p: byte_sha256(os.path.join(root, p)) for p in paths}


def verify_frozen(before, after):
    """比对两次快照。

    Returns:
        (是否一致, 差异明细列表)
    """
    violations = []
    for path in sorted(set(before) | set(after)):
        b = before.get(path)
        a = after.get(path)
        if b is None:
            violations.append({'path': path, 'reason': 'missing_in_before', 'before': None, 'after': a})
        elif a is None:
            violations.append({'path': path, 'reason': 'missing_in_after', 'before': b, 'after': None})
        elif b != a:
            violations.append({'path': path, 'reason': 'hash_changed', 'before': b, 'after': a})
    return (not violations), violations


def resolve_run_status(frozen_ok, gates_ok, output_schema_ok):
    """综合判定运行状态。

    冻结哈希变化 / 门禁失败 / 输出不合 schema → ``INVALID``（整轮作废）。
    """
    if not frozen_ok:
        return 'INVALID'
    if not gates_ok:
        return 'INVALID'
    if not output_schema_ok:
        return 'INVALID'
    return 'VALID'


def make_run_id(now=None):
    """生成运行 ID（UTC 时间戳 + 短随机后缀，仅用于目录命名，不参与哈希口径）。"""
    now = now or datetime.now(timezone.utc)
    return now.strftime('%Y%m%dT%H%M%SZ')


def resolve_run_dir(root, run_id):
    """推理运行输出目录（独立于冻结层）。"""
    return os.path.join(root, INFERENCE_OUTPUT_ROOT, RUNS_SUBDIR, run_id)


def write_manifest(root, run_id, *, run_status, frozen_before, frozen_after,
                   frozen_violations, artifacts, gates_summary, engine_version=ENGINE_VERSION,
                   extra=None):
    """写 manifest（独立文件，不改动被冻结工件字节）。

    Args:
        artifacts: {相对路径: 内容对象}——用于同时计算字节哈希与 JCS 内容哈希。

    Returns:
        manifest dict（同时写盘）。
    """
    entries = {}
    for rel, content in artifacts.items():
        abs_path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, 'w', encoding='utf-8') as f:
            json.dump(content, f, ensure_ascii=False, indent=1)
        entries[rel] = {
            'byte_sha256': byte_sha256(abs_path),
            'content_sha256_jcs': jcs_sha256(content),
            'bytes': os.path.getsize(abs_path),
        }

    manifest = {
        'gate_id': 'R12-INFERENCE-MANIFEST',
        'manifest_schema_version': MANIFEST_SCHEMA_VERSION,
        'run_id': run_id,
        'run_status': run_status,
        'engine_version': engine_version,
        'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'frozen_artifacts': {
            'before': frozen_before,
            'after': frozen_after,
            'unchanged': not frozen_violations,
            'violations': frozen_violations,
        },
        'artifacts': entries,
        'gates': gates_summary,
        'hash_conventions': {
            'byte_sha256': '文件字节级 SHA256（与 R12 冻结工件口径一致）',
            'content_sha256_jcs': 'RFC 8785 规范化 JSON 内容哈希（与字节哈希含义不同，不得混用）',
        },
    }
    if extra:
        manifest.update(extra)

    mdir = os.path.join(root, MANIFEST_DIR)
    os.makedirs(mdir, exist_ok=True)
    mpath = os.path.join(mdir, f'{run_id}.manifest.json')
    with open(mpath, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    manifest['manifest_path'] = os.path.relpath(mpath, root)
    manifest['manifest_sha256'] = byte_sha256(mpath)
    return manifest
