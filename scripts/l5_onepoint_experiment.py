#!/usr/bin/env python3
"""L5 生成实验（1 点/社区）：用 43 个「1 锚点 + T02 参考面」的社区，测生成上限。

设计
----
- 实体：43 个社区，每社区**恰好 1 个** place 锚点，且都有 T02 参照面（L5 v2）；
- 空间单元：在 43 个参考面的并集内建 150 m 网格（单元质心落在并集内）；
- 标签：每个锚点 → 其所在单元 → 该社区（1 点/类）；
- 方法：
  - NASUP（最近锚 Voronoi，几何基线，不需要学习）
  - PlainGCN / CBGCN（用 AOI/路网共现 + 距离，300 轮）
- 评价：每个社区「预测面（该类单元的并集）」对「T02 参考面」的 IoU/F1，逐社区算再平均。
- 口径：这是**生成上限实验**（1 点/社区），不是社区边界真值评估——参考面是 T02，不是权威真值。

产物：build-output/changsha-pilot-v1/alt-task/l5-onepoint-experiment.json
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point, shape, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from cbgcn_evaluate import aggregate, per_reference_metrics  # noqa: E402
from cbgcn_model import CBGCN, PlainGCN, build_h0, train_model  # noqa: E402
from cbgcn_task import build_graph, cooccurrence_edges  # noqa: E402

ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
OUT = ALT / 'l5-onepoint-experiment.json'
L5 = ROOT / 'build-output/changsha-l5-v2/changsha-l5-covered.geojson'
ANCH = ROOT / 'build-output/changsha-pilot-v1/anchors.json'
CELL_M = 150


def main():
    feats = json.load(open(L5, encoding='utf-8'))['features']
    polys = {}
    for f in feats:
        p = f['properties']
        polys[(p['district'], p['name'])] = shape(f['geometry'])

    anchors = json.load(open(ANCH, encoding='utf-8'))['anchors']
    kept = [a for a in anchors if (a['district'], a['name']) in polys]
    print(f'社区 {len(polys)} | 锚点命中 {len(kept)}', flush=True)

    names = sorted({(a['district'], a['name']) for a in kept})
    cls_of = {n: i for i, n in enumerate(names)}
    refs = [polys[n] for n in names]
    n_comm = len(refs)

    # 局部投影：以全部参考面的质心纬度/经度为原点
    lat0 = float(np.mean([g.centroid.y for g in refs]))
    lon0 = float(np.mean([g.centroid.x for g in refs]))
    kx = 111.32 * np.cos(np.radians(lat0)); ky = 110.57

    def to_km(x, y):
        return ((x - lon0) * kx, (y - lat0) * ky)

    # 参考面 → km
    refs_km = [shapely.transform(g, lambda c: np.column_stack([(c[:, 0] - lon0) * kx,
                                                               (c[:, 1] - lat0) * ky]))
               for g in refs]
    union_km = shapely.union_all(refs_km)
    minx0, miny0 = union_km.bounds[0], union_km.bounds[1]

    # 网格单元：逐个参考面在其 bbox 内生成（避免分散社区造成超大 bbox）
    step = CELL_M / 1000.0
    units = []
    seen_cells = set()
    for gi, g in enumerate(refs_km):
        gx0, gy0, gx1, gy1 = g.bounds
        i0, i1 = int((gx0 - minx0) / step), int((gx1 - minx0) / step) + 1
        j0, j1 = int((gy0 - miny0) / step), int((gy1 - miny0) / step) + 1
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                key = (i, j)
                if key in seen_cells:
                    continue
                x = minx0 + (i + 0.5) * step
                y = miny0 + (j + 0.5) * step
                p = Point(x, y)
                if not g.contains(p):
                    continue
                seen_cells.add(key)
                units.append({'x_km': x, 'y_km': y,
                              'geom': box(x - step / 2, y - step / 2, x + step / 2, y + step / 2)})
    print(f'网格单元 {len(units)}（{CELL_M} m）', flush=True)

    # 单元真类（质心落在哪个参考面）+ 标签（锚点所在单元）
    from shapely.strtree import STRtree
    tree = STRtree(refs_km)
    unit_true = np.full(len(units), -1, dtype=np.int64)
    for k, u in enumerate(units):
        pt = Point(u['x_km'], u['y_km'])
        for idx in tree.query(pt):
            if refs_km[int(idx)].contains(pt):
                unit_true[k] = int(idx)
                break
    labels = np.full(len(units), -1, dtype=np.int64)
    for a in kept:
        x, y = to_km(a['x'], a['y'])
        pt = Point(x, y)
        u_idx = None
        for k, u in enumerate(units):
            if abs(u['x_km'] - x) <= step and abs(u['y_km'] - y) <= step and u['geom'].contains(pt):
                u_idx = k
                break
        if u_idx is None:
            # 找最近单元
            d = [((u['x_km'] - x) ** 2 + (u['y_km'] - y) ** 2) for u in units]
            u_idx = int(np.argmin(d))
        labels[u_idx] = cls_of[(a['district'], a['name'])]

    n_lab = int((labels >= 0).sum())
    print(f'有标签单元 {n_lab} / 类 {n_comm}', flush=True)

    # ---- NASUP：最近锚 ----
    from scipy.spatial import cKDTree
    pts = [(to_km(a['x'], a['y']), cls_of[(a['district'], a['name'])]) for a in kept]
    xy = np.array([p[0] for p in pts])
    cls = np.array([p[1] for p in pts])
    tree_kd = cKDTree(xy)
    uxy = np.array([[u['x_km'], u['y_km']] for u in units])
    pred_nasup = cls[tree_kd.query(uxy)[1]]

    # ---- GCN ----
    counts = np.zeros((len(units), n_comm), dtype=np.float32)
    for k in range(len(units)):
        if labels[k] >= 0:
            counts[k, labels[k]] += 1
    h0 = build_h0(counts, n_comm)
    aoi_id = np.zeros(len(units), dtype=np.int64)
    road_id = np.zeros(len(units), dtype=np.int64)
    et, _ = build_graph(units, aoi_id, road_id)
    edges = set(et)
    edges |= cooccurrence_edges(units, aoi_id, counts.sum(1) > 0, 'EA', max_per_node=3)
    src = np.array([e[0] for e in edges], dtype=np.int64)
    dst = np.array([e[1] for e in edges], dtype=np.int64)
    ux = np.array([u['x_km'] for u in units]); uy = np.array([u['y_km'] for u in units])
    d = np.hypot(ux[src] - ux[dst], uy[src] - uy[dst])
    dist = (d / (d.max() or 1.0)).astype(np.float32)

    preds = {'NASUP': pred_nasup}
    for name, model in (('PlainGCN', PlainGCN(n_comm, r=32, n_layers=3, activation='relu')),
                        ('CBGCN', CBGCN(n_comm, n_aoi=1, n_road=1, r=32, n_layers=3,
                                        activation='relu'))):
        out = train_model(model, h0, np.stack([src, dst]), aoi_id, road_id, dist, labels,
                          loss_scope='labeled', epochs=300, seed=0, device='cpu')
        preds[name] = np.array([int(c) for c in out['pred']])

    # ---- 逐社区评价 ----
    res = {}
    for mname, pred in preds.items():
        groups = defaultdict(list)
        for k, c in enumerate(pred):
            if 0 <= int(c) < n_comm:
                groups[int(c)].append(units[k]['geom'])
        per = []
        for c in range(n_comm):
            g = shapely.union_all(groups[c]) if groups.get(c) else None
            per.append(per_reference_metrics(g, refs_km[c]))
        agg = aggregate(per)
        res[mname] = {'f1': round(float(agg['f1']), 4), 'iou': round(float(agg['iou']), 4),
                      'precision': round(float(agg['precision']), 4),
                      'recall': round(float(agg['recall']), 4),
                      'n_reference_areas': agg['n_reference_areas'],
                      'n_zero_iou': agg['n_with_zero_iou'],
                      'rejection_rate_pct': agg['rejection_rate_pct']}

    payload = {'experiment': 'L5 one-point generation ceiling',
               'n_communities': n_comm, 'n_grid_units': len(units), 'cell_m': CELL_M,
               'n_labeled_units': n_lab,
               'note': ('1 锚点/社区；参考面为 T02（非权威真值）；指标为 Reference-Reconstruction，'
                        '不得表述为社区边界准确率'),
               'results': res}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(res, ensure_ascii=False, indent=1))
    print('WROTE', OUT)


if __name__ == '__main__':
    main()