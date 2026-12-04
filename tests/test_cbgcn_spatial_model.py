"""WP3 空间建模组件的不变量测试（含泄漏检查的**负控制**）。

负控制是重点：如果泄漏检查对一个**故意注入**的参考面不报错，它就不是有效判据。
"""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from cbgcn_model import build_h0  # noqa: E402
from cbgcn_task import (build_spatial_units, cooccurrence_edges,  # noqa: E402
                        leakage_check, shapely_transform)


def test_leakage_check_passes_on_clean_dataset():
    """干净数据：无参考面进入模型输入 → PASS。"""
    units = [{'id': 0, 'x_km': 0.0, 'y_km': 0.0, 'geom': box(0, 0, 1, 1)},
             {'id': 1, 'x_km': 5.0, 'y_km': 5.0, 'geom': box(5, 5, 6, 6)}]
    # 参考面在 km 平面，与单元不重叠（leakage_check 内部会把参考面投影到 km，
    # 故这里用极小的远端面）
    ref = [{'geom': shapely_transform(box(0.0, 0.0, 1e-4, 1e-4))}]
    res = leakage_check({'units': units, 'reference_faces': ref, 'aois': {}})
    assert res['passed'], res


def test_leakage_check_fails_on_injected_reference_face():
    """负控制：把参考面本身塞进空间单元 → 必须 FAIL。"""
    units = [{'id': 0, 'x_km': 0.0, 'y_km': 0.0, 'geom': box(0, 0, 1, 1)},
             {'id': 1, 'x_km': 5.0, 'y_km': 5.0, 'geom': box(5, 5, 6, 6)}]
    ref_geom = shapely_transform(box(0, 0, 1, 1))
    ref = [{'geom': box(0, 0, 1, 1)}]
    # 单位几何与参考面完全重合 → 必须被抓到
    units[0]['geom'] = shapely_transform(box(0, 0, 1, 1))
    res = leakage_check({'units': units, 'reference_faces': ref, 'aois': {}})
    assert not res['passed'], '负控制失败：泄漏检查没抓到注入的参考面'
    assert res['problems'], '负控制失败：problems 为空'


def test_leakage_check_fails_on_reference_edge():
    """负控制：图边来自参考面分组 → 必须 FAIL。"""
    units = [{'id': 0, 'x_km': 0.0, 'y_km': 0.0, 'geom': box(0, 0, 1, 1)}]
    ref = [{'geom': box(0, 0, 1e-4, 1e-4)}]
    res = leakage_check({'units': units, 'reference_faces': ref, 'aois': {},
                         'edges': [(0, 0, 'REF')]})
    assert not res['passed'], '负控制失败：参考面来源的边未被检出'


def test_spatial_units_are_disjoint_and_cover_bbox():
    """Voronoi 空间单元互不重叠（面积和 ≈ 研究范围面积）。"""
    units = build_spatial_units(bbox=(112.95, 28.18, 112.97, 28.20))
    assert len(units) > 50
    total = sum(u['geom'].area for u in units)
    # 单元是经纬度几何，面积单位是 deg²；只断言"没有明显空洞/重叠爆炸"
    bbox_area = (112.97 - 112.95) * (28.20 - 28.18)
    assert 0.5 * bbox_area < total < 1.5 * bbox_area, total


def test_h0_initialization_follows_equation_1():
    """式(1)：有点位 → 占比 argmax 独热；无点位 → 均匀初始化。"""
    counts = np.array([[2.0, 1.0, 0.0],
                       [0.0, 0.0, 0.0]], dtype=np.float32)
    h0 = build_h0(counts, 3)
    assert h0[0, 0] == 2.0 / 3.0 and h0[0, 1] == 1.0 / 3.0
    assert np.allclose(h0[1], 1.0 / 3.0)     # 无点位 → 均匀
    assert np.allclose(h0.sum(axis=1), 1.0)


def test_cooccurrence_edges_only_connect_vp_to_vn_in_same_group():
    """式(2)–(5)：边只连同块面内的 V_p↔V_n。"""
    units = [{'id': i, 'x_km': float(i), 'y_km': 0.0} for i in range(6)]
    group = np.array([0, 0, 0, 1, 1, 1])
    labeled = np.array([True, True, False, True, False, False])
    edges = cooccurrence_edges(units, group, labeled, 'EA', max_per_node=2)
    assert edges
    for i, j, t in edges:
        assert t == 'EA'
        assert group[i] == group[j], '边跨了块面'
        assert labeled[i] != labeled[j], '边连接了同类节点（V_p↔V_n 约束被破）'


def test_cooccurrence_edges_respect_max_per_node_cap():
    """工程上限生效：每个 V_p 最多连 max_per_node 个 V_n。"""
    units = [{'id': i, 'x_km': float(i), 'y_km': 0.0} for i in range(20)]
    group = np.zeros(20, dtype=int)
    labeled = np.zeros(20, dtype=bool)
    labeled[0] = True
    edges = cooccurrence_edges(units, group, labeled, 'EA', max_per_node=3)
    assert len(edges) == 3
