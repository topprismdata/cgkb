import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from anchor_analysis import (LocalProjection, assign_nearest, classify_unit_type,
                              leave_anchor_out, match_anchor_names, normalize_name)


def _km(lon, lat, proj=None):
    if proj is None:
        return {'x_km': lon, 'y_km': lat}
    x, y = proj.to_km(lon, lat)
    return {'x_km': x, 'y_km': y}


def test_projection_scales_longitude_by_cos_lat():
    """C05：长沙纬度下 1° 经度对应地面距离必须短于 1° 纬度。"""
    p = LocalProjection(lat0=28.23, lon0=112.94)
    assert p.km_per_deg_lon < p.km_per_deg_lat
    # 28.2°N → cos ≈ 0.881
    ratio = p.km_per_deg_lon / p.km_per_deg_lat
    assert 0.87 < ratio < 0.89
    # 1° 经度 ≈ 97.9 km
    assert 96 < p.km_per_deg_lon < 100
    # 投影后 1° 经度的位移确实按 cos 缩放
    x0, y0 = p.to_km(112.94, 28.23)
    x1, y1 = p.to_km(113.94, 28.23)
    assert abs((x1 - x0) - p.km_per_deg_lon) < 1e-6
    assert abs((y1 - y0)) < 1e-9


def test_assign_nearest_picks_closest():
    units = [_km(0.0, 0.0), _km(10.0, 0.0)]
    anchors = [_km(1.0, 0.0), _km(9.0, 0.0)]
    out = assign_nearest(units, anchors)
    assert out[0][0] == 0 and out[1][0] == 1
    # 距离单位是 km
    assert abs(out[0][1] - 1.0) < 1e-9


def test_assign_nearest_respects_candidate_constraint():
    """C01：区内约束下不得跨区吸附；候选集为空 → 未分配（不由邻区吸附）。"""
    units = [_km(0.0, 0.0), _km(100.0, 0.0)]
    anchors = [_km(1.0, 0.0), _km(99.0, 0.0)]
    # 第 2 个单元只允许锚 0（模拟区内约束）
    out = assign_nearest(units, anchors, candidates_by_unit=[[0, 1], [0]])
    assert out[1][0] == 0
    # 候选集为空 → 未分配
    out2 = assign_nearest(units, anchors, candidates_by_unit=[[0, 1], []])
    assert out2[1][0] is None and out2[1][1] == float('inf')


def test_leave_anchor_out_reports_structure():
    units = [_km(0.0, 0.0), _km(0.1, 0.0), _km(5.0, 0.0)]
    anchors = [_km(0.0, 0.0), _km(5.0, 0.0)]
    res = leave_anchor_out(units, anchors)
    assert res['summary']['empty_neighborhoods'] == 0
    assert res['summary']['outside_neighborhood_ripple'] == 0
    assert res['summary']['mean_n_i'] > 0
    assert set(res['n_i']) == {0, 1}
    assert res['n_i'][0]['n_i'] == 2 and res['n_i'][1]['n_i'] == 1
    assert res['n_i'][0]['fragments'] == 1
    assert res['summary']['metric'] == 'local_km_projection'


def test_leave_anchor_out_separates_empty_anchors():
    """C06：空邻域锚不得拉低均值 → 同时给 mean_n_i 与 mean_n_i_nonempty。"""
    units = [_km(0.0, 0.0)]
    anchors = [_km(0.0, 0.0), _km(50.0, 50.0)]
    res = leave_anchor_out(units, anchors)
    assert res['summary']['empty_neighborhoods'] == 1
    assert res['summary']['cited_anchors'] == 1
    assert res['summary']['mean_n_i'] == 0.5          # 旧口径：含空锚
    assert res['summary']['mean_n_i_nonempty'] == 1.0  # 新口径：仅非空锚


def test_leave_anchor_out_reports_reassigned_area():
    """GPT 要求的新增指标：归属变动面积占比。"""
    units = [_km(0.0, 0.0), _km(5.0, 0.0)]
    anchors = [_km(0.0, 0.0), _km(5.0, 0.0)]
    res = leave_anchor_out(units, anchors, unit_area_km2=[10.0, 20.0])
    # 移除任一锚，其原单元都改投另一个 → 两锚各 50% 面积变动
    assert res['summary']['reassigned_area_share_pct'] == 100.0


def test_normalize_name_strips_suffix():
    assert normalize_name('东岸社区') == '东岸'
    assert normalize_name('东岸村') == '东岸'
    assert normalize_name('东岸') == '东岸'


def test_match_anchor_names_symmetric_and_qualifier():
    res = match_anchor_names(['宝钞社区', '板厂社区'],
                              ['宝钞南社区', '板厂南里社区', '无关社区'])
    assert len(res['matched']) == 2 and '无关社区' in res['unmatched']
    res2 = match_anchor_names(['东岸社区'], ['长沙东岸社区'], qualifiers=('长沙',))
    assert res2['matched'] == [('长沙东岸社区', '东岸社区')]


def test_match_anchor_names_reports_ambiguity():
    """C07：一对多 / 多对一必须被单独统计，不得混进匹配率分子。"""
    res = match_anchor_names(['华城社区', '东岸社区'],
                             ['华城社区', '湖滨华城社区', '东岸社区'])
    # '湖滨华城社区' 与 '华城社区' 双向包容 → 歧义对
    assert res['n_ambiguous_pairs'] >= 1
    assert res['ambiguity_rate_pct'] > 0
    # 一对一命中数不得包含歧义项
    assert all(d != '湖滨华城社区' for d, _a in res['matched'])


def test_classify_unit_type():
    assert classify_unit_type('东岸社区') == '社区'
    assert classify_unit_type('东岸村') == '行政村'
    assert classify_unit_type('东屯渡街道办事处直属') == '街道聚合面'
    assert classify_unit_type('无名单元') == '其他'
