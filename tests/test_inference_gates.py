"""推理层门禁 IN01–IN14 的测试。

门禁把"人工核对"变成 14 条编号代码断言；每条断言只读 ctx，
缺 ctx 键即判定为"该项无法证明" → FAIL。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from inference.gates import run_gates


def _claim(**overrides):
    """构造一条默认合法的 inference_claim。"""
    claim = {
        'inference_id': 'INF-RB-001-1',
        'rule_id': 'RB-001',
        'rule_version': 1,
        'premise_class': 'OBSERVATION',
        'entity_key': 'X村|Y镇',
        'premises': ['C-1'],
        'premise_grades': {'C-1': 'B'},
        'conclusion': {
            'predicate': 'INFERABILITY_GRADE',
            'statement': 'X村|Y镇 可推断性分级为 PARTIALLY_INFERABLE',
            'subject_entity_key': 'X村|Y镇',
            'grade': 'C',
        },
        'derived_grade_cap': 'C',
        'derived_grade': 'C',
        'decision': 'CANDIDATE',
        'abstain_code': '',
        'result_grade': 'C',
        'abstain_reason': '',
        'premise_evidence_families': {'C-1': 'ADMIN_LIST'},
        'proof_id': 'PROOF-RB-001-1',
        'candidate_id': 'CAND-RB-001-1',
        'decision': 'CANDIDATE',
    }
    claim.update(overrides)
    return claim


def _ctx(claims=None, **overrides):
    """构造一份默认全部通过的 ctx。"""
    ctx = {
        'rules': [{'rule_id': 'RB-001', 'version': 1}],
        'rules_schema_valid': True,
        'claims': [_claim()] if claims is None else claims,
        'prohibition_violations': [],
        'coverage_matrix': [{'rule_id': 'RB-001', 'n_matched': 1, 'n_abstained': 0}],
        'reproducible': True,
        'run1_digest': 'digest-abc',
        'run2_digest': 'digest-abc',
        'counterfactual_ok': True,
        'counterfactual_detail': {'n_cases': 3},
        'frozen_before': {'r12-entity-status-ledger-v3.4.json': 'sha-a'},
        'frozen_after': {'r12-entity-status-ledger-v3.4.json': 'sha-a'},
        'frozen_unchanged': True,
        'llm_cache_ok': True,
        'llm_detail': {'n_calls': 0},
        'entity_layer_unchanged': True,
        'tri_state_ok': True,
        'chains_not_merged': True,
        'n_entities': 15,
    }
    ctx.update(overrides)
    return ctx


def _check(result, check_id):
    for c in result['checks']:
        if c['check_id'] == check_id:
            return c
    raise AssertionError(f'缺少门禁 {check_id}')


def test_run_gates_returns_fourteen_checks_and_self_consistent_summary():
    result = run_gates(_ctx())
    assert len(result['checks']) == 14
    assert [c['check_id'] for c in result['checks']] == [f'IN{i:02d}' for i in range(1, 15)]
    summary = result['summary']
    assert summary['n_checks'] == 14
    assert summary['pass'] + summary['fail'] == 14
    assert summary['pass'] == sum(1 for c in result['checks'] if c['status'] == 'PASS')
    assert summary['fail'] == sum(1 for c in result['checks'] if c['status'] == 'FAIL')
    assert summary['failed_check_ids'] == [c['check_id'] for c in result['checks']
                                          if c['status'] == 'FAIL']


def test_all_gates_pass_on_satisfied_context():
    result = run_gates(_ctx())
    assert result['summary']['fail'] == 0
    assert result['summary']['failed_check_ids'] == []


def test_in03_rejects_grade_above_minimum_premise_grade():
    claim = _claim(premise_grades={'C-1': 'D'}, derived_grade='C')
    result = run_gates(_ctx(claims=[claim]))
    check = _check(result, 'IN03')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in03_rejects_grade_above_rule_cap():
    """v2 语义：结论等级用 result_grade，规则封顶用 rule_cap。"""
    claim = _claim(premise_grades={'C-1': 'A'}, result_grade='B', rule_cap='C')
    result = run_gates(_ctx(claims=[claim]))
    check = _check(result, 'IN03')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in03_exempts_abstained_claims():
    """弃权条目不产出结论等级 → 豁免等级检查（v2：decision=ABSTAIN）。"""
    claim = _claim(decision='ABSTAIN', abstain_code='MISSING_FEATURE',
                   abstain_reason='前提缺失', result_grade='NOT_EVIDENCE')
    result = run_gates(_ctx(claims=[claim]))
    assert _check(result, 'IN03')['status'] == 'PASS'


def test_in03_rejects_claim_without_premise_grades():
    claim = _claim(premise_grades={})
    result = run_gates(_ctx(claims=[claim]))
    assert _check(result, 'IN03')['status'] == 'FAIL'


def test_in02_rejects_claim_with_empty_premises_or_missing_rule_id():
    claims = [_claim(inference_id='INF-RB-001-1', premises=[], rule_id=''),
              _claim(inference_id='INF-RB-001-2', rule_version=None)]
    result = run_gates(_ctx(claims=claims))
    check = _check(result, 'IN02')
    assert check['status'] == 'FAIL'
    assert len(check['detail']['violations']) == 3
    assert {v['reason'] for v in check['detail']['violations']} == {
        'empty_premises', 'empty_rule_id', 'missing_rule_version'}


def test_in05_rejects_observation_rule_using_llm_inference_premise():
    claim = _claim(premise_evidence_families={'C-1': 'LLM_INFERENCE'})
    result = run_gates(_ctx(claims=[claim]))
    check = _check(result, 'IN05')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in05_allows_inference_rule_using_llm_inference_premise():
    claim = _claim(premise_class='INFERENCE',
                   premise_evidence_families={'C-1': 'LLM_INFERENCE'})
    result = run_gates(_ctx(claims=[claim]))
    assert _check(result, 'IN05')['status'] == 'PASS'


def test_in06_rejects_abstain_without_reason():
    result = run_gates(_ctx(claims=[_claim(decision='ABSTAIN', abstain_code='MISSING_FEATURE',
                                            abstain_reason='')]))
    check = _check(result, 'IN06')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in06_rejects_non_abstained_claim_with_reason():
    result = run_gates(_ctx(claims=[_claim(decision='CANDIDATE', abstain_reason='随便写的')]))
    assert _check(result, 'IN06')['status'] == 'FAIL'


def test_in07_rejects_coverage_matrix_missing_required_keys():
    result = run_gates(_ctx(coverage_matrix=[{'rule_id': 'RB-001'}]))
    check = _check(result, 'IN07')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in08_rejects_digest_mismatch():
    result = run_gates(_ctx(run1_digest='a', run2_digest='b'))
    assert _check(result, 'IN08')['status'] == 'FAIL'


def test_in10_rejects_frozen_hash_mismatch():
    result = run_gates(_ctx(frozen_after={'r12-entity-status-ledger-v3.4.json': 'sha-b'}))
    check = _check(result, 'IN10')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_missing_context_key_makes_related_gate_fail():
    ctx = _ctx()
    del ctx['counterfactual_ok']
    result = run_gates(ctx)
    check = _check(result, 'IN09')
    assert check['status'] == 'FAIL'
    assert check['detail'] == {'missing_context_key': 'counterfactual_ok'}
    assert 'IN09' in result['summary']['failed_check_ids']


def test_empty_context_fails_every_gate_with_missing_key_detail():
    result = run_gates({})
    assert result['summary']['n_checks'] == 14
    assert result['summary']['fail'] == 14
    assert result['summary']['pass'] == 0
    assert result['summary']['failed_check_ids'] == [f'IN{i:02d}' for i in range(1, 15)]
    for c in result['checks']:
        assert c['status'] == 'FAIL'
        assert 'missing_context_key' in c['detail']


# ---------------------------------------------------------------- IN13 / IN14（v2 契约）

def test_in13_rejects_unknown_condition_that_did_not_abstain():
    """UNKNOWN 条件必须以弃权收场，不能产出候选。"""
    ctx = _ctx(claims=[_claim(abstain_code='UNKNOWN_CONDITION',
                               abstain=False,
                               decision='CANDIDATE')])
    check = _check(run_gates(ctx), 'IN13')
    assert check['status'] == 'FAIL'
    assert check['detail']['violations']


def test_in13_rejects_candidate_carrying_unknown_premise():
    """候选结论不得带 UNKNOWN 前提。"""
    ctx = _ctx(claims=[_claim(unknown_premise_ids=['C-9'])])
    check = _check(run_gates(ctx), 'IN13')
    assert check['status'] == 'FAIL'


def test_in13_accepts_unknown_condition_abstained():
    ctx = _ctx(claims=[_claim(abstain_code='UNKNOWN_CONDITION',
                               abstain=True,
                               decision='ABSTAIN')])
    check = _check(run_gates(ctx), 'IN13')
    assert check['status'] == 'PASS'


def test_in14_rejects_duplicate_proof_id():
    ctx = _ctx(claims=[_claim(), _claim()])
    check = _check(run_gates(ctx), 'IN14')
    assert check['status'] == 'FAIL'
    assert any(v['reason'] == 'duplicate_proof_id' for v in check['detail']['violations'])


def test_in14_rejects_merged_chains_with_identical_premises():
    """同一候选的两条链前提集合完全相同 → 说明被合并。"""
    ctx = _ctx(claims=[_claim(proof_id='PROOF-A', candidate_id='CAND-1'),
                       _claim(proof_id='PROOF-B', candidate_id='CAND-1')])
    check = _check(run_gates(ctx), 'IN14')
    assert check['status'] == 'FAIL'
    assert any(v['reason'] == 'merged_chains_identical_premises'
               for v in check['detail']['violations'])


def test_in14_accepts_independent_chains_for_same_candidate():
    """同一候选的两条**独立**证明路径 → 允许，各自带自己的前提集合。"""
    ctx = _ctx(claims=[_claim(proof_id='PROOF-A', candidate_id='CAND-1',
                               premises=['C-1'], premise_grades={'C-1': 'B'}),
                       _claim(proof_id='PROOF-B', candidate_id='CAND-1',
                               premises=['C-2'], premise_grades={'C-2': 'C'})])
    check = _check(run_gates(ctx), 'IN14')
    assert check['status'] == 'PASS'
