import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from anchor_density_gate import (evaluate, profile_district, render,
                                 MAX_UNIT_NEAREST_ANCHOR_KM,
                                 MIN_COMMUNITY_ANCHOR_SUPPLY,
                                 MIN_COVERED_UNIT_SHARE)


def _km(x, y):
    return {'x_km': x, 'y_km': y}


def test_dense_district_passes_gate():
    """锚密集区：供给足 + 单元贴近锚 → 通过。"""
    anchors = [{'name': f'社区{i}社区', **_km(0.01 * i, 0.0)} for i in range(10)]
    units = [_km(0.01 * i, 0.0) for i in range(10)]
    r = profile_district('测试区', 10, anchors, units)
    assert r['gate_pass'], r
    assert r['anchor_supply_pct'] == 100.0
    assert r['covered_unit_share_pct'] == 100.0


def test_sparse_district_fails_gate():
    """锚稀疏区：供给低 + 单元远离锚 → 不通过，且给出原因。"""
    anchors = [{'name': '唯一社区', **_km(0.0, 0.0)}]
    units = [_km(50.0, 50.0), _km(60.0, 60.0)]
    r = profile_district('稀疏区', 100, anchors, units)
    assert not r['gate_pass'], r
    assert any('供给率' in x for x in r['gate_reasons'])
    assert any('覆盖' in x for x in r['gate_reasons'])


def test_no_anchors_fails_without_crashing():
    """零锚区（长沙芙蓉区实况）→ 不通过，不抛异常。"""
    r = profile_district('零锚区', 70, [], [_km(1.0, 1.0)])
    assert not r['gate_pass'], r
    assert r['covered_unit_share_pct'] == 0.0
    assert r['nearest_anchor_p50_km'] is None


def test_evaluate_summary_counts():
    res = evaluate(
        {'甲': [{'name': 'a社区', **_km(0.0, 0.0)}], '乙': []},
        {'甲': ['a社区'], '乙': ['b社区']},
        {'甲': [_km(0.0, 0.0)], '乙': [_km(100.0, 100.0)]},
        '测试')
    s = res['summary']
    assert s['districts_total'] == 2
    assert s['districts_pass_joint'] == 1
    assert s['d03_communities_total'] == 2
    assert '输入可用性筛选' in render(res)


def test_gate_reports_independent_pass_rates():
    """C08：供给门槛与距离门槛的独立通过率必须与联合通过率分别给出。"""
    res = evaluate(
        {'甲': [{'name': 'a社区', **_km(0.0, 0.0)}], '乙': []},
        {'甲': ['a社区'], '乙': ['b社区']},
        {'甲': [_km(0.0, 0.0)], '乙': [_km(100.0, 100.0)]},
        '测试')
    s = res['summary']
    assert 'supply_gate_pass_rate_pct' in s
    assert 'distance_gate_pass_rate_pct' in s
    assert 'joint_gate_pass_rate_pct' in s
    # 乙：零锚 → 两个门槛都不通过
    assert s['supply_gate_pass_rate_pct'] == 50.0
    assert s['distance_gate_pass_rate_pct'] == 50.0
    assert s['joint_gate_pass_rate_pct'] == 50.0


def test_gate_purpose_declared_not_publication_authority():
    res = evaluate({}, {}, {}, '空')
    assert res['gate_purpose'] == 'input_availability_screen_only_not_publication_authority'
    assert res['thresholds']['status'] == 'engineering_assumption_not_scientifically_validated'


def test_thresholds_are_policy_constants():
    assert MIN_COMMUNITY_ANCHOR_SUPPLY == 0.20
    assert MAX_UNIT_NEAREST_ANCHOR_KM == 3.0
    assert MIN_COVERED_UNIT_SHARE == 0.70
