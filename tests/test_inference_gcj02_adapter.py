"""GCJ-02 受控适配器的独立一致性测试。

这些测试只证明**实现之间的一致性**与**正反算自洽**，
**不证明**转换结果的绝对地理准确性（GPT 组件 5 明确要求区分这两件事）。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from inference.spatial.gcj02 import (ADAPTER_LICENSE, ADAPTER_NAME, ADAPTER_VERSION,
                                     ADAPTER_VERSION_STRING, cross_impl_max_delta_m,
                                     gcj02_to_wgs84, is_out_of_china,
                                     roundtrip_residual_m, wgs84_to_gcj02)

# 境内控制点（长沙一带）与境外控制点；坐标为 WGS-84。
DOMESTIC_POINTS = [
    (112.938814, 28.228209),   # 长沙市中心
    (112.414340, 28.153425),   # 繁荣村锚点（WGS-84 记录值所在区域）
    (113.846126, 28.288071),   # 永福村锚点区域
    (116.397428, 39.909230),   # 天安门一带
]
OVERSEAS_POINTS = [
    (-74.0060, 40.7128),       # 纽约
    (139.6917, 35.6895),       # 东京
    (-0.1276, 51.5072),        # 伦敦
]


def test_adapter_version_is_pinned_and_licensed():
    assert ADAPTER_NAME == 'coordTransform'
    assert ADAPTER_VERSION == '0.2.1'
    assert ADAPTER_LICENSE == 'MIT'
    assert ADAPTER_VERSION_STRING == 'coordTransform/0.2.1 (license: MIT)'


def test_roundtrip_residual_is_small_for_domestic_points():
    """正反算自洽：往返残差应 < 5 cm（只说明自洽，不说明绝对准确）。

    2026-12-04 实测：公开实现 coordTransform 0.2.1 的**内置**反算残差最大 1.77 m；
    改用同一公开正算上的固定迭代反算后，残差降到 1e-5 m 量级。
    """
    for lng, lat in DOMESTIC_POINTS:
        assert roundtrip_residual_m(lng, lat) < 0.05, (lng, lat)


def test_iterated_inverse_beats_package_builtin_inverse():
    """锁定本次选型理由：我们迭代反算必须显著优于公开包的内置反算。

    若上游包修复了内置反算（残差 < 0.05 m），本断言会失败——那时应重新评估是否改回内置实现。
    """
    import coordTransform
    from inference.spatial.gcj02 import _haversine_m
    builtin_max = 0.0
    ours_max = 0.0
    for lng, lat in DOMESTIC_POINTS:
        g_lng, g_lat = coordTransform.wgs84_to_gcj02(lng, lat)
        b_lng, b_lat = coordTransform.gcj02_to_wgs84(g_lng, g_lat)
        builtin_max = max(builtin_max, _haversine_m(lng, lat, b_lng, b_lat))
        o_lng, o_lat = gcj02_to_wgs84(g_lng, g_lat)
        ours_max = max(ours_max, _haversine_m(lng, lat, o_lng, o_lat))
    assert ours_max < 0.05, ours_max
    assert builtin_max > ours_max, (builtin_max, ours_max)


def test_out_of_china_points_are_not_offset():
    """境外点不做偏移（坐标不变）。"""
    for lng, lat in OVERSEAS_POINTS:
        assert is_out_of_china(lng, lat) is True
        g_lng, g_lat = wgs84_to_gcj02(lng, lat)
        assert abs(g_lng - lng) < 1e-9
        assert abs(g_lat - lat) < 1e-9


def test_domestic_points_are_offset_in_the_expected_direction():
    """境内点应有数百米量级偏移（非零即可，具体量级不作精度声明）。"""
    for lng, lat in DOMESTIC_POINTS:
        g_lng, g_lat = wgs84_to_gcj02(lng, lat)
        assert abs(g_lng - lng) > 1e-4 or abs(g_lat - lat) > 1e-4


def test_two_independent_implementations_agree():
    """coordTransform 与仓库自写实现的差异应极小（一致性证据，非真值证据）。"""
    max_delta, deltas = cross_impl_max_delta_m(DOMESTIC_POINTS)
    assert len(deltas) == len(DOMESTIC_POINTS)
    assert max_delta < 1.0, (max_delta, deltas)


def test_axis_order_is_lng_lat():
    """轴序固定为 (lng, lat)：交换轴会得到不同结果，说明实现确实区分轴序。"""
    lng, lat = DOMESTIC_POINTS[0]
    a = wgs84_to_gcj02(lng, lat)
    b = wgs84_to_gcj02(lat, lng)
    assert a != b


def test_gcj02_to_wgs84_is_available_and_finite():
    lng, lat = DOMESTIC_POINTS[0]
    g_lng, g_lat = wgs84_to_gcj02(lng, lat)
    b_lng, b_lat = gcj02_to_wgs84(g_lng, g_lat)
    assert abs(b_lng - lng) < 1e-6
    assert abs(b_lat - lat) < 1e-6
