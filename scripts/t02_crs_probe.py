"""T02 坐标系实测判定 · 第三版（边界贴合度 + 向量化，加速）。

优化：每个区的 T02 面只 union 一次；坐标变体通过**整体平移已 union 的结果**实现
（纯平移对 union 是精确的）→ 避免重复 union；距离用 shapely 2 向量化 API。
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from frozen_gs84_to_gcj02 import gcj02_to_wgs84  # noqa: E402

T02 = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'
BUILDINGS = ROOT / 'build-output/changsha-pilot-v1/osm-buildings.npz'
OUT = ROOT / 'build-output/changsha-pilot-v1/t02-crs-probe.json'
BBOX = (112.75, 27.70, 114.55, 28.70)
CS_DISTRICTS = ['芙蓉区', '天心区', '岳麓区', '开福区', '雨花区', '望城区',
                '长沙县', '浏阳市', '宁乡市']


def load_t02():
    import shapefile
    import t02_dbf_v2
    recs, _f, _e = t02_dbf_v2.read_dbf(str(T02.with_suffix('.dbf')))
    rdr = shapefile.Reader(str(T02))
    out = []
    for idx, shp in enumerate(rdr.iterShapes()):
        if idx >= len(recs):
            break
        sx0, sy0, sx1, sy1 = shp.bbox
        if sx1 < BBOX[0] or sx0 > BBOX[2] or sy1 < BBOX[1] or sy0 > BBOX[3]:
            continue
        g = shape(shp.__geo_interface__)
        if not g.is_empty:
            out.append(g)
    return out


def shift(geom, dlon, dlat):
    if geom.is_empty:
        return geom
    out = shapely.transform(geom, lambda c: np.column_stack([c[:, 0] + dlon,
                                                               c[:, 1] + dlat]))
    return out


def sample_ring(geom, step_deg=0.002):
    """沿外环**均匀**取样。

    R03-01b 更正（2026-12-02）：原实现 `ring.interpolate(ring.length * i/(n-1), normalized=True)`
    把**绝对弧长**传给 `normalized=True`（该参数要求 [0,1] 的比例）→ 采样点非均匀；
    环长 >1 度时多数位置被截断到环末端，中位距离由少数点支配。现改为绝对弧长 + 默认 normalized=False。
    """
    lines = [geom] if geom.geom_type == 'Polygon' else list(geom.geoms)
    pts = []
    for poly in lines:
        ring = poly.exterior
        n = max(2, int(np.ceil(ring.length / step_deg)))
        for i in range(n):
            p = ring.interpolate(ring.length * i / n)
            pts.append((p.x, p.y))
    return np.array(pts) if pts else np.zeros((0, 2))


def dist_to(pts, target, lat0=None):
    """点到（多段）边界的距离，**单位：米**。

    R03-01b 更正（2026-12-02）：原实现直接以**度**返回，却把结果写进 `*_m` 键（单位错标）。
    现投影到区质心纬度的局部等距圆柱（km/deg: lon 111.32*cos(lat0), lat 110.57）后再算距离。
    """
    if len(pts) == 0:
        return np.zeros(0)
    if lat0 is None:
        return np.asarray(shapely.distance(shapely.points(pts), target), dtype=float) * 1000.0
    kx = 111.32 * np.cos(np.radians(lat0))
    ky = 110.57
    xy = np.column_stack([pts[:, 0] * kx, pts[:, 1] * ky])
    tgt = shapely.transform(target, lambda c: np.column_stack([c[:, 0] * kx, c[:, 1] * ky]))
    return np.asarray(shapely.distance(shapely.points(xy), tgt), dtype=float) * 1000.0


def main():
    geoms = load_t02()
    data = np.load(BUILDINGS, allow_pickle=True)
    bxy = data['xy']
    m = ((bxy[:, 0] >= BBOX[0]) & (bxy[:, 0] <= BBOX[2])
         & (bxy[:, 1] >= BBOX[1]) & (bxy[:, 1] <= BBOX[3]))
    bxy = bxy[m]

    import build_fence
    feats = build_fence.load_osm_boundaries(
        str(ROOT / 'data/t01/sources/OSM_raw/t03-admin-boundaries.geojson'),
        min_al=6, max_al=6)
    osm_d = {f['name']: f['geom'] for f in feats if f['name'] in CS_DISTRICTS}
    print(f'T02 面 {len(geoms)} | OSM 区 {len(osm_d)} | OSM 楼栋 {len(bxy)}', flush=True)

    gl, ga = bxy[:, 0], bxy[:, 1]
    wlon, wlat = gcj02_to_gcj02 = gcj02_to_wgs84(gl, ga)
    dlon = float((gl - wlon).mean())
    dlat = float((ga - wlat).mean())
    shift_m = float(np.hypot(dlon * 97.969, dlat * 111.195))
    print(f'GCJ-02 位移（均值）: dlon={dlon:.6f}° dlat={dlat:.6f}° ≈ {shift_m:.0f} m', flush=True)

    # 每个区的 T02 面：只 union 一次
    unions = {}
    for dname, dgeom in osm_d.items():
        t1 = time.time()
        sel = [g for g in geoms if dgeom.contains(g.representative_point())]
        if sel:
            unions[dname] = unary_union(sel)
        print(f'  union {dname}: {len(sel)} 面, {time.time() - t1:.1f}s', flush=True)
    print('unions built:', {k: len(v.geoms) if hasattr(v, "geoms") else 1
                             for k, v in unions.items()}, flush=True)

    variants = {
        'as_is': (0.0, 0.0),
        'gcj02_to_wgs84': (-dlon, -dlat),
        'opposite_shift': (dlon, -dlat),
    }
    results = {}
    for name, (dl, dt) in variants.items():
        per_d = {}
        for dname, union in unions.items():
            u = shift(union, dl, dt) if (dl or dt) else union
            osm_b = osm_d[dname].boundary
            t02_b = u.boundary
            osm_pts = sample_ring(osm_d[dname])
            t02_pts = sample_ring(u)
            lat0 = osm_d[dname].centroid.y
            dA = dist_to(osm_pts, t02_b, lat0)     # OSM 区边界 → T02 并集边界（米）
            dB = dist_to(t02_pts, osm_b, lat0)     # T02 并集边界 → OSM 区边界（米）
            per_d[dname] = {
                'A_osm_to_t02_median_m': float(np.median(dA)) if len(dA) else None,
                'A_osm_to_t02_mean_m': float(dA.mean()) if len(dA) else None,
                'B_t02_to_osm_median_m': float(np.median(dB)) if len(dB) else None,
                'B_t02_to_osm_mean_m': float(dB.mean()) if len(dB) else None,
            }
        medA = float(np.median([v['A_osm_to_t02_median_m'] for v in per_d.values()]))
        medB = float(np.median([v['B_t02_to_osm_median_m'] for v in per_d.values()]))
        results[name] = {'per_district': per_d, 'median_A_m': medA, 'median_B_m': medB}
        print(f'{name:16s} A(OSM→T02)中位={medA:8.1f} m  B(T02→OSM)中位={medB:8.1f} m',
              flush=True)

    payload = {
        'probe': 'T02 坐标系实测判定（边界贴合度判据）',
        't02_claim': 'WGS84 (EPSG:4326)（整理者声称；原始出处不详；数据 2010–2022）',
        't02_upstream_readme_statement':
            '版权/授权状态不明确；无法确认原始权利人或授权条件；建议仅用于个人研究/学术分析；'
            '不建议商业用途或作为法律/行政依据',
        'n_t02_polygons_in_bbox': len(geoms),
        'n_osm_districts': len(osm_d),
        'gcj02_offset_at_probe_area_deg': {'dlon': dlon, 'dlat': dlat},
        'gcj02_offset_at_probe_area_m': round(shift_m, 1),
        'variants': results,
        'interpretation_rule': '坐标系正确的那一版，其 A/B 中位距离应最小；'
                               '若三版差异不显著，则本判据不具区分力（如实记录）',
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', OUT)


if __name__ == '__main__':
    main()
