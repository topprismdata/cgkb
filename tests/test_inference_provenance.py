"""推理层 provenance 的测试：字段完整性、min-closure 重算自洽、LLM 字段分列。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from inference.provenance import (build_provenance, check_provenance_consistency,
                                  rule_sha256)


def _chain(**over):
    chain = {
        'proof_id': 'PROOF-RB-001-X-0',
        'candidate_id': 'CAND-RB-001-X',
        'rule_id': 'RB-001',
        'rule_version': 1,
        'entity_key': 'X村|Y镇',
        'decision': 'CANDIDATE',
        'abstain_reason': '',
        'premise_ids': ['C-1', 'C-2'],
        'evidence_ids': ['E-1', 'E-2'],
        'minimal_support_set': ['C-1'],
        'derivation_path': ['规则 RB-001 由 C-1 经 E-1 推出 INFERABILITY_GRADE'],
        'premise_grades': {'C-1': 'B', 'C-2': 'C'},
        'rule_cap': 'C',
        'source_family_caps': {},
        'result_grade': 'C',
    }
    chain.update(over)
    return chain


def test_provenance_contains_required_fields():
    prov = build_provenance(_chain(), ledger_sha256='a' * 64)
    for key in ('inference_id', 'candidate_id', 'rule_id', 'rule_version', 'rule_sha256',
                'ledger_sha256', 'engine_version', 'decision', 'abstain_reason',
                'premise_ids', 'evidence_ids', 'derivation_path', 'premise_grades',
                'rule_cap', 'source_family_caps', 'result_grade'):
        assert key in prov, key


def test_premise_ids_and_derivation_path_are_separate():
    prov = build_provenance(_chain(), ledger_sha256='a' * 64)
    assert prov['premise_ids'] == ['C-1', 'C-2']
    assert prov['derivation_path'] and prov['derivation_path'] != prov['premise_ids']


def test_grade_closure_is_recomputed_and_matches():
    prov = build_provenance(_chain(), ledger_sha256='a' * 64)
    # 前提 B/C，规则 cap C → 结论 C
    assert prov['grade_closure_recomputed'] == 'C'
    ok, detail = check_provenance_consistency(prov)
    assert ok, detail


def test_grade_closure_flags_inflated_grade():
    prov = build_provenance(_chain(result_grade='B'), ledger_sha256='a' * 64)
    ok, detail = check_provenance_consistency(prov)
    assert not ok
    assert detail['declared'] == 'B'
    assert detail['recomputed'] == 'C'


def test_llm_source_family_cap_c_forces_grade_down():
    chain = _chain(premise_ids=['C-1'], premise_grades={'C-1': 'B'},
                   source_family_caps={'LLM_INFERENCE': 'C'})
    prov = build_provenance(chain, ledger_sha256='a' * 64)
    assert prov['grade_closure_recomputed'] == 'C'


def test_llm_fields_are_appended_when_present():
    prov = build_provenance(
        _chain(), ledger_sha256='a' * 64,
        llm={'model': 'Qwen3.8-27B-oQ4e-mtp', 'model_artifact_sha': 'm' * 64,
             'omlx_version': '0.1', 'prompt_sha256': 'p' * 64,
             'request_sha256': 'q' * 64, 'response_sha256': 'r' * 64,
             'params': {'temperature': 0}, 'cache_key': 'k' * 64,
             'output_schema_version': '1'},
        gcj02_adapter_version='coordTransform/1.0')
    assert prov['llm_model'] == 'Qwen3.8-27B-oQ4e-mtp'
    assert prov['llm_cache_key'] == 'k' * 64
    assert prov['gcj02_adapter_version'] == 'coordTransform/1.0'


def test_rule_sha256_is_key_order_independent():
    a = {'rule_id': 'RB-001', 'version': 1, 'conditions': []}
    b = {'version': 1, 'conditions': [], 'rule_id': 'RB-001'}
    assert rule_sha256(a) == rule_sha256(b)


def test_abstain_chain_records_reason():
    prov = build_provenance(_chain(decision='ABSTAIN', abstain_reason='UNKNOWN_CONDITION',
                                    result_grade='NOT_EVIDENCE'),
                            ledger_sha256='a' * 64)
    assert prov['decision'] == 'ABSTAIN'
    assert prov['abstain_reason'] == 'UNKNOWN_CONDITION'
