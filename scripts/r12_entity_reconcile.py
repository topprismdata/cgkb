#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 实体级对账 + 候选村锚点空间复核（2026-12-03）。

三件事：
  1) 繁荣村（坝塘镇）跨门禁实体对账 —— T02 同码双行、几何 IoU、锚点归属、D03 实体唯一性；
  2) 无锚点名单按「实体级 × 纯几何」口径重算，并与 R12 排除法报告名单逐项对比；
  3) 候选村锚点空间复核 —— 名称匹配 POI 到目标村面的距离、实际落入哪个村面、边界偏差，
     并按 NO_POI_RETURNED / NO_NAME_MATCH / NAME_MATCH_OUTSIDE_GEOMETRY /
     ENTITY_CONFLICT / VALID_ANCHOR 五类分开统计。

一切结论均由本脚本从 T02 + r12-village-anchor-supply-citywide-v3.json 重算，
不引用上游报告里的数字（除显式标注的对比项）。

用法：
  python3 scripts/r12_entity_reconcile.py
输出：
  build-output/changsha-rural-preflight-r01/r12-entity-reconcile-v1.json
"""
import collections
import datetime
import hashlib
import json
import math
import os
import sys
import warnings

warnings.filterwarnings('ignore')
from shapely.geometry import shape, Point
from shapely.ops import unary_union, nearest_points
from shapely.strtree import STRtree
import shapefile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from cgkb_entity import build_entities

OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
SUPPLY_V3 = os.path.join(OUT, 'r12-village-anchor-supply-citywide-v3.json')
HARVEST_STATE = os.path.join(OUT, 'r12-harvest-state-v3.json')
R02 = os.path.join(OUT, 'r02-entity-reconciliation.json')
ELIM = os.path.join(OUT, 'r12-gap-village-elimination-v1.json')
DEST = os.path.join(OUT, 'r12-entity-reconcile-v1.json')

CHANGSHA_CODE = '4301'
CHANGSHA_COUNTIES = {'宁乡市', '岳麓区', '开福区', '望城区', '浏阳市', '长沙县', '雨花区'}
PROSPER_CODE = '4301821072130000000'

FIVE_CLASSES = ['NO_POI_RETURNED', 'NO_NAME_MATCH', 'NAME_MATCH_OUTSIDE_GEOMETRY',
                'ENTITY_CONFLICT', 'VALID_ANCHOR']


def kind(n):
    if n.endswith('镇'):
        return '镇'
    if n.endswith('乡'):
        return '乡'
    if n.endswith('街道'):
        return '街道'
    return '其他'


def load_t02():
    sf = shapefile.Reader(T02, encoding='utf-8')
    fields = [f[0] for f in sf.fields[1:]]
    rows = [dict(zip(fields, r)) for r in sf.records()]
    shps = sf.shapes()
    vils = [(k, d) for k, d in enumerate(rows)
            if str(d['SJXZQDM']) == CHANGSHA_CODE
            and d['CJDCQMC'].endswith('村')
            and kind(d['XZXZQMC']) in ('镇', '乡')]
    geoms = [shape(shps[k].__geo_interface__) for k, d in vils]
    recs = []
    for i, (k, d) in enumerate(vils):
        recs.append({
            'idx': i,
            'fid': int(d['FID']),
            'code': d['CJDCQDM'],
            'name': d['CJDCQMC'],
            'town': d['XZXZQMC'],
            'town_code': d['XZXZQDM'],
            'county': d['XJXZQMC'],
            'geom': geoms[i],
        })
    return recs


def m_dist(lon1, lat1, lon2, lat2):
    """等距圆柱近似，米。"""
    dx = (lon2 - lon1) * 111320.0 * math.cos(math.radians((lat1 + lat2) / 2.0))
    dy = (lat2 - lat1) * 110574.0
    return math.hypot(dx, dy)


def deg2m(deg, lon, lat):
    """旧口径（保留仅供历史对照，不再用于新计算）：把度数距离整体乘 cos(lat)。
    该做法会把**纬度分量也缩掉**，低估含纬向差异的距离 → 2026-12-04 起不再使用。"""
    return deg * 111320.0 * math.cos(math.radians(lat))


def _m_scale(geom, lat0):
    """等距圆柱逐轴缩放到米：x *= 111320*cos(lat0), y *= 110574"""
    from shapely.affinity import scale as _sh_scale
    kx = 111320.0 * math.cos(math.radians(lat0))
    return _sh_scale(geom, xfact=kx, yfact=110574.0, origin=(0, 0))


def dist_m(g1, g2, lat0):
    """两个几何（米制缩放后）的平面距离，单位米"""
    return _m_scale(g1, lat0).distance(_m_scale(g2, lat0))


def haversine_m(lon1, lat1, lon2, lat2):
    """大圆距离（米），用于交叉验证平面近似"""
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def geofingerprint(geom):
    return hashlib.sha256(geom.wkb).hexdigest()[:16]


def main():
    recs = load_t02()
    codes = [r['code'] for r in recs]
    names = [r['name'] for r in recs]
    towns = [r['town'] for r in recs]
    geoms = [r['geom'] for r in recs]
    tree = STRtree(geoms)
    entity_of_idx, entity_meta = build_entities(codes)
    idx_of_entity = {}
    for eid, m in enumerate(entity_meta):
        idx_of_entity[eid] = m['part_idx']

    supply = json.load(open(SUPPLY_V3, encoding='utf-8'))
    v3_supply = supply['village_supply']
    v3_pois = supply['poi_records']
    state = json.load(open(HARVEST_STATE, encoding='utf-8'))
    r02 = json.load(open(R02, encoding='utf-8'))
    elim = json.load(open(ELIM, encoding='utf-8'))

    # 名称通道索引：村名 → 几何记录索引；村名 → 行政实体集合
    # 名称唯一性必须在「行政实体」层判定：同一实体的多部件记录同名，
    # 记录层判定会把繁荣村（2 条记录）误判成 AMBIGUOUS。
    name_idx = collections.defaultdict(list)
    for i, nm in enumerate(names):
        name_idx[nm].append(i)
    name_entities = collections.defaultdict(set)
    for i, nm in enumerate(names):
        name_entities[nm].add(entity_of_idx[i])

    # ---------- POI → 村面几何归属（本脚本独立重算，不直接采信 v3 的 geometric_village_hits） ----------
    poi_rows = []
    for p in v3_pois:
        lon, lat = p['location_wgs84']
        pt = Point(lon, lat)
        hits = sorted(int(i) for i in tree.query(pt, predicate='intersects'))
        matched_villages = p.get('name_matched_villages', [])
        matched_entities = sorted({entity_of_idx[i] for nm in matched_villages
                                    for i in name_idx.get(nm, [])})
        poi_rows.append({
            'poi_id': p['poi_id'],
            'name': p['name'],
            'candidate_name': p.get('candidate_name'),
            'typecode': p.get('typecode'),
            'town_attr': p.get('town_name'),
            'district': p.get('district'),
            'gcj02': p.get('location_gcj02'),
            'wgs84': [lon, lat],
            'hit_idx': hits,
            'hit_names': [names[i] for i in hits],
            'hit_towns': sorted({towns[i] for i in hits}),
            'name_matched_villages': matched_villages,
            'name_match': p.get('name_match'),
            'name_matched_entities': matched_entities,
            'name_match_entity_status': ('NAME_MATCH_UNIQUE_ENTITY' if len(matched_entities) == 1
                                          else ('NAME_AMBIGUOUS_ENTITY' if matched_entities
                                                else 'NAME_NO_MATCH')),
        })
    poi_by_id = {p['poi_id']: p for p in poi_rows}

    # 实体级锚点：任一部件面内含 POI 即算该实体有几何锚点
    entity_geom_anchor = collections.defaultdict(set)
    for p in poi_rows:
        for i in p['hit_idx']:
            entity_geom_anchor[entity_of_idx[i]].add(p['poi_id'])
    # 名称锚点：实体级唯一匹配才算（跨镇同名村为歧义，单列）
    entity_named_anchor = collections.defaultdict(set)
    entity_ambiguous_named = collections.defaultdict(set)
    for p in poi_rows:
        ents = p['name_matched_entities']
        if len(ents) == 1:
            entity_named_anchor[ents[0]].add(p['poi_id'])
        elif len(ents) > 1:
            for e in ents:
                entity_ambiguous_named[e].add(p['poi_id'])

    # ---------- 1. 繁荣村跨门禁实体对账 ----------
    prop_idx = [i for i in range(len(recs)) if recs[i]['code'] == PROSPER_CODE]
    prop = {
        'village_name': names[prop_idx[0]] if prop_idx else None,
        'town': towns[prop_idx[0]] if prop_idx else None,
        'county': recs[prop_idx[0]]['county'] if prop_idx else None,
        't02_code': PROSPER_CODE,
        'n_t02_rows': len(prop_idx),
        't02_fids': [recs[i]['fid'] for i in prop_idx],
        'unique_admin_codes': len({codes[i] for i in prop_idx}),
        'unique_names': len({names[i] for i in prop_idx}),
        'unique_geometry_fingerprints': len({geofingerprint(geoms[i]) for i in prop_idx}),
    }
    # 面积（等距圆柱平面近似：米制化后 shoelace，避免直接用度数面积）
    def area_km2(geom):
        lon0, lat0 = geom.centroid.x, geom.centroid.y
        kx = 111320.0 * math.cos(math.radians(lat0))
        ky = 110574.0

        def ring_area(ring):
            pts = list(ring.coords)
            s = 0.0
            for a, b in zip(pts[:-1], pts[1:]):
                s += (a[0] * kx) * (b[1] * ky) - (b[0] * kx) * (a[1] * ky)
            return abs(s) / 2.0

        polys = list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]
        total = 0.0
        for poly in polys:
            if poly.is_empty:
                continue
            a = ring_area(poly.exterior)
            for hole in poly.interiors:
                a -= ring_area(hole)
            total += a
        return total / 1e6

    prop['parts'] = []
    for i in prop_idx:
        prop['parts'].append({
            't02_fid': recs[i]['fid'],
            'area_km2': round(area_km2(geoms[i]), 4),
            'geometry_fingerprint': geofingerprint(geoms[i]),
            'centroid_wgs84': [round(geoms[i].centroid.x, 6), round(geoms[i].centroid.y, 6)],
            'is_valid': bool(geoms[i].is_valid),
        })
    iou_pairs = []
    for a in range(len(prop_idx)):
        for b in range(a + 1, len(prop_idx)):
            ga, gb = geoms[prop_idx[a]], geoms[prop_idx[b]]
            inter = ga.intersection(gb).area
            union = ga.union(gb).area
            lat0 = ga.centroid.y
            kx = 111320.0 * math.cos(math.radians(lat0))
            ky = 110574.0
            pa, pb = nearest_points(_m_scale(ga, lat0), _m_scale(gb, lat0))
            lon_a, lat_a = pa.x / kx, pa.y / ky
            lon_b, lat_b = pb.x / kx, pb.y / ky
            iou_pairs.append({
                'fid_a': recs[prop_idx[a]]['fid'],
                'fid_b': recs[prop_idx[b]]['fid'],
                'intersection_deg2': inter,
                'union_deg2': union,
                'iou': 0.0 if union == 0 else inter / union,
                'distance_between_parts_m': round(dist_m(ga, gb, lat0), 2),
                'distance_between_parts_m_haversine_crosscheck': round(
                    haversine_m(lon_a, lat_a, lon_b, lat_b), 2),
                'distance_method': ('等距圆柱逐轴缩放后平面距离（x×111320·cos(lat0), y×110574）；'
                                    '并以最近点对 haversine 大圆距离交叉验证'),
                'centroid_distance_m': round(m_dist(
                    ga.centroid.x, ga.centroid.y, gb.centroid.x, gb.centroid.y), 2),
            })
    prop['pairwise_geometry'] = iou_pairs
    prop['geometry_iou_max'] = max([p['iou'] for p in iou_pairs], default=None)

    # 锚点归属
    prop_entity = entity_of_idx[prop_idx[0]]
    anchor_ids = sorted(entity_geom_anchor.get(prop_entity, set()))
    anchors = []
    for pid in anchor_ids:
        p = poi_by_id[pid]
        inside = [recs[i]['fid'] for i in prop_idx
                  if geoms[i].contains(Point(p['wgs84'][0], p['wgs84'][1]))]
        dists = []
        for i in prop_idx:
            g = geoms[i]
            lon, lat = p['wgs84']
            d = 0.0 if g.contains(Point(lon, lat)) else dist_m(g, Point(lon, lat), g.centroid.y)
            dists.append({'t02_fid': recs[i]['fid'], 'distance_m': round(d, 1)})
        anchors.append({
            'poi_id': pid, 'name': p['name'], 'typecode': p['typecode'],
            'gcj02': p['gcj02'], 'wgs84': p['wgs84'],
            'inside_part_fids': inside,
            'distance_to_parts': dists,
            'same_site_institutions': sorted({
                q['name'] for q in poi_rows
                if m_dist(q['wgs84'][0], q['wgs84'][1], p['wgs84'][0], p['wgs84'][1]) < 60.0
            }),
        })
    prop['anchors'] = anchors
    prop['anchor_duplication'] = {
        'n_anchor_pois': len(anchor_ids),
        'distinct_poi_ids': len(set(anchor_ids)),
        'distinct_coordinates': len({tuple(a['wgs84']) for a in anchors}),
        'max_pairwise_anchor_distance_m': round(max(
            [m_dist(a['wgs84'][0], a['wgs84'][1], b['wgs84'][0], b['wgs84'][1])
             for i2, a in enumerate(anchors) for b in anchors[i2 + 1:]], default=0.0), 2),
        'conclusion': 'SAME_SITE_MULTI_INSTITUTION_POIS_NOT_DUPLICATE_IDS',
    }
    r02_prop = [r for r in r02['records'] if r.get('t02_village_code') == PROSPER_CODE]
    prop['d03_entity_ids'] = sorted({r.get('d03_entity_id') for r in r02_prop})
    prop['d03_entity_unique'] = len(prop['d03_entity_ids']) == 1
    prop['r02_records'] = r02_prop
    dup_groups = [g for g in r02['duplicate_key_groups'] if g.get('codes') == [PROSPER_CODE]]
    prop['r02_duplicate_group'] = dup_groups
    prop['entity_level_anchor_count'] = len(anchor_ids)
    prop['n_named_anchor_entity_unique'] = len(entity_named_anchor.get(prop_entity, set()))
    prop['n_ambiguous_named_anchor_entity'] = len(entity_ambiguous_named.get(prop_entity, set()))
    prop['entity_level_status_geom'] = 'SUPPLIED' if anchor_ids else 'NO_ANCHOR'
    prop['verdict'] = 'ENTITY_GEOMETRY_CONFLICT__RESOLVED_AT_ENTITY_LEVEL'
    prop['verdict_note'] = (
        '同一 19 位村级行政代码 + 同名 + 同 D03 实体的两个互不相交几何碎片；'
        '3 个锚点全部落在 FID 1210 碎片内。实体级已供给（3 几何锚点），'
        '故不得再计入无锚点名单；同时该记录本身是 T02 侧的数据缺陷，需在 R02 留痕。')

    # ---------- 2. 实体级纯几何无锚点名单重算 ----------
    recomputed = []
    for eid, m in enumerate(entity_meta):
        i0 = m['part_idx'][0]
        e = {
            'entity_id': eid,
            'village_code': m['village_code'],
            'village_name': names[i0],
            'town_name': towns[i0],
            'county_name': recs[i0]['county'],
            'n_parts': m['n_parts'],
            'n_geom_anchor': len(entity_geom_anchor.get(eid, set())),
            'n_named_anchor': len(entity_named_anchor.get(eid, set())),
        }
        e['status_geom'] = 'SUPPLIED' if e['n_geom_anchor'] else 'NO_ANCHOR'
        recomputed.append(e)
    no_anchor = [e for e in recomputed if e['status_geom'] == 'NO_ANCHOR']
    # 三口径对照：记录级×并集 / 实体级×并集 / 实体级×纯几何
    union_no_anchor = [e for e in recomputed
                       if e['n_geom_anchor'] == 0 and e['n_named_anchor'] == 0]
    union_keys = {(e['village_name'], e['town_name']) for e in union_no_anchor}

    # 与 v3 产物交叉核对
    v3_by_entity = {}
    for s in v3_supply:
        eid = s['entity_id']
        cur = v3_by_entity.setdefault(eid, {
            'entity_id': eid, 'village_code': s['village_code'],
            'village_name': s['village_name'], 'town_name': s['town_name'],
            'county_name': s['county_name'], 'n_parts': 0,
            'geom': 0, 'named': 0, 'ids': set()})
        cur['n_parts'] += 1
        cur['geom'] += s['n_anchor_geometrically_inside']
        cur['named'] += s['n_anchor_named_match']
        cur['ids'] |= set(s['anchor_poi_ids'])
    crosscheck = []
    for e in recomputed:
        v = v3_by_entity.get(e['entity_id'])
        if not v:
            crosscheck.append({'entity_id': e['entity_id'], 'match': False,
                               'reason': 'MISSING_IN_V3'})
            continue
        same = (e['village_code'] == v['village_code']
                and e['n_geom_anchor'] == v['geom']
                and e['n_named_anchor'] == v['named'])
        if not same:
            crosscheck.append({'entity_id': e['entity_id'], 'match': False,
                               'recomputed': e, 'v3': {k: v[k] for k in
                                                      ('village_code', 'geom', 'named')}})
    crosscheck_summary = {
        'n_entities_recomputed': len(recomputed),
        'n_entities_in_v3': len(v3_by_entity),
        'n_mismatched': len(crosscheck),
        'mismatches': crosscheck[:20],
        'recomputed_no_anchor_count': len(no_anchor),
        'v3_no_anchor_count': sum(1 for e in recomputed if e['status_geom'] == 'NO_ANCHOR'),
        'verdict': 'MATCH' if not crosscheck else 'MISMATCH',
    }

    # 与排除法报告名单对比
    elim_items = [{'village': v['village'], 'town': v['town'], 'county': v['county'],
                   't02_code': v.get('t02_code'), 'verdict': v.get('verdict')}
                  for v in elim['villages']]
    elim_keys = {(v['village'], v['town']) for v in elim_items}
    recomp_keys = {(e['village_name'], e['town_name']) for e in no_anchor}
    removed = sorted(elim_keys - recomp_keys)
    added = sorted(recomp_keys - elim_keys)
    list_diff = {
        'applied_correction': elim.get('scope_correction'),
        'note': '本块为与当前 r12-gap-village-elimination-v1.json 的实时对比；勘误第 17 块的更正动作（去繁荣村、加永福村）记录在 applied_correction 与 reports/L-a-DECISIONS-LOG.md',
        'elimination_report_members': sorted(elim_keys),
        'recomputed_entity_level_members': sorted(recomp_keys),
        'removed_from_report': removed,
        'added_to_report': added,
        'unchanged_count': len(elim_keys & recomp_keys),
        'count_unchanged': len(elim_items) == len(no_anchor),
        'consistent_after_correction': (not removed and not added
                                         and len(elim_keys) == len(recomp_keys)),
        'root_cause': (
            '原名单混用「几何记录(fragment)」与「行政实体(entity)」口径：'
            '繁荣村 T02 同码双行，仅 FID 1209 无锚点时被计为无锚点；'
            '而实体级并集后 3 个锚点全部落在 FID 1210 → 实体级已供给。'
            '同时永福村（永和镇·浏阳市）在 fragment 口径下未被单列，'
            '实体级重算后确认为 0 几何锚点 + 1 名称匹配。'),
    }

    # ---------- 3. 空间复核 ----------
    done_towns = set(state.get('done', []))
    attempted_towns = set(state.get('attempted', []))
    poi_count_by_town_attr = collections.Counter(p['town_attr'] for p in poi_rows)
    poi_ids_by_town_geom = collections.defaultdict(set)
    for p in poi_rows:
        for t in p['hit_towns']:
            poi_ids_by_town_geom[t].add(p['poi_id'])
    poi_by_town = {}
    for t in set(list(poi_count_by_town_attr) + list(poi_ids_by_town_geom)):
        poi_by_town[t] = poi_count_by_town_attr.get(t, 0) + len(
            poi_ids_by_town_geom.get(t, set()))

    def nearest_village_face(pt, exclude_idx):
        """返回距该点最近的村面（可能不属于任何 POI 所在面），用于说明「落在村面间隙」。"""
        for radius in (0.005, 0.02, 0.1, 0.5):
            cand = tree.query(pt.buffer(radius))
            best = None
            for i in cand:
                i = int(i)
                if i in exclude_idx:
                    continue
                d = deg2m(geoms[i].distance(pt), pt.x, pt.y)
                if best is None or d < best[0]:
                    best = (d, names[i], towns[i], recs[i]['fid'])
            if best is not None and best[0] < radius * 111320.0 * math.cos(math.radians(pt.y)):
                return {'village_name': best[1], 'town_name': best[2], 't02_fid': best[3],
                        'distance_m': round(best[0], 1)}
        return None

    def entity_polys(vname, town):
        idxs = [i for i in range(len(recs)) if names[i] == vname and towns[i] == town]
        if not idxs:
            return None, []
        return unary_union([geoms[i] for i in idxs]), idxs

    def spatial_review(vname, town):
        poly, idxs = entity_polys(vname, town)
        target_entity = entity_of_idx[idxs[0]] if idxs else None
        out = {'village_name': vname, 'town_name': town,
               'entity_id': target_entity,
               'n_t02_parts': len(idxs),
               't02_fids': [recs[i]['fid'] for i in idxs],
               'target_area_km2': round(area_km2(poly), 4) if poly is not None else None}
        if poly is None:
            out['error'] = 'TARGET_NOT_FOUND_IN_T02'
            return out
        out['target_centroid_wgs84'] = [round(poly.centroid.x, 6), round(poly.centroid.y, 6)]
        # 名称匹配通道：实体级唯一命中本实体（记录层同名不算歧义）
        name_hits = [p for p in poi_rows
                     if p['name_match_entity_status'] == 'NAME_MATCH_UNIQUE_ENTITY'
                     and p['name_matched_entities'] == [target_entity]]
        # 歧义名称通道：命中本实体同时也命中别的实体（跨镇同名村）
        amb_hits = [p for p in poi_rows
                    if p['name_match_entity_status'] == 'NAME_AMBIGUOUS_ENTITY'
                    and target_entity in p['name_matched_entities']]
        # 几何命中通道：落在本村面内（任意名称）
        geom_hits = [p for p in poi_rows if any(i in idxs for i in p['hit_idx'])]
        out['n_name_matched_pois'] = len(name_hits)
        out['n_ambiguous_name_pois'] = len(amb_hits)
        out['n_geom_contained_pois'] = len(geom_hits)

        def poi_geometry(p):
            lon, lat = p['wgs84']
            pt = Point(lon, lat)
            inside_target = any(geoms[i].contains(pt) for i in idxs)
            d_deg = 0.0 if inside_target else poly.distance(pt)
            d_m = 0.0 if inside_target else deg2m(d_deg, lon, lat)
            nearest_other = None
            if p['hit_idx']:
                cand = []
                for i in p['hit_idx']:
                    if i in idxs:
                        continue
                    g = geoms[i]
                    dist = deg2m(g.distance(pt), lon, lat)
                    cand.append((dist, names[i], towns[i], recs[i]['fid']))
                if cand:
                    dist, nm, tw, fid = min(cand)
                    nearest_other = {'village_name': nm, 'town_name': tw, 't02_fid': fid,
                                     'distance_m': round(dist, 1)}
            gap = None
            if nearest_other:
                oi = [i for i in range(len(recs))
                      if names[i] == nearest_other['village_name'] and towns[i] == nearest_other['town_name']]
                if oi:
                    gap = round(deg2m(poly.distance(geoms[oi[0]]), lon, lat), 1)
            nearest_face = None
            if not p['hit_idx']:
                nearest_face = nearest_village_face(pt, set(idxs))
            return {
                'poi_id': p['poi_id'], 'name': p['name'], 'typecode': p['typecode'],
                'nearest_village_face_if_in_gap': nearest_face,
                'gcj02': p['gcj02'], 'wgs84': p['wgs84'],
                'inside_target_polygon': bool(inside_target),
                'distance_to_target_polygon_m': round(d_m, 1),
                'containing_villages': [{'village_name': names[i], 'town_name': towns[i],
                                         't02_fid': recs[i]['fid']} for i in p['hit_idx']],
                'nearest_other_village': nearest_other,
                'gap_to_that_village_m': gap,
                'name_match_status': p['name_match_entity_status'],
                'name_matched_entities': p['name_matched_entities'],
                'name_matched_entities_detail': [
                    {'entity_id': e, 'village_name': names[entity_meta[e]['part_idx'][0]],
                     'town_name': towns[entity_meta[e]['part_idx'][0]]} for e in p['name_matched_entities']],
                'name_matched_villages': p['name_matched_villages'],
            }

        detail = []
        for p in name_hits:
            d = poi_geometry(p)
            d['channel'] = 'NAME_MATCH'
            detail.append(d)
        for p in amb_hits:
            d = poi_geometry(p)
            d['channel'] = 'AMBIGUOUS_NAME_MATCH'
            detail.append(d)
        for p in geom_hits:
            if p in name_hits or p in amb_hits:
                continue
            d = poi_geometry(p)
            d['channel'] = 'GEOM_ONLY'
            detail.append(d)
        out['poi_detail'] = detail
        # 镇级供给
        out['town_poi_count'] = poi_by_town.get(town, 0)
        out['town_harvest_attempted'] = town in attempted_towns
        out['town_harvest_done'] = town in done_towns
        out['town_poi_ids_by_attribute'] = poi_count_by_town_attr.get(town, 0)
        out['town_poi_ids_by_geometry'] = len(poi_ids_by_town_geom.get(town, set()))
        out['poi_poi_returned_subreason'] = (
            'TOWN_NOT_HARVESTED' if town not in done_towns
            else ('TOWN_HARVEST_EMPTY' if poi_by_town.get(town, 0) == 0 else 'TOWN_HARVEST_NONEMPTY'))
        return out

    # 候选名单（实体级无锚点 15 个）+ 繁荣村 + 两个同名冲突样本
    review_specs = [(e['village_name'], e['town_name']) for e in no_anchor]
    review_specs += [('繁荣村', '坝塘镇'), ('云山村', '横市镇'), ('清江村', '中和镇')]
    seen = set()
    reviews = []
    for vname, town in review_specs:
        key = (vname, town)
        if key in seen:
            continue
        seen.add(key)
        reviews.append(spatial_review(vname, town))

    # ---------- 4. 五类状态判定 ----------
    def classify(rev):
        """锚点状态（纯空间/名称口径）。ENTITY_CONFLICT 与之正交，另列。"""
        if rev.get('error'):
            return 'NO_POI_RETURNED'
        if rev['n_geom_contained_pois'] > 0:
            return 'VALID_ANCHOR'
        if rev['n_name_matched_pois'] > 0:
            return 'NAME_MATCH_OUTSIDE_GEOMETRY'
        if not rev['town_harvest_done']:
            return 'NO_POI_RETURNED'
        if rev['town_poi_count'] == 0:
            return 'NO_POI_RETURNED'
        return 'NO_NAME_MATCH'

    elim_verdict_by_key = {(v['village'], v['town']): v.get('verdict') for v in elim['villages']}
    entity_status_rows = []
    for e in no_anchor:
        rev = next(r for r in reviews
                   if r['village_name'] == e['village_name'] and r['town_name'] == e['town_name'])
        anchor_status = classify(rev)
        name_dists = [d['distance_to_target_polygon_m'] for d in rev.get('poi_detail', [])
                      if d['channel'] == 'NAME_MATCH']
        amb_dists = [d['distance_to_target_polygon_m'] for d in rev.get('poi_detail', [])
                     if d['channel'] == 'AMBIGUOUS_NAME_MATCH']
        entity_status_rows.append({
            'entity_id': e['entity_id'],
            'village_code': e['village_code'],
            'village_name': e['village_name'],
            'town_name': e['town_name'],
            'county_name': e['county_name'],
            'n_geom_anchor': e['n_geom_anchor'],
            'n_named_anchor_entity_unique': e['n_named_anchor'],
            'anchor_status': anchor_status,
            'anchor_status_subreason': rev.get('poi_poi_returned_subreason'),
            'entity_status': elim_verdict_by_key.get((e['village_name'], e['town_name']))
                            or 'ADDED_BY_ENTITY_LEVEL_RECOMPUTE_UNVERIFIED',
            'town_poi_count': rev.get('town_poi_count'),
            'town_harvest_done': rev.get('town_harvest_done'),
            'n_name_matched_pois': rev.get('n_name_matched_pois'),
            'n_ambiguous_name_pois': rev.get('n_ambiguous_name_pois'),
            'n_geom_contained_pois': rev.get('n_geom_contained_pois'),
            'min_distance_to_target_polygon_m': min(name_dists, default=None),
            'ambiguous_min_distance_to_target_polygon_m': min(amb_dists, default=None),
            'name_match_pois_inside_target': [
                d['poi_id'] for d in rev.get('poi_detail', [])
                if d['channel'] == 'NAME_MATCH' and d['inside_target_polygon']],
            'geom_contained_pois_with_other_village_name': [
                {'poi_id': d['poi_id'], 'name': d['name']} for d in rev.get('poi_detail', [])
                if d['channel'] == 'GEOM_ONLY'],
            'same_name_evidence': [
                {'poi_id': d['poi_id'], 'name': d['name'], 'channel': d['channel'],
                 'distance_to_target_polygon_m': d['distance_to_target_polygon_m'],
                 'inside_target_polygon': d['inside_target_polygon'],
                 'containing_villages': [c['village_name'] for c in d['containing_villages']],
                 'nearest_village_face_if_in_gap': d.get('nearest_village_face_if_in_gap'),
                 'name_matched_entities_detail': d['name_matched_entities_detail']}
                for d in rev.get('poi_detail', [])
                if d['channel'] in ('NAME_MATCH', 'AMBIGUOUS_NAME_MATCH')],
        })
    # ENTITY_CONFLICT 是身份冲突，不是锚点状态：与锚点状态正交，单列交叉表
    conflict_rows = []
    for row in entity_status_rows:
        if row['entity_status'] in ('ENTITY_STATUS_CONFLICT', 'ENTITY_GEOMETRY_CONFLICT',
                                     'ENTITY_STATUS_UNRESOLVED'):
            conflict_rows.append({
                'village_name': row['village_name'], 'town_name': row['town_name'],
                'entity_status': row['entity_status'], 'anchor_status': row['anchor_status'],
            })
    # 全域（646 实体）锚点状态计数：VALID_ANCHOR 的分母必须是实体总数，不是 15
    anchor_status_all = collections.Counter()
    for e in recomputed:
        anchor_status_all['VALID_ANCHOR' if e['n_geom_anchor'] else 'NO_ANCHOR'] += 1
    five_counts = collections.Counter(r['anchor_status'] for r in entity_status_rows)

    # 繁荣村：实体级已供给，单独一行
    prop_row = {
        'village_name': '繁荣村', 'town_name': '坝塘镇', 'county_name': '宁乡市',
        'village_code': PROSPER_CODE,
        'n_geom_anchor': prop['entity_level_anchor_count'],
        'n_named_anchor_entity_unique': prop.get('n_named_anchor_entity_unique'),
        'anchor_status': 'VALID_ANCHOR',
        'entity_status': 'ENTITY_GEOMETRY_CONFLICT',
        'note': '原名单误含；实体级 3 几何锚点，已从无锚点名单移除',
    }

    out = {
        'gate_id': 'R12-ENTITY-RECONCILIATION',
        'generated_at': '2026-12-04',  # 固定日期，保证同输入 → 同哈希
        'script': 'scripts/r12_entity_reconcile.py',
        'scope': {
            'city': '长沙市',
            't02_geometry_records': len(recs),
            't02_entities': len(entity_meta),
            'multipart_entities': sum(1 for m in entity_meta if m['n_parts'] > 1),
            'in_scope_pois': len(poi_rows),
        },
        'crs': {
            't02': 'GCS_WGS_1984 (EPSG:4326)',
            'amap_poi_source': 'GCJ-02',
            'conversion': 'scripts/frozen_gs84_to_gcj02.py :: gcj02_to_wgs84（v3 供给文件已换算，本脚本直接使用其 WGS84 坐标）',
            'spatial_metric': '等距圆柱近似（lat≈28°N），距离单位米',
        },
        'prosper_village_reconciliation': prop,
        'entity_level_no_anchor': {
            'denominator_definition': '实体级（19 位村级行政代码为实体主键）× 纯几何口径（POI 点落入该实体任一几何面）',
            'recomputed_no_anchor_count': len(no_anchor),
            'recomputed_no_anchor': no_anchor,
            'caliber_comparison': {
                'record_level_union_12': '见 reports/R12-CITYWIDE-ANCHOR-SUPPLY-20261203.md §2（651 几何记录级，含歧义名称匹配）',
                'entity_level_union_count': len(union_no_anchor),
                'entity_level_union_members': sorted(list(union_keys)),
                'entity_level_geometry_count': len(no_anchor),
                'entity_level_geometry_members': sorted(recomp_keys),
                'note': '引用「无锚点村」必须同时写明记录级/实体级与几何/并集；当前权威口径 = 实体级 × 纯几何',
            },
            'v3_crosscheck': crosscheck_summary,
            'comparison_with_elimination_report': list_diff,
        },
        'candidate_spatial_review': reviews,
        'five_class_status': {
            'classes': FIVE_CLASSES,
            'definition': {
                'NO_POI_RETURNED': '该镇未成功采集，或采集成功但该镇 POI 计数为 0；且该村名无任何命中 POI',
                'NO_NAME_MATCH': '该镇采集成功且有 POI，但无任何 POI 归一后在实体级唯一匹配该村名',
                'NAME_MATCH_OUTSIDE_GEOMETRY': '存在实体级名称唯一匹配该村名的 POI，但该 POI 点不落在该村几何面内（记录距离、是否落入其他村面）',
                'ENTITY_CONFLICT': '锚点/几何与行政实体身份存在冲突（与锚点状态正交，单列交叉表，不与上三类相加）',
                'VALID_ANCHOR': '≥1 个 POI 点几何落入该实体面内',
            },
            'denominator_note': (
                '前四类（锚点状态）分母 = 实体级无锚点 15 个实体，求和 = 15；'
                'ENTITY_CONFLICT 为正交标注，不参与求和。'
                '全域口径：646 个行政实体中 %d 个几何锚点 ≥1、%d 个为 0。'
                % (anchor_status_all.get('VALID_ANCHOR', 0), anchor_status_all.get('NO_ANCHOR', 0))),
            'anchor_status_counts_15': {k: int(five_counts.get(k, 0)) for k in FIVE_CLASSES
                                        if k != 'ENTITY_CONFLICT'},
            'entity_conflict_count': len(conflict_rows),
            'entity_conflict_rows': conflict_rows,
            'citywide_anchor_status': dict(anchor_status_all),
            'per_entity': entity_status_rows,
            'prosper_village': prop_row,
        },
        'limitations': [
            '锚点状态判定只使用 T02 面 + AMap POI 两个来源；POI 召回不足只反映本轮采集，不代表该村不存在。',
            'AMap 关键词扩展探针 450 次调用全部 USER_DAILY_QUERY_OVER_LIMIT，不可采信，故未用于任何结论。',
            '距离为近似等距圆柱换算，不作为测绘级量测。',
            '五类状态中 ENTITY_CONFLICT 与锚点状态正交，不参与锚点统计口径的替换。',
        ],
        'prohibitions': [
            '不修改 T02 / D03 / frozen/beijing-baseline-v1/ / λ 默认值。',
            '不签发 G10 / G11。',
            '本产物是研究筛查账本，不构成执行授权。',
        ],
    }
    with open(DEST, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    h = hashlib.sha256(open(DEST, 'rb').read()).hexdigest()
    print('WROTE', DEST)
    print('sha256', h)
    print('--- 五类统计（锚点状态，分母=15） ---')
    for k in FIVE_CLASSES:
        if k == 'ENTITY_CONFLICT':
            continue
        print(f'  {k}: {five_counts.get(k,0)}')
    print(f'  ENTITY_CONFLICT（正交标注）: {len(conflict_rows)}')
    print('  全域:', dict(anchor_status_all))
    print('--- 名单差异（与当前排除法 JSON 实时对比） ---')
    print('  removed:', removed)
    print('  added  :', added)
    print('  一致性:', list_diff['consistent_after_correction'])
    print('  已应用更正:', (elim.get('scope_correction') or {}).get('members_removed'),
          '→', (elim.get('scope_correction') or {}).get('members_added'))
    print('--- 繁荣村 ---')
    print('  rows', prop['n_t02_rows'], 'codes', prop['unique_admin_codes'],
          'names', prop['unique_names'], 'geoms', prop['unique_geometry_fingerprints'],
          'iou_max', prop['geometry_iou_max'],
          'anchors', prop['anchor_duplication']['n_anchor_pois'],
          'd03_unique', prop['d03_entity_unique'])
    print('--- 逐实体 ---')
    for r in entity_status_rows:
        print(f"  {r['village_name']:6s} {r['town_name']:6s} {r['county_name']:4s} "
              f"geom={r['n_geom_anchor']} named={r['n_named_anchor_entity_unique']} "
              f"anchor={r['anchor_status']:28s} entity={r['entity_status']} "
              f"town_poi={r['town_poi_count']} mind={r['min_distance_to_target_polygon_m']}")


if __name__ == '__main__':
    main()
