"""推理层 provenance：每条 proof chain 的可复核来源记录。

GPT 第十一轮裁决（组件 8）：不需要完整 W3C PROV 序列化，但**确定性推理的 provenance
不能只有 LLM 字段**。每条链至少记录：

``inference_id`` / ``candidate_id`` / ``rule_id`` / ``rule_version`` / ``rule_sha256`` /
``ledger_sha256`` / ``premise_ids`` / ``evidence_ids`` / ``derivation_path`` /
``premise_grades`` / ``rule_cap`` / ``source_family_caps`` / ``result_grade`` /
``decision`` / ``abstain_reason`` / ``engine_version``

其中 ``premise_ids`` 回答「用了什么」，``derivation_path`` 回答「如何从这些前提推出来」，
两者**不可合并**（GPT 明确要求分列）。
LLM 路径追加 ``llm_model`` / ``model_artifact_sha`` / ``omlx_version`` / ``prompt_sha256`` /
``request_sha256`` / ``response_sha256`` / ``params`` / ``llm_cache_key`` /
``output_schema_version``；涉及空间时追加 ``gcj02_adapter_version``。
"""

import hashlib

from inference.grade import grade_min

ENGINE_VERSION = 'inference-engine/0.1.0'
PROVENANCE_SCHEMA_VERSION = 'r12-inference-provenance/1'

# 来源族 → 行政证据等级上限（只在这里定义一次；LLM 来源族恒为 C）。
SOURCE_FAMILY_CAPS = {
    'LLM_INFERENCE': 'C',
}

# 前提顺序敏感的字段（premise_grades 等）必须用稳定顺序序列化。
def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def rule_sha256(rule):
    """规则文件的稳定哈希（按规范化 JSON 计算，与磁盘字节哈希口径不同，需注明）。"""
    import json
    return sha256_text(json.dumps(rule, ensure_ascii=False, sort_keys=True,
                                  separators=(',', ':')))


def build_provenance(chain, *, ledger_sha256, rule=None, engine_version=ENGINE_VERSION,
                     llm=None, gcj02_adapter_version=None):
    """为一条 proof chain 构造 provenance 记录。

    Args:
        chain: 执行器产出的链（至少含 premise_ids / evidence_ids / premise_grades /
               rule_id / rule_version / rule_cap / source_family_caps / result_grade /
               decision / abstain_reason / derivation_path / minimal_support_set）。
        rule: 规则对象（可选，用于算 rule_sha256）。
        llm: LLM 调用记录（可选）。
        gcj02_adapter_version: 空间适配器版本（涉及空间推导时必填）。

    Returns:
        provenance dict。
    """
    premise_ids = list(chain.get('premise_ids') or chain.get('premises') or [])
    premise_grades = dict(chain.get('premise_grades') or {})
    source_caps = dict(chain.get('source_family_caps') or {})

    caps = [chain.get('rule_cap')] if chain.get('rule_cap') else []
    caps.extend(source_caps.values())
    caps.extend([SOURCE_FAMILY_CAPS['LLM_INFERENCE']] if source_caps.get('LLM_INFERENCE') else [])
    grades = [premise_grades[p] for p in premise_ids if p in premise_grades]
    closure_grade = grade_min(grades + caps) if (grades or caps) else 'NOT_EVIDENCE'

    prov = {
        'provenance_schema_version': PROVENANCE_SCHEMA_VERSION,
        'inference_id': chain.get('proof_id') or chain.get('inference_id'),
        'candidate_id': chain.get('candidate_id'),
        'rule_id': chain.get('rule_id'),
        'rule_version': chain.get('rule_version'),
        'rule_sha256': rule_sha256(rule) if rule is not None else None,
        'ledger_sha256': ledger_sha256,
        'engine_version': engine_version,
        'decision': chain.get('decision') or ('ABSTAIN' if chain.get('abstain') else 'CANDIDATE'),
        'abstain_reason': chain.get('abstain_reason', ''),
        'premise_ids': premise_ids,
        'evidence_ids': list(chain.get('evidence_ids') or []),
        'minimal_support_set': list(chain.get('minimal_support_set') or []),
        'derivation_path': list(chain.get('derivation_path') or []),
        'premise_grades': premise_grades,
        'rule_cap': chain.get('rule_cap'),
        'source_family_caps': source_caps,
        'result_grade': chain.get('result_grade'),
        'grade_closure_recomputed': closure_grade,
    }
    if llm:
        prov.update({
            'llm_model': llm.get('model'),
            'model_artifact_sha': llm.get('model_artifact_sha'),
            'omlx_version': llm.get('omlx_version'),
            'prompt_sha256': llm.get('prompt_sha256'),
            'request_sha256': llm.get('request_sha256'),
            'response_sha256': llm.get('response_sha256'),
            'params': llm.get('params'),
            'llm_cache_key': llm.get('cache_key'),
            'output_schema_version': llm.get('output_schema_version'),
        })
    if gcj02_adapter_version:
        prov['gcj02_adapter_version'] = gcj02_adapter_version
    return prov


def check_provenance_consistency(prov):
    """校验 provenance 自洽：重算的 min-closure 必须等于记录的 result_grade。

    Returns:
        (是否自洽, 差异说明)
    """
    declared = prov.get('result_grade')
    recomputed = prov.get('grade_closure_recomputed')
    if declared == recomputed:
        return True, {}
    return False, {'declared': declared, 'recomputed': recomputed}
