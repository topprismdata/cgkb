import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import pytest
import yaml

from inference.grade import GRADE_ORDER
from inference.rules import (RULE_SCHEMA_PATH, apply_rule, load_rules)

REPO_ROOT = Path(__file__).resolve().parents[1]
RB_PATH = REPO_ROOT / 'rules' / 'rb_inferability.yaml'
RC_PATH = REPO_ROOT / 'rules' / 'rc_timeline.yaml'

CLAIM_KEYS = {
    'proof_id', 'candidate_id', 'rule_id', 'rule_version', 'premise_class',
    'entity_key', 'decision', 'abstain_code', 'abstain_reason', 'premise_ids',
    'evidence_ids', 'minimal_support_set', 'derivation_path', 'premise_grades',
    'rule_cap', 'source_family_caps', 'result_grade', 'engine_version',
    'conclusion',
}


def _feat(entity_key, claims, *, observation_status='OBSERVED_IN_LATEST_SNAPSHOT',
         geometry_state='NONE', has_identity=True, name_forms=None,
         entity_layer='CURRENT_ADMIN_ENTITY'):
    """构造最小特征字典桩（不依赖 inference.features，避免切片间耦合）。"""
    claim_ids = [c[0] for c in claims]
    claim_grades = {c[0]: c[2] for c in claims}
    grades = [g for g in claim_grades.values() if g in GRADE_ORDER]
    max_grade = max(grades, key=lambda g: GRADE_ORDER[g]) if grades else 'NOT_EVIDENCE'
    identity_ids = [c[0] for c in claims
                    if c[1] in ('EXISTS_AS_ADMIN_UNIT', 'EXISTS_AS_VILLAGE_AT_2009',
                                'EXISTS_AS_VILLAGE_AT_2011', 'REPORTED_MERGED_INTO_SUCCESSOR')]
    return {entity_key: {
        'entity_layer': entity_layer,
        'observation_status': observation_status,
        'has_identity_attestation': has_identity and bool(identity_ids),
        'identity_claim_ids': identity_ids,
        'max_claim_grade': max_grade,
        'n_claims': len(claims),
        'claim_ids': claim_ids,
        'claim_grades': claim_grades,
        'geometry_state': geometry_state,
        'name_forms_by_snapshot': name_forms or {},
        'has_name_forms': bool(name_forms or {}),
    }}


def _ledger(entity_key, claims):
    """构造最小账本桩：claims 用 (claim_id, predicate, grade) 三元组。"""
    return {'entities': [{
        'entity_key': entity_key,
        'entity_layer': 'CURRENT_ADMIN_ENTITY',
        'observation_status': 'OBSERVED_IN_LATEST_SNAPSHOT',
        'claims': [{'claim_id': c[0], 'predicate': c[1],
                    'administrative_evidence_grade': c[2]} for c in claims],
    }]}


def _rb_rule():
    return yaml.safe_load(RB_PATH.read_text(encoding='utf-8'))


