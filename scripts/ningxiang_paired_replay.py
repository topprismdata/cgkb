#!/usr/bin/env python3
"""R03-01b：宁乡 79.6 km 的 2×2 配对复算（隔离「bbox 预过滤」与「采样实现」两个因素）。

背景
----
`scripts/t02_crs_probe.py` 有两处实现缺陷：
1. `sample_ring`：`ring.interpolate(ring.length * i/(n-1), normalized=True)` —— 把**绝对弧长**
   传给 `normalized=True`（该参数要求 [0,1] 的比例）→ 采样点非均匀；环长 >1 度时多数采样点被
   截断到环末端，中位距离由少数点支配。
2. 键名 `*_median_m` 存的是**度**（0.0008 量级），单位标签错误。

本脚本用同一距离口径（点到边界最近距离，投影到局部 km）做 2×2：
    bbox 预过滤  ON / OFF   ×   采样  原样（broken）/ 均匀（uniform）
→ 只有这样才能判定 79.6 km 由哪个因素造成，而不是用面积指标替换后直接宣称因果。

产物：build-output/coverage-audit-v1/ningxiang-paired-replay.json
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapefile
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_fence  # noqa: E402

OUT = ROOT / 'build-output/coverage-audit-v1'
HUNAN_VILL = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'
PROBE_BBOX = (112.75, 27.70, 114.55, 28.70)
CS = ['芙蓉区', '天心区', '岳麓区', '开福区', '雨花区', '望城区', '长沙县', '浏阳市', '宁乡市']
STEP_DEG = 0.002          # 与探针相同的名义步长（度）
PROJ_KX = 111.32          # km/deg lon（随纬度调整）
PROJ_KY = 110.57          # km/deg lat


def sample_broken(poly, step_deg=STEP_DEG):
    """复刻探针实现（normalized=True 传绝对弧长）。"""
    ring = poly.exterior
    n = max(2, int(ring.length / step_deg) + 1)
    pts = []
    for i in range(n):
        p = ring.interpolate(ring.length * i / (n - 1), normalized=True)
        pts.append((p.x, p.y))
    return pts


def sample_uniform(poly, step_deg=STEP_DEG):
    """正确实现：绝对弧长、normalized=False（默认），均匀取样。"""
    ring = poly.exterior
    n = max(2, int(math.ceil(ring.length / step_deg)))
    return [(ring.interpolate(ring.length * i / n).x, ring.interpolate(ring.length * i / n).y)
            for i in range(n)]


def sample_geom(geom, mode):
    polys = [geom] if geom.geom_type == 'Polygon' else list(geom.geoms)
    pts = []
    for p in polys:
        pts += sample_broken(p) if mode == 'broken' else sample_uniform(p)
    return pts


def proj_km(geom, lat0):
    kx = PROJ_KX * math.cos(math.radians(lat0))
    return shapely.transform(geom, lambda c: np.column_stack([c[:, 0] * kx, c[:, 1] * PROJ_KY]))


def dist_km(pts, target_km, lat0):
    kx = PROJ_KX * math.cos(math.radians(lat0))
    xy = np.array([[x * kx, y * PROJ_KY] for x, y in pts])
    if len(xy) == 0:
        return np.zeros(0)
    return np.asarray(shapely.distance(shapely.points(xy), target_km), dtype=float)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = shapefile.Reader(str(HUNAN_VILL))
    geoms = []
    for s in r.iterShapes():
        g = shape(s.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        if not g.is_empty:
            geoms.append(g)
    feats = build_fence.load_osm_boundaries(
        str(ROOT / 'data/t01/sources/OSM_raw/t03-admin-boundaries.geojson'), min_al=6, max_al=6)
    osm_d = {f['name']: f['geom'] for f in feats if (f.get('name') or '') in CS}
    print(f'T02 村面 {len(geoms)} | OSM 区 {len(osm_d)}', flush=True)

    bbox = shapely.box(*PROBE_BBOX)

    # 每个区的 T02 面（按质心归属；两种 bbox 模式）
    per_d = {}
    for n, dgeom in osm_d.items():
        sel_full = [g for g in geoms if dgeom.contains(g.representative_point())]
        sel_bbox = [g for g in geoms
                    if g.intersects(bbox) and dgeom.contains(g.representative_point())]
        per_d[n] = {
            'n_polys_full': len(sel_full),
            'n_polys_bbox': len(sel_bbox),
            'union_full': unary_union(sel_full) if sel_full else None,
            'union_bbox': unary_union(sel_bbox) if sel_bbox else None,
        }
        print(f'  {n}: full={len(sel_full)} bbox={len(sel_bbox)}', flush=True)

    out = {'step_deg': STEP_DEG, 'probe_bbox': PROBE_BBOX,
           'units': 'km（投影到区质心纬度的局部等距圆柱）',
           'per_district': {}}
    for n in CS:
        d = per_d[n]
        lat0 = osm_d[n].centroid.y
        osm_km = proj_km(osm_d[n], lat0)
        row = {}
        for umode, ukey in (('full', 'union_full'), ('bbox', 'union_bbox')):
            u = d[ukey]
            if u is None or u.is_empty:
                row[f'A_{umode}_broken_km'] = None
                row[f'A_{umode}_uniform_km'] = None
                continue
            u_km = proj_km(u, lat0)
            tb = u_km.boundary
            for smode in ('broken', 'uniform'):
                pts = sample_geom(osm_d[n], smode)
                dd = dist_km(pts, tb, lat0)
                row[f'A_{umode}_{smode}_km'] = {
                    'n_samples': len(pts),
                    'median': round(float(np.median(dd)), 4) if len(dd) else None,
                    'mean': round(float(dd.mean()), 4) if len(dd) else None,
                    'p90': round(float(np.percentile(dd, 90)), 4) if len(dd) else None,
                    'max': round(float(dd.max()), 4) if len(dd) else None,
                }
        row['n_polys_full'] = d['n_polys_full']
        row['n_polys_bbox'] = d['n_polys_bbox']
        out['per_district'][n] = row

    (OUT / 'ningxiang-paired-replay.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')

    print('\n=== 2×2 中位距离（km） ===')
    print(f"{'区':6s} {'全量/broken':>12s} {'全量/uniform':>13s} {'bbox/broken':>12s} {'bbox/uniform':>13s}")
    for n in CS:
        row = out['per_district'][n]
        def m(k):
            v = row.get(k)
            return f"{v['median']:.3f}" if isinstance(v, dict) else "—"
        print(f"{n:6s} {m('A_full_broken_km'):>12s} {m('A_full_uniform_km'):>13s} "
              f"{m('A_bbox_broken_km'):>12s} {m('A_bbox_uniform_km'):>13s}")
    print('\nWROTE', OUT / 'ningxiang-paired-replay.json')


if __name__ == '__main__':
    main()