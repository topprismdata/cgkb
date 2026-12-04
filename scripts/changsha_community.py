"""长沙社区层（v2 · 2026-12-01 GPT 方法论裁决后口径）。

命名与定位（GPT 裁决 C1 资产处置表）：
- S1 OSM 锚点层        → **公开地名点供给画像**（OSM place=quarter / neighbourhood）
- S2 社区候选范围      → **NASUP 最近锚空间代理分区**（锚点代理影响区，geometry_status=PROXY）
- S3 名称匹配          → **社区实体关联候选**（名称关联 ≠ 实体身份 ≠ 空间归属）
- S4 leave-anchor-out  → **锚点缺失扰动实验**（Anchor Dropout Sensitivity Test）
- 锚密度门槛           → **输入可用性筛选门槛**（不再是社区围栏发布条件）

口径要点：
- 匹配率是公开数据供给事实，不是方法缺陷；但名称关联存在歧义，单独统计（C07）。
- 代理影响区不是社区几何真值，不进 L5 社区围栏表。
- 距离统一走局部等距投影（km），面积走 km²（原实现用度与 deg²）。
- 主口径为**区内约束**分配；全市口径作为敏感性对照（跨区分配会披露）。
- 全部自动化，无手工核验（D10）。
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_analysis import (LocalProjection, assign_nearest,  # noqa: E402
                             classify_unit_type, leave_anchor_out,
                             load_anchors, match_anchor_names)

OSM_PBF = ROOT / 'data/t01/sources/OSM_raw/china-latest.osm.pbf'
OSM_GEOJSON = ROOT / 'data/t01/sources/OSM_raw/t03-admin-boundaries.geojson'
D03_VILL = ROOT / 'data/t01/raw/D03/villages_v1.json.gz'
T02_HUNAN = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'
OUT_DIR = ROOT / 'build-output/changsha-pilot-v1'

CS_DISTRICTS = [
    ('430102000000', '芙蓉区'), ('430103000000', '天心区'), ('430104000000', '岳麓区'),
    ('430105000000', '开福区'), ('430111000000', '雨花区'), ('430112000000', '望城区'),
    ('430121000000', '长沙县'), ('430181000000', '浏阳市'), ('430182000000', '宁乡市'),
]
QUALIFIERS = ('长沙',)
# 投影参考纬度：长沙市中心（≈ 112.94E, 28.23N）
PROJ = LocalProjection(lat0=28.23, lon0=112.94)


def load_osm_districts():
    """OSM AL=6 边界 by 区名。"""
    import build_fence
    feats = build_fence.load_osm_boundaries(str(OSM_GEOJSON), min_al=4, max_al=6)
    out = {}
    for _code, name in CS_DISTRICTS:
        hit = [f for f in feats if f['al'] == 6 and f['name'] == name]
        if hit:
            out[name] = hit[0]['geom']
    return out


def load_d03_communities():
    """D03 社区（type=社区）by 区名。"""
    import gzip
    with gzip.open(D03_VILL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    out = {}
    for code, name in CS_DISTRICTS:
        vs = (vg.get(code) or {}).get('villages') or []
        out[name] = [v['name'] for v in vs if (v.get('type') or '') == '社区']
    return out


def assign_district(anchors, dist_geoms):
    """锚点 → OSM AL=6 区归属。

    STRtree.query 只返回 bbox 候选 → 必须再做精确 contains 判定，
    否则同名邻区会被误归属（实测长沙 154 锚中 59 个曾被误归属）。
    """
    names = list(dist_geoms)
    tree = STRtree([dist_geoms[n] for n in names])
    by_district = defaultdict(list)
    for a in anchors:
        pt = shape({'type': 'Point', 'coordinates': [a['x'], a['y']]})
        a['district'] = None
        for idx in tree.query(pt):
            if dist_geoms[names[idx]].contains(pt):
                a['district'] = names[idx]
                by_district[names[idx]].append(a)
                break
    return by_district


def _unit_geoms():
    """长沙域内 T02 村级面（质心落在 9 区 union 内），带类型与 km 面积。"""
    import shapefile
    import t02_dbf_v2

    recs, _fields, _enc = t02_dbf_v2.read_dbf(str(T02_HUNAN.with_suffix('.dbf')))
    shapes = shapefile.Reader(str(T02_HUNAN)).shapes()
    all_units = []
    for rec, shp in zip(recs, shapes):
        g = shape(shp.__geo_interface__)
        if g.is_empty:
            continue
        c = g.centroid
        all_units.append({'name': str(rec.get('CJDCQMC') or '').strip(),
                          'town': str(rec.get('XZXZQMC') or '').strip(),
                          'x': c.x, 'y': c.y, 'geom': g})
    return all_units


def run_supply():
    """锚点供给 + D03 社区名名称关联（含歧义结构）。"""
    dist_geoms = load_osm_districts()
    anchors = load_anchors(str(OSM_PBF))
    by_district = assign_district(anchors, dist_geoms)
    d03_comm = load_d03_communities()

    per_district = {}
    tot_c = tot_a = tot_m = 0
    tot_ambig = 0
    for _code, name in CS_DISTRICTS:
        an = by_district.get(name, [])
        comms = d03_comm.get(name, [])
        res = match_anchor_names([a['name'] for a in an], comms, qualifiers=QUALIFIERS)
        per_district[name] = {
            'd03_communities': len(comms),
            'anchors': len(an),
            'quarter': sum(1 for a in an if a['place'] == 'quarter'),
            'neighbourhood': sum(1 for a in an if a['place'] == 'neighbourhood'),
            'matched': len(res['matched']),
            'match_rate_pct': round(len(res['matched']) / len(comms) * 100, 1) if comms else 0.0,
            'one_to_many': len(res['one_to_many']),
            'many_to_one': len(res['many_to_one']),
            'ambiguity_rate_pct': res['ambiguity_rate_pct'],
            'matched_names': [m[0] for m in res['matched']],
            'unmatched_names': list(res['unmatched']),
            'one_to_many_detail': [list(x) for x in res['one_to_many']],
            'many_to_one_detail': [list(x) for x in res['many_to_one']],
        }
        tot_c += len(comms)
        tot_a += len(an)
        tot_m += len(res['matched'])
        tot_ambig += res['n_ambiguous_pairs']

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cs_anchors = [a for a in anchors if a.get('district')]
    osm_ids = [a.get('osm_id') for a in cs_anchors if a.get('osm_id')]
    (OUT_DIR / 'anchors.json').write_text(json.dumps(
        {'anchors': cs_anchors,
         'national_anchor_count': len(anchors),
         'unique_osm_ids': len(set(osm_ids)),
         'anchors_without_osm_id': sum(1 for a in cs_anchors if not a.get('osm_id')),
         'unique_anchor_names': len(set(a['name'] for a in cs_anchors)),
         'unique_name_district_pairs': len(set((a['name'], a.get('district'))
                                               for a in cs_anchors)),
         'per_district_anchor_counts': {
             n: dict(Counter(a['place'] for a in by_district.get(n, [])))
             for n, _ in CS_DISTRICTS}},
        ensure_ascii=False, indent=1), encoding='utf-8')
    (OUT_DIR / 'anchor-match.json').write_text(json.dumps(
        {'per_district': per_district,
         'totals': {'d03_communities': tot_c, 'anchors': tot_a, 'matched': tot_m,
                    'match_rate_pct': round(tot_m / tot_c * 100, 1) if tot_c else 0.0,
                    'ambiguous_pairs': tot_ambig,
                    'ambiguity_rate_pct': round(tot_ambig / max(1, tot_c) * 100, 2)}},
        ensure_ascii=False, indent=1), encoding='utf-8')

    print(f'长沙 D03 社区 {tot_c} | 锚点 {tot_a} | 名称关联命中 {tot_m} '
          f'({tot_m / tot_c * 100:.1f}%) | 歧义对 {tot_ambig}')
    for _code, name in CS_DISTRICTS:
        d = per_district[name]
        print(f"  {name}: D03社区 {d['d03_communities']} | 锚点 {d['anchors']} "
              f"(q={d['quarter']} n={d['neighbourhood']}) | 命中 {d['matched']} "
              f"({d['match_rate_pct']}%) | 一对多 {d['one_to_many']} 多对一 {d['many_to_one']}")


def _anchor_index_by_district(anchors):
    idx = defaultdict(list)
    for i, a in enumerate(anchors):
        idx[a.get('district')].append(i)
    return idx


def run_nasup():
    """NASUP 最近锚空间代理分区（社区域，主口径=区内约束）。

    三个单元域分开处理（C03）：
    - 社区型单元      → NASUP 主产物（geometry_status=PROXY）
    - 行政村型单元    → 单独一域，**不与社区混算**（类别错误）
    - 街道级聚合面    → 不参与分配（无法拆分到社区，geometry_status=AGGREGATED）
    """
    anchors = json.loads((OUT_DIR / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    dist_geoms = load_osm_districts()
    assign_district(anchors, dist_geoms)
    all_units = _unit_geoms()
    cs_fence = unary_union(list(dist_geoms.values()))
    cs_units = [u for u in all_units
                if cs_fence.contains(shape({'type': 'Point',
                                            'coordinates': [u['x'], u['y']]}))]

    # 单元 → 所属区（质心包含）
    names = list(dist_geoms)
    tree = STRtree([dist_geoms[n] for n in names])
    for u in cs_units:
        pt = shape({'type': 'Point', 'coordinates': [u['x'], u['y']]})
        u['district'] = None
        for idx in tree.query(pt):
            if dist_geoms[names[idx]].contains(pt):
                u['district'] = names[idx]
                break
        u['unit_type'] = classify_unit_type(u['name'])
        u['x_km'], u['y_km'] = PROJ.to_km(u['x'], u['y'])
        u['area_km2'] = _planar_area_km2(u['geom'])

    anchors_km = PROJ.project_items(anchors)
    idx_by_d = _anchor_index_by_district(anchors)

    domains = {
        'community_units': [u for u in cs_units if u['unit_type'] == '社区'],
        'administrative_village_units': [u for u in cs_units if u['unit_type'] == '行政村'],
        'aggregated_street_units': [u for u in cs_units if u['unit_type'] == '街道聚合面'],
        'other_units': [u for u in cs_units if u['unit_type'] == '其他'],
    }

    results = {}
    for dom, units in domains.items():
        if not units:
            results[dom] = {'units': 0}
            continue
        # 主口径：区内约束（候选集 = 本区锚点）
        cand = [idx_by_d.get(u['district'], []) for u in units]
        assign_in = assign_nearest(units, anchors_km, candidates_by_unit=cand)
        # 对照口径：全市最近锚（跨区分配会披露）
        assign_all = assign_nearest(units, anchors_km)
        cross = sum(1 for u, (ia, _), (ib, _) in zip(units, assign_in, assign_all)
                    if ia is not None and ib is not None and ia != ib)
        unassigned = [u for u, (ia, _d) in zip(units, assign_in) if ia is None]
        grouped = defaultdict(list)
        for u, (ia, _d) in zip(units, assign_in):
            if ia is not None:
                grouped[ia].append(u)
        feats, total_area = [], 0.0
        for ai, us in grouped.items():
            geom = unary_union([u['geom'] for u in us])
            area_km2 = sum(u['area_km2'] for u in us)
            total_area += area_km2
            feats.append({
                'type': 'Feature',
                'geometry': json.loads(json.dumps(shape(geom).__geo_interface__)),
                'properties': {
                    'anchor_name': anchors[ai]['name'], 'place': anchors[ai]['place'],
                    'osm_id': anchors[ai].get('osm_id', ''),
                    'district': anchors[ai].get('district'),
                    'units': len(us), 'area_km2': round(area_km2, 4),
                    'geometry_status': 'PROXY',
                    'product': 'NASUP_anchor_influence_region'},
            })
        n_assigned = sum(1 for _u, (ia, _d) in zip(units, assign_in) if ia is not None)
        results[dom] = {
            'units': len(units),
            'units_assigned_in_district': n_assigned,
            'units_unassigned_in_district': len(unassigned),
            'unassigned_area_km2': round(sum(u['area_km2'] for u in unassigned), 4),
            'total_area_km2': round(sum(u['area_km2'] for u in units), 4),
            'assigned_area_km2': round(total_area, 4),
            'geometry_coverage_pct': round(
                total_area / sum(u['area_km2'] for u in units) * 100, 2) if units else 0.0,
            'cross_district_delta_vs_global': cross,
            'cross_district_delta_pct': round(cross / len(units) * 100, 2),
            'anchors_used': len(grouped),
            'anchors_available': len(anchors),
            'empty_anchor_count': len(anchors) - len(grouped),
            'features': feats,
        }

    # 代理影响区 GeoJSON（只出社区域；行政村域另出，不混）
    for dom, key in (('community_units', 'anchor-influence-regions.geojson'),
                     ('administrative_village_units', 'anchor-influence-regions-village.geojson')):
        feats = results.get(dom, {}).get('features', [])
        fc = {'type': 'FeatureCollection', 'features': feats}
        (OUT_DIR / key).write_text(json.dumps(fc, ensure_ascii=False), encoding='utf-8')
        for dom2 in ('community_units', 'administrative_village_units',
                     'aggregated_street_units', 'other_units'):
            results.get(dom2, {}).pop('features', None)

    summary = {
        'product': 'NASUP_nearest_anchor_spatial_unit_partition',
        'geometry_status': 'PROXY',
        'disclaimer': '锚点代理影响区，非社区几何真值，不进 L5 社区围栏表',
        'projection': {'type': 'local_equirectangular', 'lat0': PROJ.lat0,
                       'lon0': PROJ.lon0,
                       'km_per_deg_lon': round(PROJ.km_per_deg_lon, 4),
                       'km_per_deg_lat': round(PROJ.km_per_deg_lat, 4)},
        'domains': results,
        'anchors_total': len(anchors),
    }
    (OUT_DIR / 'nasup-summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('NASUP:', json.dumps(
        {k: {kk: v.get(kk) for kk in ('units', 'units_assigned_in_district',
                                      'units_unassigned_in_district',
                                      'geometry_coverage_pct',
                                      'cross_district_delta_pct')}
         for k, v in results.items()}, ensure_ascii=False))
    return summary


def _planar_area_km2(geom):
    """投影平面下的多边形面积（km²）。用质心处的局部缩放做等距投影后计算。"""
    from shapely.affinity import affine_transform
    kx = PROJ.km_per_deg_lon
    ky = PROJ.km_per_deg_lat
    g = affine_transform(geom, [kx, 0, 0, ky, 0, 0])
    return abs(g.area)


def run_dropout():
    """锚点缺失扰动实验（Anchor Dropout Sensitivity Test）。"""
    anchors = json.loads((OUT_DIR / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    dist_geoms = load_osm_districts()
    assign_district(anchors, dist_geoms)
    fence = json.loads((OUT_DIR / '长沙市-five-level-fence.geojson').read_text(encoding='utf-8'))
    units = []
    for f in fence['features']:
        p = f['properties']
        if p['level'] != 5:
            continue
        g = shape(f['geometry'])
        c = g.centroid
        u = {'name': p['unit'], 'x': c.x, 'y': c.y, 'unit_type': classify_unit_type(p['unit'])}
        u['x_km'], u['y_km'] = PROJ.to_km(c.x, c.y)
        u['area_km2'] = _planar_area_km2(g)
        units.append(u)
    names = list(dist_geoms)
    tree = STRtree([dist_geoms[n] for n in names])
    for u in units:
        pt = shape({'type': 'Point', 'coordinates': [u['x'], u['y']]})
        u['district'] = None
        for idx in tree.query(pt):
            if dist_geoms[names[idx]].contains(pt):
                u['district'] = names[idx]
                break

    anchors_km = PROJ.project_items(anchors)
    idx_by_d = _anchor_index_by_district(anchors)
    out = {}
    for dom in ('社区', '行政村', '街道聚合面', 'ALL'):
        sel = [u for u in units if dom == 'ALL' or u['unit_type'] == dom]
        if not sel:
            out[dom] = {'units': 0}
            continue
        cand = [idx_by_d.get(u['district'], []) for u in sel]
        res = leave_anchor_out(sel, anchors_km, candidates_by_unit=cand,
                               unit_area_km2=[u['area_km2'] for u in sel])
        out[dom] = {'units': len(sel), 'summary': res['summary'],
                    'fragments': res['fragments'], 'n_i': res['n_i']}
    payload = {
        'product': 'anchor_dropout_sensitivity_test',
        'disclaimer': '结构诊断，非精度；outside_neighborhood_ripple 恒 0（构造保证，仅 sanity check）',
        'projection': {'lat0': PROJ.lat0, 'lon0': PROJ.lon0},
        'domains': out,
    }
    (OUT_DIR / 'anchor-dropout.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    for dom in ('社区', '行政村', '街道聚合面', 'ALL'):
        if out.get(dom, {}).get('summary'):
            print('DROPOUT', dom, json.dumps(out[dom]['summary'], ensure_ascii=False))
    return payload


if __name__ == '__main__':
    if '--nasup' in sys.argv:
        run_nasup()
    elif '--dropout' in sys.argv:
        run_dropout()
    elif '--all' in sys.argv:
        run_supply()
        run_nasup()
        run_dropout()
    else:
        run_supply()