def _rc_rule():
    return yaml.safe_load(RC_PATH.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- schema 校验

def test_rule_file_fails_schema_on_bad_premise_class(tmp_path):
    """premise_class 非枚举值 → 校验失败抛 ValueError，错误信息含文件路径。"""
    bad = tmp_path / 'bad.yaml'
    bad.write_text(
        'rule_id: X-001\nversion: 1\npremise_class: WHATEVER\n'
        'derived_grade_cap: C\nrequired_features: [max_claim_grade]\n'
        'conditions: [{when: {always: true}, then: {predicate: P, grade: G}}]\n'
        'abstain_when: []\n', encoding='utf-8')
    with pytest.raises(ValueError) as excinfo:
        load_rules([str(bad)])
    msg = str(excinfo.value)
    assert str(bad) in msg
    assert 'WHATEVER' in msg


def test_rule_file_fails_schema_on_unknown_operator(tmp_path):
    """未知条件算子 → 校验失败。"""
    bad = tmp_path / 'bad_op.yaml'
    bad.write_text(
        'rule_id: X-002\nversion: 1\npremise_class: OBSERVATION\n'
        'derived_grade_cap: C\nrequired_features: [max_claim_grade]\n'
        'conditions: [{when: {max_claim_grade: {gt: "B"}}, then: {predicate: P, grade: G}}]\n'
        'abstain_when: []\n', encoding='utf-8')
    with pytest.raises(ValueError):
        load_rules([str(bad)])


def test_load_rules_accepts_real_rule_files():
    """真实两个规则文件必须通过 schema 校验。"""
    rules = load_rules([str(RB_PATH), str(RC_PATH)])
    assert [r['rule_id'] for r in rules] == ['RB-001', 'RC-001']
    assert rules[0]['premise_class'] == 'OBSERVATION'
    assert rules[1]['premise_class'] == 'OBSERVATION'
    assert all(r['derived_grade_cap'] in ('A', 'B', 'C', 'D') for r in rules)
    assert rules[0]['conditions'], 'RB-001 必须有条件'
    assert rules[1]['conditions'], 'RC-001 必须有条件'


def test_rule_schema_path_is_absolute_and_exists():
    assert RULE_SCHEMA_PATH.is_absolute()
    assert RULE_SCHEMA_PATH.name == 'rule_schema.json'
    assert RULE_SCHEMA_PATH.exists()


# ---------------------------------------------------------------- 缺特征弃权

def test_missing_feature_produces_abstain_not_conclusion():
    """缺 max_claim_grade → abstain=True、reason 非空、conclusion 无等级。"""
    rule = _rb_rule()
    feats = _feat('A村|甲镇', [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')])
    del feats['A村|甲镇']['max_claim_grade']
    out = apply_rule(rule, feats, {})
    assert len(out) == 1
    c = out[0]
    assert c['decision'] == 'ABSTAIN'
    assert c['abstain_reason']
    assert c['conclusion']['grade'] is None
    assert c['result_grade'] == 'NOT_EVIDENCE'


def test_abstain_lists_existing_claim_ids_as_premises():
    """因缺特征弃权时，premise_ids 列出该实体已有的 claim_id。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B'),
              ('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]
    feats = _feat('A村|甲镇', claims)
    del feats['A村|甲镇']['max_claim_grade']
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['decision'] == 'ABSTAIN'
    assert out[0]['premise_ids'] == ['C-1', 'C-2']


# ---------------------------------------------------------------- 等级 min-closure

def test_derived_grade_never_exceeds_lowest_premise():
    """max_claim_grade='D' → derived_grade=='D'（不得被 cap 抬高）。"""
    rule = _rb_rule()
    feats = _feat('A村|甲镇', [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'D')])
    out = apply_rule(rule, feats, _ledger('A村|甲镇', [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'D')]))
    c = out[0]
    assert c['decision'] == 'CANDIDATE'
    assert c['result_grade'] == 'D'


def test_derived_grade_is_capped_by_rule_cap():
    """前提 'B' 且 cap='C' → 结论 'C'（等级封顶 = 结论不得强于 cap）。

    v2 min-closure 语义：result = min(前提等级, rule_cap)，按**等级序**取最弱者。
    cap='C' 意味着结论最多只能是 C，故前提 B 会被压到 C（既不升格，也不越 cap）。
    """
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]
    feats = _feat('A村|甲镇', claims)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['result_grade'] == 'C'
    assert out[0]['rule_cap'] == 'C'


def test_cap_can_lower_grade_but_never_raise_it():
    """等级 = min(前提最低等级, cap)（按等级序取最弱者），两个方向都不越界。"""
    rule = _rb_rule()
    for premise_grade, expected in (('A', 'C'), ('B', 'C'), ('C', 'C'), ('D', 'D')):
        claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', premise_grade)]
        feats = _feat('A村|甲镇', claims)
        out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
        assert out[0]['result_grade'] == expected, premise_grade


def test_derived_grade_is_not_above_minimum_premise_grade():
    """硬约束：任何情况下 derived_grade 不高于前提最低等级。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B'),
              ('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]
    feats = _feat('A村|甲镇', claims)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    c = out[0]
    floor = min(c['premise_grades'].values(), key=lambda g: GRADE_ORDER[g])
    assert GRADE_ORDER[c['result_grade']] <= GRADE_ORDER[floor]


def test_empty_premises_yield_not_evidence_grade():
    """前提为空 → result_grade='NOT_EVIDENCE'。"""
    rule = {'rule_id': 'T-1', 'version': 1, 'premise_class': 'OBSERVATION',
            'derived_grade_cap': 'C', 'required_features': ['max_claim_grade'],
            'conditions': [{'when': {'observation_status': 'OBSERVED_IN_LATEST_SNAPSHOT'},
                            'then': {'predicate': 'P', 'grade': 'G'}}],
            'abstain_when': []}
    feats = _feat('A村|甲镇', [])
    feats['A村|甲镇']['max_claim_grade'] = 'NOT_EVIDENCE'
    out = apply_rule(rule, feats, _ledger('A村|甲镇', []))
    assert out[0]['result_grade'] == 'NOT_EVIDENCE'


# ---------------------------------------------------------------- 条件求值顺序

def test_geometry_conflict_takes_precedence_and_forces_unresolved():
    """条件按顺序求值：GEOMETRY_CONFLICT 优先于 INFERABLE。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B'),
              ('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'B'),
              ('C-3', 'GEOMETRY_CONFLICT', 'C')]
    feats = _feat('A村|甲镇', claims, geometry_state='GEOMETRY_CONFLICT')
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    c = out[0]
    assert c['decision'] == 'CANDIDATE'
    assert c['conclusion']['grade'] == 'MUST_REMAIN_UNRESOLVED'


def test_inferable_branch_requires_all_four_axes():
    """四轴齐备（身份佐证 + 最新快照 + 无几何冲突 + 最高等级 ≥B）→ INFERABLE。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B'),
              ('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]
    feats = _feat('A村|甲镇', claims, geometry_state='NONE')
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['conclusion']['grade'] == 'INFERABLE'
    assert 'NONE' in out[0]['conclusion']['statement']


def test_partially_inferable_when_grade_is_c_or_d():
    """最高前提等级为 C/D → PARTIALLY_INFERABLE。"""
    rule = _rb_rule()
    claims = [('C-1', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]
    feats = _feat('A村|甲镇', claims, has_identity=False)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['conclusion']['grade'] == 'PARTIALLY_INFERABLE'


def test_unresolved_when_no_condition_specific_branch_matches():
    """v2：无任何条件匹配 → **弃权**（不产结论）。

    语义上等价于「必须保留待定」，但按 v2 契约它是一条 ABSTAIN 记录而非一个结论，
    因为 always 分支不得单独产生结论。
    """
    rule = _rb_rule()
    claims = [('C-1', 'PRESENT_IN_LATEST_SNAPSHOT', 'B')]
    feats = _feat('A村|甲镇', claims, has_identity=False)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['decision'] == 'ABSTAIN'
    assert out[0]['conclusion']['grade'] is None
    assert '无任何条件成立' in out[0]['abstain_reason']


# ---------------------------------------------------------------- 条件算子

def test_supported_condition_operators():
    """v2 算子：等值 {k: v} 与集合成员 {k: {in: [...]}}。

    v2 已移除 `eq`（与等值语义重复）与 `always`；且**前提为空必须弃权**，
    因此能产出结论的规则必须能选出前提。
    """
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]
    rule = {'rule_id': 'T-2', 'version': 1, 'premise_class': 'OBSERVATION',
            'derived_grade_cap': 'C', 'required_features': [],
            'premise_predicates': ['EXISTS_AS_ADMIN_UNIT'],
            'conditions': [{'when': {'observation_status': {'in': ['X', 'Y']}},
                            'then': {'predicate': 'P', 'grade': 'G'}}],
            'abstain_when': []}
    feats = _feat('A村|甲镇', claims)
    feats['A村|甲镇']['observation_status'] = 'Y'
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert out[0]['conclusion']['grade'] == 'G'

    # `eq` 已废：不再被受理 → 无条件匹配 → 弃权
    rule2 = dict(rule, conditions=[{'when': {'observation_status': {'eq': 'Z'}},
                                    'then': {'predicate': 'P', 'grade': 'G'}}])
    out2 = apply_rule(rule2, feats, _ledger('A村|甲镇', claims))
    assert out2[0]['decision'] == 'ABSTAIN'

    # 前提为空 → 必须弃权（v2：缺前提不输出弱结论）
    rule3 = dict(rule, premise_predicates=['NOT_A_REAL_PREDICATE'])
    out3 = apply_rule(rule3, feats, _ledger('A村|甲镇', claims))
    assert out3[0]['decision'] == 'ABSTAIN'


def test_name_forms_by_snapshot_in_operator():
    """name_forms_by_snapshot 支持 {in: [...]}（快照键成员）与等值 {k: v}。

    v2 已移除 nonempty / min_years / has_year：
    - 键成员用 {in: [...]}（字典型特征的"成员"是其键集合）。
    - 空/缺快照由 _is_missing 兜底 → UNKNOWN → ABSTAIN。
    """
    base = {'rule_id': 'T-3', 'version': 1, 'premise_class': 'OBSERVATION',
            'derived_grade_cap': 'C', 'required_features': [],
            'premise_predicates': ['EXISTS_AS_ADMIN_UNIT'],
            'abstain_when': []}
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]

    def run(cond, forms):
        feats = _feat('A村|甲镇', claims, name_forms=forms)
        rule = dict(base, conditions=[{'when': cond, 'then': {'predicate': 'P', 'grade': 'G'}}])
        return apply_rule(rule, feats, _ledger('A村|甲镇', claims))[0]

    # {in: [...]}：快照键命中 → 结论
    assert run({'name_forms_by_snapshot': {'in': ['2009']}},
               {'2009': ['A村']})['conclusion']['grade'] == 'G'
    # {in: [...]}：快照键未命中 → FALSE → ABSTAIN
    assert run({'name_forms_by_snapshot': {'in': ['2025']}},
               {'2009': ['A村']})['decision'] == 'ABSTAIN'
    # 空快照 → _is_missing → UNKNOWN → ABSTAIN
    assert run({'name_forms_by_snapshot': {'in': ['2009']}},
               {})['decision'] == 'ABSTAIN'


# ---------------------------------------------------------------- RC-001 表述纪律

def test_rc001_statement_has_no_revocation_wording():
    """RC-001 结论不得出现撤销/撤并类表述（不断言实体被撤销）。"""
    rule = _rc_rule()
    claims = [('C-1', 'OBSERVED_IN_SNAPSHOTS', 'C')]
    feats = _feat('新源社区|青竹湖街道', claims,
                  name_forms={'2009': ['新源社区'], '2019': ['新源社区'],
                              '2020': ['新源社区'], '2021': ['新源社区']})
    out = apply_rule(rule, feats, _ledger('新源社区|青竹湖街道', claims))
    c = out[0]
    assert c['decision'] == 'CANDIDATE'
    statement = c['conclusion']['statement']
    for forbidden in ('撤销', '撤并', 'abolish', 'abolished'):
        assert forbidden not in statement, statement
    assert '出现' in statement
    assert '2009' in statement


def test_rc001_abstains_without_snapshot_name_forms():
    """没有快照名称形式 → 弃权，不输出弱结论。"""
    rule = _rc_rule()
    feats = _feat('A村|甲镇', [])
    out = apply_rule(rule, feats, _ledger('A村|甲镇', []))
    assert out[0]['decision'] == 'ABSTAIN'
    assert out[0]['conclusion']['grade'] is None


# ---------------------------------------------------------------- 输出结构

def test_output_claim_has_exact_key_set():
    """proof chain 的键集合精确且稳定。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]
    feats = _feat('A村|甲镇', claims)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    assert set(out[0].keys()) == CLAIM_KEYS


def test_one_claim_per_entity_with_stable_ids():
    """每个实体恰好一条 proof chain，proof_id 稳定可复现。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]
    feats = _feat('A村|甲镇', claims)
    feats.update(_feat('B村|乙镇', [('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]))
    ledger = {'entities': [
        {'entity_key': 'A村|甲镇', 'claims': [
            {'claim_id': 'C-1', 'predicate': 'EXISTS_AS_ADMIN_UNIT',
             'administrative_evidence_grade': 'B'}]},
        {'entity_key': 'B村|乙镇', 'claims': [
            {'claim_id': 'C-2', 'predicate': 'PRESENT_IN_LATEST_SNAPSHOT',
             'administrative_evidence_grade': 'C'}]},
    ]}
    out = apply_rule(rule, feats, ledger)
    assert len(out) == 2
    ids = [c['proof_id'] for c in out]
    assert len(set(ids)) == 2
    assert all(i.startswith('PROOF-RB-001-') for i in ids)
    assert [c['entity_key'] for c in out] == ['A村|甲镇', 'B村|乙镇']
    again = apply_rule(rule, feats, ledger)
    assert [c['proof_id'] for c in again] == ids


def test_premise_grades_match_premises():
    """premise_grades 的键与 premise_ids 一致。"""
    rule = _rb_rule()
    claims = [('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B'),
              ('C-2', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]
    feats = _feat('A村|甲镇', claims)
    out = apply_rule(rule, feats, _ledger('A村|甲镇', claims))
    c = out[0]
    assert set(c['premise_grades'].keys()) == set(c['premise_ids'])
    assert c['premise_grades']['C-1'] == 'B'


def test_apply_rule_against_real_ledger_features():
    """若 inference.features 已落地，则用真实冻结账本跑一遍（结构自洽即可）。"""
    features_mod = pytest.importorskip('inference.features')
    ledger_path = (REPO_ROOT / 'build-output' / 'changsha-rural-preflight-r01'
                   / 'r12-entity-status-ledger-v3.4.json')
    if not ledger_path.exists():
        pytest.skip('冻结账本不存在')
    import json
    ledger = json.loads(ledger_path.read_text(encoding='utf-8'))
    feats = features_mod.extract_entity_features(ledger)
    out = apply_rule(_rb_rule(), feats, ledger)
    assert len(out) >= len(feats)
    for c in out:
        assert set(c.keys()) == CLAIM_KEYS
        assert c['decision'] in ('CANDIDATE', 'ABSTAIN')
        if c['decision'] == 'CANDIDATE':
            assert c['result_grade'] in ('A', 'B', 'C', 'D', 'NOT_EVIDENCE')
