"""反事实证据删除测试的测试（确定性扰动器 + hypothesis 组合/反例缩减）。

分工（GPT 组件 6）：本文件用 hypothesis 生成**前提组合**，用自写扰动器定义**扰动操作**；
pytest 负责固定案例回归。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from hypothesis import given, settings
from hypothesis import strategies as st

from inference.counterfactual import (add_conflicting_premise, delete_premise,
                                      duplicate_same_family_evidence,
                                      inject_llm_premise, lower_premise_grade,
                                      lower_rule_cap, reorder_inputs, run_properties)
from inference.grade import GRADE_ORDER, grade_le


def _chain(premise_ids=('C-1', 'C-2'), grades=None, cap='C', premise_class='OBSERVATION'):
    grades = grades or {p: 'B' for p in premise_ids}
    return {
        'proof_id': 'PROOF-RB-001-X-0',
        'candidate_id': 'CAND-RB-001-X',
        'rule_id': 'RB-001',
        'rule_version': 1,
        'premise_class': premise_class,
        'entity_key': 'X村|Y镇',
        'decision': 'CANDIDATE',
        'abstain_code': '',
        'abstain_reason': '',
        'premise_ids': list(premise_ids),
        'evidence_ids': ['E-1'],
        'minimal_support_set': list(premise_ids),
        'derivation_path': ['x'],
        'premise_grades': dict(grades),
        'rule_cap': cap,
        'source_family_caps': {},
        'result_grade': 'C',
    }


def _reference_reevaluate(chain):
    """参考求值器：前提为空 → 弃权；否则按 min-closure 重算等级。

    真实实现会用 rules.apply_rule 重跑；这里用可预测的参考实现做属性测试。
    """
    if not chain.get('premise_ids'):
        return {'decision': 'ABSTAIN', 'abstain_reason': 'MISSING_FEATURE',
                'result_grade': 'NOT_EVIDENCE', 'premise_ids': []}
    grades = list((chain.get('premise_grades') or {}).values())
    caps = [chain.get('rule_cap')] if chain.get('rule_cap') else []
    order = ['A', 'B', 'C', 'D']
    g = min(grades + caps, key=lambda x: GRADE_ORDER[x]) if (grades or caps) else 'NOT_EVIDENCE'
    if chain.get('premises_conflict'):
        return {'decision': 'ABSTAIN', 'abstain_reason': 'PREMISE_CONFLICT',
                'result_grade': 'NOT_EVIDENCE', 'premise_ids': chain.get('premise_ids')}
    if chain.get('premise_class') == 'OBSERVATION' and any(
            f == 'LLM_INFERENCE' for f in (chain.get('premise_evidence_families') or {}).values()):
        return {'decision': 'ABSTAIN', 'abstain_reason': 'LLM_PREMISE_IN_OBSERVATION_RULE',
                'result_grade': 'NOT_EVIDENCE', 'premise_ids': chain.get('premise_ids')}
    return {'decision': 'CANDIDATE', 'abstain_reason': '', 'result_grade': g,
            'premise_ids': chain.get('premise_ids')}


# ---------------------------------------------------------------- 固定案例回归

def test_delete_premise_removes_it_from_every_list():
    chain = _chain()
    mutated = delete_premise(chain, 'C-1')
    assert 'C-1' not in mutated['premise_ids']
    assert 'C-1' not in mutated['premise_grades']
    assert 'C-1' not in mutated['minimal_support_set']
    assert 'C-2' in mutated['premise_ids']


def test_lower_premise_grade_steps_down_one_level():
    chain = _chain(grades={'C-1': 'B', 'C-2': 'B'})
    mutated = lower_premise_grade(chain, 'C-1', 'C')
    assert mutated['premise_grades']['C-1'] == 'C'
    assert mutated['premise_grades']['C-2'] == 'B'


def test_lower_rule_cap_changes_cap_only():
    chain = _chain()
    mutated = lower_rule_cap(chain, 'D')
    assert mutated['rule_cap'] == 'D'
    assert mutated['premise_grades'] == chain['premise_grades']


def test_add_conflicting_premise_marks_conflict():
    mutated = add_conflicting_premise(_chain(), 'C-X', 'C')
    assert mutated['premises_conflict'] is True
    assert 'C-X' in mutated['premise_ids']


def test_duplicate_same_family_evidence_does_not_add_premise():
    chain = _chain()
    mutated = duplicate_same_family_evidence(chain, 'C-1')
    assert mutated['premise_ids'] == chain['premise_ids']
    assert len(mutated['evidence_ids']) == len(chain['evidence_ids']) + 1


def test_inject_llm_premise_marks_family():
    mutated = inject_llm_premise(_chain())
    assert mutated['premise_evidence_families']['LLM-RUN-1'] == 'LLM_INFERENCE'


def test_reorder_inputs_reverses_premises_only():
    chain = _chain()
    mutated = reorder_inputs(chain, ['C-2', 'C-1'])
    assert mutated['premise_ids'] == ['C-2', 'C-1']


def test_p01_fails_when_chain_survives_deleting_its_own_premise():
    """删除前提后**原链原样成立** → P01 必须判失败（防假通过）。

    P01 的判定基准是原链：若删除某个前提后仍得到完全相同的链（原前提集合、原等级、仍是候选），
    说明该前提并非必要 → 支持集声明与实际依赖不符。
    """
    original = _chain()

    def always_alive(chain):
        return {'decision': 'CANDIDATE', 'result_grade': 'C',
                'premise_ids': original['premise_ids']}

    res = run_properties([_chain()], always_alive)
    p01 = [p for p in res['properties'] if p['property'] == 'P01'][0]
    assert p01['n_failed'] == 1


def test_p07_abstains_when_llm_premise_enters_observation_rule():
    chain = _chain(premise_class='OBSERVATION')
    res = run_properties([chain], _reference_reevaluate,
                         support={'llm_premise_in_observation_rule': True})
    p07 = [p for p in res['properties'] if p['property'] == 'P07'][0]
    assert p07['n_failed'] == 0


def test_p04_abstains_on_conflicting_premise():
    def conflict_aware(chain):
        if chain.get('premises_conflict'):
            return {'decision': 'ABSTAIN', 'result_grade': 'NOT_EVIDENCE'}
        return _reference_reevaluate(chain)

    res = run_properties([_chain()], conflict_aware)
    p04 = [p for p in res['properties'] if p['property'] == 'P04'][0]
    assert p04['n_failed'] == 0


# ---------------------------------------------------------------- hypothesis 属性测试

@given(st.lists(st.sampled_from(['C-1', 'C-2', 'C-3', 'C-4']),
                min_size=1, max_size=4, unique=True))
@settings(max_examples=50, deadline=None)
def test_property_p02_grade_never_increases_when_premise_downgraded(premise_ids):
    """P02：前提等级下调后，结论等级不得提高。"""
    chain = _chain(premise_ids=premise_ids,
                   grades={p: 'B' for p in premise_ids})
    before = _reference_reevaluate(chain)['result_grade']
    mutated = lower_premise_grade(chain, premise_ids[0], 'C')
    after = _reference_reevaluate(mutated)['result_grade']
    assert grade_le(after, before)


@given(st.lists(st.sampled_from(['C-1', 'C-2', 'C-3', 'C-4']),
                min_size=1, max_size=4, unique=True))
@settings(max_examples=50, deadline=None)
def test_property_p06_result_invariant_to_input_order(premise_ids):
    """P06：输入顺序改变不得改变推导结果。"""
    chain = _chain(premise_ids=premise_ids,
                   grades={p: 'B' for p in premise_ids})
    a = _reference_reevaluate(chain)
    b = _reference_reevaluate(reorder_inputs(chain, list(reversed(premise_ids))))
    assert a['result_grade'] == b['result_grade']
    assert sorted(a['premise_ids']) == sorted(b['premise_ids'])


@given(st.sampled_from(['A', 'B', 'C']), st.sampled_from(['A', 'B', 'C', 'D']))
@settings(max_examples=50, deadline=None)
def test_property_p03_cap_lowering_never_raises_grade(premise_grade, cap):
    """P03：规则 cap 下调后结论等级不得提高。"""
    chain = _chain(premise_ids=('C-1',), grades={'C-1': premise_grade}, cap=cap)
    before = _reference_reevaluate(chain)['result_grade']
    mutated = lower_rule_cap(chain, 'D')
    after = _reference_reevaluate(mutated)['result_grade']
    assert grade_le(after, before)
