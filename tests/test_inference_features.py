"""特征提取器（scripts/inference/features.py）单元测试。

特征提取器是纯函数：从冻结账本算出每个实体的可判定特征，供规则层消费。
本文件只测契约语义，不碰冻结层字节。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from inference.features import extract_entity_features, extract_years


def _ledger(entity):
    return {'entities': [entity]}


def _entity(key, layer, claims, observation_status='OBSERVED_IN_LATEST_SNAPSHOT'):
    return {
        'entity_key': key,
        'entity_layer': layer,
        'observation_status': observation_status,
        'claims': claims,
    }


def _claim(cid, predicate, grade, scope=None, statement=None):
    c = {
        'claim_id': cid,
        'predicate': predicate,
        'administrative_evidence_grade': grade,
        'evidence_ids': ['E-1'],
    }
    if scope is not None:
        c['temporal_scope'] = scope
    if statement is not None:
        c['statement'] = statement
    return c


def test_identity_attestation_requires_admin_list_claim():
    """历史行政实体 + 行政单位列名 claim → 身份成立，最高等级取 B。"""
    ledger = _ledger(_entity(
        'X村|Y镇', 'HISTORICAL_ADMIN_ENTITY',
        [_claim('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')],
        observation_status='OBSERVED_HISTORICALLY_ONLY'))
    feats = extract_entity_features(ledger)
    assert feats['X村|Y镇']['has_identity_attestation'] is True
    assert feats['X村|Y镇']['max_claim_grade'] == 'B'
    assert feats['X村|Y镇']['identity_claim_ids'] == ['C-1']


def test_current_admin_entity_with_list_claim_has_identity_attestation():
    """现行行政实体 + 行政单位列名 claim → 身份成立。"""
    ledger = _ledger(_entity(
        'W村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-1', 'EXISTS_AS_ADMIN_UNIT', 'B')]))
    feats = extract_entity_features(ledger)
    assert feats['W村|Y镇']['has_identity_attestation'] is True


def test_geometry_only_entity_has_no_identity_attestation():
    """历史几何实体只有 T02 几何面 → 身份不成立（几何存在 ≠ 行政身份）。"""
    ledger = _ledger(_entity(
        'Z村|Y镇', 'HISTORICAL_GEOMETRY_ENTITY',
        [_claim('C-2', 'GEOMETRY_EXISTS_IN_T02', 'C')],
        observation_status='OBSERVED_IN_T02_GEOMETRY_ONLY'))
    feats = extract_entity_features(ledger)
    assert feats['Z村|Y镇']['has_identity_attestation'] is False
    assert feats['Z村|Y镇']['max_claim_grade'] == 'C'


def test_counterpart_entity_has_no_identity_attestation_even_with_b_claim():
    """对应实体（对应关系未证明）即便有 B 级列名 claim，身份也不成立。"""
    ledger = _ledger(_entity(
        'V社区|Y街道', 'CURRENT_COUNTERPART_ENTITY',
        [_claim('C-3', 'EXISTS_AS_ADMIN_UNIT', 'B')]))
    feats = extract_entity_features(ledger)
    assert feats['V社区|Y街道']['has_identity_attestation'] is False


def test_current_admin_entity_without_any_admin_list_claim_has_no_attestation():
    """现行行政实体若只有**非名录类** claim（如几何冲突）→ 身份不成立。

    2026-12-04 契约更正：`PRESENT_IN_LATEST_SNAPSHOT` 本身即行政名录证据（D03 现势名录，C 级），
    故本用例改用 `ANCHOR_NAME_GEOMETRY_CONFLICT`（空间观测类）作为"无身份佐证"的样本。
    """
    ledger = _ledger(_entity(
        'U村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-4', 'ANCHOR_NAME_GEOMETRY_CONFLICT', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['U村|Y镇']['has_identity_attestation'] is False


def test_present_in_latest_snapshot_counts_as_admin_list_attestation():
    """现势名录列名 = 行政名录证据（本体：CURRENT_ADMIN_ENTITY = 在最新名录中以行政单位出现）。

    契约更正后，本用例锁定该行为，防止再次把仅有现势列名佐证的现行行政实体误判为无身份。
    """
    ledger = _ledger(_entity(
        'V村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-4b', 'PRESENT_IN_LATEST_SNAPSHOT', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['V村|Y镇']['has_identity_attestation'] is True
    assert feats['V村|Y镇']['identity_claim_ids'] == ['C-4b']
    assert feats['V村|Y镇']['max_claim_grade'] == 'C'


def test_geometry_conflict_state():
    """存在几何冲突 claim → geometry_state = GEOMETRY_CONFLICT。"""
    ledger = _ledger(_entity(
        'K村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-5', 'GEOMETRY_CONFLICT', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['K村|Y镇']['geometry_state'] == 'GEOMETRY_CONFLICT'


def test_anchor_name_geometry_conflict_also_is_geometry_conflict():
    """锚点名几何冲突同样归入 GEOMETRY_CONFLICT。"""
    ledger = _ledger(_entity(
        'M村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-6', 'ANCHOR_NAME_GEOMETRY_CONFLICT', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['M村|Y镇']['geometry_state'] == 'GEOMETRY_CONFLICT'


def test_t02_surface_only_state():
    """只有 T02 几何面 claim → geometry_state = T02_SURFACE_ONLY。"""
    ledger = _ledger(_entity(
        'T村|Y镇', 'HISTORICAL_GEOMETRY_ENTITY',
        [_claim('C-7', 'GEOMETRY_EXISTS_IN_T02', 'C')],
        observation_status='OBSERVED_IN_T02_GEOMETRY_ONLY'))
    feats = extract_entity_features(ledger)
    assert feats['T村|Y镇']['geometry_state'] == 'T02_SURFACE_ONLY'


def test_geometry_state_none_when_no_geometry_claim():
    """无任何几何 claim → geometry_state = NONE。"""
    ledger = _ledger(_entity(
        'N村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-8', 'EXISTS_AS_ADMIN_UNIT', 'B')]))
    feats = extract_entity_features(ledger)
    assert feats['N村|Y镇']['geometry_state'] == 'NONE'


def test_geometry_conflict_takes_precedence_over_t02_surface():
    """同时有 T02 面与冲突 claim → 冲突优先。"""
    ledger = _ledger(_entity(
        'P村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-9', 'GEOMETRY_EXISTS_IN_T02', 'C'),
         _claim('C-10', 'GEOMETRY_CONFLICT', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['P村|Y镇']['geometry_state'] == 'GEOMETRY_CONFLICT'


def test_no_publishable_geometry_state_exists():
    """几何状态只有三种，不存在“可发布/权威几何”状态。"""
    ledger = _ledger(_entity(
        'Q村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-11', 'GEOMETRY_EXISTS_IN_T02', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['Q村|Y镇']['geometry_state'] in {
        'T02_SURFACE_ONLY', 'GEOMETRY_CONFLICT', 'NONE'}
    assert 'AVAILABLE' not in feats['Q村|Y镇']['geometry_state']


def test_extract_years_five_forms():
    """temporal_scope → 年份集合的 5 种已知形态。"""
    assert extract_years('2009') == ['2009']
    assert extract_years('2019..2021') == ['2019', '2020', '2021']
    assert extract_years('2021-11-26..2022-06') == ['2021', '2022']
    assert extract_years('≤2022-04-18') == ['2022']
    assert extract_years('') == []
    assert extract_years(None) == []


def test_extract_years_year_range_and_unknown():
    """年份区间展开；无年份信息返回空列表。"""
    assert extract_years('2014-2015') == ['2014', '2015']
    assert extract_years('未确定') == []


def test_name_forms_by_snapshot():
    """OBSERVED_IN_SNAPSHOTS claim → 按年份归入实体名称形式。"""
    ledger = _ledger(_entity(
        '竹隐社区|秀峰街道', 'CURRENT_COUNTERPART_ENTITY',
        [_claim('C-ZY-04', 'OBSERVED_IN_SNAPSHOTS', 'C', scope='2019..2021',
                statement='地名志快照中以社区形态出现（2019..2021）')]))
    feats = extract_entity_features(ledger)
    forms = feats['竹隐社区|秀峰街道']['name_forms_by_snapshot']
    assert forms['2019'] == ['竹隐社区']
    assert forms['2020'] == ['竹隐社区']
    assert forms['2021'] == ['竹隐社区']


def test_name_forms_prefers_explicit_village_name_in_statement():
    """statement 里出现明确村名时优先用该名称形式。"""
    ledger = _ledger(_entity(
        '竹隐社区|秀峰街道', 'CURRENT_COUNTERPART_ENTITY',
        [_claim('C-X', 'OBSERVED_IN_SNAPSHOTS', 'C', scope='2009',
                statement='2009 年地名志快照中记有「新港镇-竹隐村」')]))
    feats = extract_entity_features(ledger)
    forms = feats['竹隐社区|秀峰街道']['name_forms_by_snapshot']
    assert forms['2009'] == ['竹隐村']


def test_name_forms_empty_when_no_snapshot_claim():
    """没有快照观察 claim → 空 dict。"""
    ledger = _ledger(_entity(
        'R村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-11', 'EXISTS_AS_ADMIN_UNIT', 'B')]))
    feats = extract_entity_features(ledger)
    assert feats['R村|Y镇']['name_forms_by_snapshot'] == {}


def test_claim_index_fields():
    """claim 索引字段齐备。"""
    ledger = _ledger(_entity(
        'S村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-12', 'EXISTS_AS_ADMIN_UNIT', 'B'),
         _claim('C-13', 'GEOMETRY_EXISTS_IN_T02', 'C')]))
    feats = extract_entity_features(ledger)
    f = feats['S村|Y镇']
    assert f['n_claims'] == 2
    assert f['claim_ids'] == ['C-12', 'C-13']
    assert f['claim_grades'] == {'C-12': 'B', 'C-13': 'C'}
    assert f['entity_layer'] == 'CURRENT_ADMIN_ENTITY'
    assert f['observation_status'] == 'OBSERVED_IN_LATEST_SNAPSHOT'


def test_max_claim_grade_uses_ordinal_order():
    """等级序为序数：B 级高于 C 级，不得被字典序压低。"""
    ledger = _ledger(_entity(
        'T村|Y镇', 'CURRENT_ADMIN_ENTITY',
        [_claim('C-14', 'EXISTS_AS_ADMIN_UNIT', 'B'),
         _claim('C-15', 'GEOMETRY_EXISTS_IN_T02', 'C')]))
    feats = extract_entity_features(ledger)
    assert feats['T村|Y镇']['max_claim_grade'] == 'B'


def test_identity_claim_ids_nonempty_iff_attested():
    """identity_claim_ids 非空 ⇔ 身份佐证成立：规则层不会误取非佐证 claim。"""
    ledger = {'entities': [
        _entity('A村|Y镇', 'CURRENT_ADMIN_ENTITY',
                [_claim('C-A1', 'EXISTS_AS_ADMIN_UNIT', 'B')]),
        _entity('B社区|Y街道', 'CURRENT_COUNTERPART_ENTITY',
                [_claim('C-B1', 'EXISTS_AS_ADMIN_UNIT', 'B')]),
    ]}
    feats = extract_entity_features(ledger)
    for key, f in feats.items():
        assert bool(f['identity_claim_ids']) == f['has_identity_attestation'], key


def test_entity_without_claims_is_handled():
    """无 claim 的实体不崩，最高等级为 NOT_EVIDENCE。"""
    ledger = _ledger(_entity('U村|Y镇', 'CURRENT_ADMIN_ENTITY', []))
    feats = extract_entity_features(ledger)
    f = feats['U村|Y镇']
    assert f['n_claims'] == 0
    assert f['max_claim_grade'] == 'NOT_EVIDENCE'
    assert f['has_identity_attestation'] is False
    assert f['geometry_state'] == 'NONE'
