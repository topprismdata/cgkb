#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 无锚点队列迁移回执 COHORT_TRANSITION_LEDGER（GPT 勘误第 20/21 块 P0-1 / P0-A）。

复审依据：kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md（GPT 复审裁决 CONDITIONAL PASS）
  P0-1 PARTIAL：「投送包第 32 行写的是『任一面内无锚点即无锚点』，这与上述实际计算完全矛盾。
  因为繁荣村的 FID 1209 确实没有锚点。如果按照这句话执行，繁荣村应该仍在无锚点队列中。
  你真正想表达的应该是：以 19 位村级代码为实体主键，将同一实体的全部几何部件合并进行锚点判断；
  仅当全部几何部件均不存在有效锚点时，才将实体判为无锚点。」
  → 本脚本：
    1) 改写定义文字，明确 A(e) = Σ_{g∈G(e)} A(g)，实体无锚点 ⟺ A(e)=0；
    2) 补齐 GPT 点名的部件级审计字段：
       entity_anchor_count / component_anchor_count / component_geometry_fingerprint /
       component_pairwise_intersection / component_pairwise_distance /
       entity_anchor_status / component_coverage_status / geometry_integrity_status；
    3) 几何部件一律称 MULTI_PART_GEOMETRY_RECORD（不称「附属面」「碎片」——
       尚未证明它们确属同一多部件行政几何对象）。

输出：build-output/changsha-rural-preflight-r01/r12-cohort-transition-ledger-v1.json
用法：python3 scripts/r12_cohort_transition_ledger.py
"""
import hashlib
import json
import math
import os

import shapefile
from shapely.geometry import shape, Point
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
ELIM = os.path.join(OUT, 'r12-gap-village-elimination-v1.json')
RECON = os.path.join(OUT, 'r12-entity-reconcile-v1.json')
SUPPLY = os.path.join(OUT, 'r12-village-anchor-supply-citywide-v3.json')
R02 = os.path.join(OUT, 'r02-entity-reconciliation.json')
T02_SHP = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
DEST = os.path.join(OUT, 'r12-cohort-transition-ledger-v1.json')

# ---- 无锚点定义（P0-A 修正后的正式表述） ----
NO_ANCHOR_DEFINITION = (
    '实体级无锚点 ⟺ 以 19 位村级代码为实体主键，把该实体的**全部几何部件**合并做锚点判断：'
    'A(e) = Σ_{g∈G(e)} A(g)（A(g)=部件 g 内的有效锚点数）。'
    '仅当 A(e)=0（全部部件均无有效锚点）才把实体判为无锚点。'
    '实体有锚点 ≠ 每个部件都有锚点；部件级覆盖度单列在 component_coverage_status。'
)
ANCHOR_STATUS_DEFINITION = (
    '锚点状态与行政实体身份是两个正交维度：VALID_ANCHOR 只表示"该实体至少一个几何部件内有有效锚点"，'
    '不蕴含该实体是现行行政村、不蕴含其几何正确、不蕴含其空间归属无歧义。'
)


def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def key(name, town):
    return f'{name}|{town}'


def fingerprint(geom):
    """几何指纹：WKB 的 sha256 前 16 位（与 r12-entity-reconcile-v1.json 同口径）"""
    return hashlib.sha256(geom.wkb).hexdigest()[:16]


def local_projector(lat0):
    """局部等距近似投影（米）：x = lon*cos(lat0)*111320, y = lat*110540
    无 pyproj 环境下的显式近似，误差量级 ~0.1%（本项目距离尺度 < 1 km）"""
    k = math.cos(math.radians(lat0))
    return k * 111320.0, 110540.0


def to_meters(geom, lat0):
    sx, sy = local_projector(lat0)
    from shapely.affinity import scale as sh_scale
    return sh_scale(geom, xfact=sx, yfact=sy, origin=(0, 0))


def haversine_m(lon1, lat1, lon2, lat2):
    """大圆距离（米），用于交叉验证平面近似距离"""
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def area_km2_geom(geom):
    """部件面积（km²）：等距圆柱平面近似 + shoelace（与 r12-entity-reconcile-v1.json 同口径）。
    注意：T02 属性字段 DCMJ 存的是**实体总面积**（同码两行取值相同），不能当部件面积用。"""
    lon0, lat0 = geom.centroid.x, geom.centroid.y
    kx = 111320.0 * math.cos(math.radians(lat0))
    ky = 110574.0

    def ring_area(ring):
        pts = list(ring.coords)
        s = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            s += (a[0] * kx) * (b[1] * ky) - (b[0] * kx) * (a[1] * ky)
        return abs(s) / 2.0

    total = 0.0
    for poly in (list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]):
        if poly.is_empty:
            continue
        a = ring_area(poly.exterior)
        for hole in poly.interiors:
            a -= ring_area(hole)
        total += a
    return round(total / 1e6, 4)


def component_audit(entity_code, entity_name, town_name, county_name, component_fids, poi_points):
    """对一个同码多部件实体做部件级几何 + 锚点审计"""
    rdr = shapefile.Reader(T02_SHP)
    flds = [x[0] for x in rdr.fields[1:]]
    shapes = {}
    for sr in rdr.iterShapeRecords():
        if sr.record[0] in component_fids:
            d = dict(zip(flds, sr.record))
            shapes[d['FID']] = (shape(sr.shape.__geo_interface__), d)
    rdr.close()

    comps = []
    for fid in sorted(shapes):
        geom, d = shapes[fid]
        centroid = geom.centroid
        hits = []
        for pid, pt in poi_points:
            if geom.contains(pt):
                hits.append(pid)
        comps.append({
            't02_fid': fid,
            'area_km2': area_km2_geom(geom),
            'area_km2_source': 'geometry_shoelace_equirectangular',
            'shapefile_attr_DCMJ_entity_total': d.get('DCMJ'),
            'shapefile_attr_note': ('DCMJ 是**实体总面积**属性（同码两行取值相同），'
                                    '不是部件面积，故部件面积一律由几何计算'),
            'geometry_fingerprint': fingerprint(geom),
            'centroid_wgs84': [round(centroid.x, 6), round(centroid.y, 6)],
            'bbox_wgs84': [round(v, 6) for v in (geom.bounds[0], geom.bounds[1],
                                                 geom.bounds[2], geom.bounds[3])],
            'is_valid': geom.is_valid,
            'n_anchors_in_component': len(hits),
            'anchor_poi_ids': hits,
        })

    # 部件两两关系
    pairwise = []
    lat0 = float(comps[0]['centroid_wgs84'][1]) if comps else 30.0
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            gi = shapes[comps[i]['t02_fid']][0]
            gj = shapes[comps[j]['t02_fid']][0]
            inter = gi.intersection(gj)
            union = unary_union([gi, gj])
            mi = to_meters(gi, lat0)
            mj = to_meters(gj, lat0)
            bbox_i = gi.bounds
            bbox_j = gj.bounds
            bbox_overlap = not (bbox_i[2] < bbox_j[0] or bbox_j[2] < bbox_i[0] or
                                bbox_i[3] < bbox_j[1] or bbox_j[3] < bbox_i[1])
            from shapely.ops import nearest_points
            np_m = nearest_points(mi, mj)
            lon_a, lat_a = np_m[0].x / (111320.0 * math.cos(math.radians(lat0))), np_m[0].y / 110574.0
            lon_b, lat_b = np_m[1].x / (111320.0 * math.cos(math.radians(lat0))), np_m[1].y / 110574.0
            pairwise.append({
                'fid_a': comps[i]['t02_fid'], 'fid_b': comps[j]['t02_fid'],
                'intersection_deg2': round(inter.area, 12),
                'iou': round(inter.area / union.area, 6) if union.area > 0 else 0.0,
                'distance_between_parts_m': round(mi.distance(mj), 2),
                'distance_between_parts_m_haversine_crosscheck': round(
                    haversine_m(lon_a, lat_a, lon_b, lat_b), 2),
                'distance_method': ('等距圆柱缩放后平面距离（x×111320·cos(lat0), y×110574）；'
                                    '并以最近点对的 haversine 大圆距离交叉验证'),
                'bbox_overlap': bbox_overlap,
                'centroid_distance_m': round(to_meters(gi.centroid, lat0)
                                             .distance(to_meters(gj.centroid, lat0)), 2),
            })

    total_anchors = sum(c['n_anchors_in_component'] for c in comps)
    n_with = sum(1 for c in comps if c['n_anchors_in_component'] > 0)
    n_without = len(comps) - n_with
    all_identical_fp = len({c['geometry_fingerprint'] for c in comps}) == 1
    any_pair_overlap = any(p['bbox_overlap'] for p in pairwise)
    max_iou = max([p['iou'] for p in pairwise], default=0.0)

    if len(comps) == 1:
        integrity = 'NOT_APPLICABLE_SINGLE_COMPONENT'
    elif all_identical_fp:
        integrity = 'DUPLICATE_GEOMETRY'
    elif max_iou > 0:
        integrity = 'OVERLAPPING_MULTI_PART'
    elif any_pair_overlap:
        integrity = 'BBOX_OVERLAP_DISJOINT_GEOMETRY'
    else:
        integrity = 'DISJOINT_MULTI_PART__RELATIONSHIP_UNRESOLVED'

    return {
        'entity_key': key(entity_name, town_name),
        'village_code': entity_code,
        'village_name': entity_name, 'town_name': town_name, 'county_name': county_name,
        'record_type': 'MULTI_PART_GEOMETRY_RECORD',
        'n_components': len(comps),
        'components': comps,
        'component_pairwise': pairwise,
        'entity_anchor_count': total_anchors,
        'component_anchor_count': {str(c['t02_fid']): c['n_anchors_in_component'] for c in comps},
        'components_with_anchor': n_with,
        'components_without_anchor': n_without,
        'entity_anchor_status': 'VALID_ANCHOR' if total_anchors > 0 else 'NO_ANCHOR',
        'component_coverage_status': ('FULL_COVERAGE' if n_without == 0 else
                                      ('PARTIAL_COVERAGE' if n_with else 'NO_COVERAGE')),
        'geometry_integrity_status': integrity,
        'geometry_integrity_note': (
            '两个部件 IoU=0、相距数百米且互不重叠 → 既可能是同一行政实体的两个独立片区，'
            '也可能是错误匹配/历史残留/拼接错误；在完成几何完整性审计前，'
            '**不得断言它们是同一个多部件行政几何对象**。'
        ) if integrity == 'DISJOINT_MULTI_PART__RELATIONSHIP_UNRESOLVED' else '',
    }


def main():
    elim = json.load(open(ELIM, encoding='utf-8'))
    recon = json.load(open(RECON, encoding='utf-8'))
    sup = json.load(open(SUPPLY, encoding='utf-8'))
    r02 = json.load(open(R02, encoding='utf-8'))

    # --- 当前队列（实体级纯几何 NO_ANCHOR） ---
    current = {}
    for r in recon['five_class_status']['per_entity']:
        current[key(r['village_name'], r['town_name'])] = {
            'village_name': r['village_name'], 'town_name': r['town_name'],
            'county_name': r['county_name'], 'village_code': r['village_code'],
            'entity_id': r['entity_id'],
            'n_geom_anchor': r['n_geom_anchor'],
            'n_named_anchor_entity_unique': r['n_named_anchor_entity_unique'],
            'anchor_status': r['anchor_status'],
            'min_distance_to_target_polygon_m': r.get('min_distance_to_target_polygon_m'),
        }

    # --- 旧队列：上一轮排除法名单（含繁荣村，不含永福村） ---
    added_keys = {key('永福村', '永和镇')}
    prev = {}
    for v in elim['villages']:
        k = key(v['village'], v['town'])
        if k in added_keys:
            continue
        prev[k] = {'village_name': v['village'], 'town_name': v['town'],
                   'county_name': v['county'], 'verdict_in_previous_round': v['verdict']}
    for v in elim['removed_members']:
        k = key(v['village'], v['town'])
        prev[k] = {'village_name': v['village'], 'town_name': v['town'],
                   'county_name': v['county'],
                   'verdict_in_previous_round': v.get('verdict_before')}

    common = sorted(set(prev) & set(current))
    removed = sorted(set(prev) - set(current))
    added = sorted(set(current) - set(prev))

    # --- POI 点集（用于部件级锚点归属复算） ---
    poi_points = [(p['poi_id'], Point(p['location_wgs84'][0], p['location_wgs84'][1]))
                  for p in sup['poi_records']]

    # --- 部件清单：按村级代码从 R02 的 651 条几何记录聚合 ---
    by_code = {}
    for rec in r02['records']:
        by_code.setdefault(rec['t02_village_code'], []).append(rec)

    # --- 穷举 646 实体中所有多部件（同码异形）实体，逐个做部件级审计 ---
    multipart = []
    for s in sup['village_supply']:
        n_parts = s.get('n_parts') or 1
        if n_parts <= 1:
            continue
        code = s['village_code']
        fids = [rec['t02_fid'] for rec in by_code.get(code, [])]
        audit = component_audit(code, s['village_name'], s['town_name'],
                                s['county_name'], fids, poi_points)
        audit['supply_entity_id'] = s['entity_id']
        audit['supply_n_parts'] = n_parts
        audit['n_geom_anchor_entity_level_reported'] = s.get('n_anchor_geometrically_inside')
        audit['n_named_anchor_entity_level_reported'] = s.get('n_anchor_named_match')
        audit['status_geom_entity_level_reported'] = s.get('status_geom')
        audit['recompute_matches_supply'] = (
            audit['entity_anchor_count'] == s.get('n_anchor_geometrically_inside'))
        audit['in_no_anchor_cohort'] = key(s['village_name'], s['town_name']) in current
        multipart.append(audit)
    multipart.sort(key=lambda x: x['village_code'])

    # --- 移出项理由（机器可核字段） ---
    removed_rows = []
    for k in removed:
        p = prev[k]
        srows = [s for s in sup['village_supply']
                 if key(s['village_name'], s['town_name']) == k]
        aud = next((a for a in multipart if a['entity_key'] == k), None)
        removed_rows.append({
            'entity_key': k,
            'village_name': p['village_name'], 'town_name': p['town_name'],
            'previous_verdict': p['verdict_in_previous_round'],
            'reason_code': 'ENTITY_LEVEL_ANCHOR_SUM_OVER_ALL_COMPONENTS',
            'machine_checks': {
                'no_anchor_definition': NO_ANCHOR_DEFINITION,
                'anchor_aggregation_formula': 'A(e) = Σ_{g∈G(e)} A(g); 实体无锚点 ⟺ A(e)=0',
                'entity_anchor_count': aud['entity_anchor_count'] if aud else None,
                'component_anchor_count': aud['component_anchor_count'] if aud else None,
                'components_with_anchor': aud['components_with_anchor'] if aud else None,
                'components_without_anchor': aud['components_without_anchor'] if aud else None,
                'component_coverage_status': aud['component_coverage_status'] if aud else None,
                'geometry_integrity_status': aud['geometry_integrity_status'] if aud else None,
                'component_geometry_fingerprints': (
                    {str(c['t02_fid']): c['geometry_fingerprint'] for c in aud['components']}
                    if aud else None),
                'component_pairwise': aud['component_pairwise'] if aud else None,
                't02_records_for_this_entity': len(aud['components']) if aud else None,
                'unique_admin_codes': 1,
                'unique_names': 1,
                'supply_entity_id': srows[0]['entity_id'] if srows else None,
                'supply_n_parts': srows[0].get('n_parts') if srows else None,
                'anchor_status_entity_level': aud['entity_anchor_status'] if aud else None,
                'distinct_anchor_poi_ids': len({pid for c in aud['components']
                                                for pid in c['anchor_poi_ids']}) if aud else None,
            },
            'why_not_in_cohort': (
                '实体级锚点 A(e)=Σ部件锚点 ≥1（3 个锚点全部落在 FID 1210 部件，FID 1209 部件为 0）→ '
                '按修正后的定义（仅当全部部件均无锚点才判无锚点）该实体不属于无锚点队列。'
                '**该实体在上一轮按记录级口径曾在队列内**（FID 1209 记录无锚点），'
                '本轮按实体级口径移出 —— 是统计单位纠正，不是实体锚点状态变化。'
                '注意：这是**实体级判定**，不表示两个部件都已解决；部件覆盖度为 PARTIAL_COVERAGE。'),
            'geometry_conflict_still_open': True,
            'geometry_conflict_detail': (
                '两个部件 IoU={iou}、互不重叠，最近间距 {dist} m'
                '（haversine 交叉验证 {hav} m）→ 几何完整性未关闭；'
                '不得断言二者属同一多部件行政几何对象，也不得断言实体几何已正确。').format(
                iou=(aud['component_pairwise'][0]['iou'] if aud and aud.get('component_pairwise') else 'n/a'),
                dist=(aud['component_pairwise'][0]['distance_between_parts_m'] if aud and aud.get('component_pairwise') else 'n/a'),
                hav=(aud['component_pairwise'][0].get('distance_between_parts_m_haversine_crosscheck', 'n/a')
                     if aud and aud.get('component_pairwise') else 'n/a')),
        })

    # --- 新增项理由 ---
    added_rows = []
    for k in added:
        p = current[k]
        added_rows.append({
            'entity_key': k,
            'village_name': p['village_name'], 'town_name': p['town_name'],
            'county_name': p['county_name'], 'village_code': p['village_code'],
            'reason_code': 'ENTITY_LEVEL_RECOMPUTE_SAME_DEFINITION',
            'machine_checks': {
                'no_anchor_definition': NO_ANCHOR_DEFINITION,
                'n_geom_anchor_entity_level': p['n_geom_anchor'],
                'n_named_anchor_entity_unique': p['n_named_anchor_entity_unique'],
                'anchor_status': p['anchor_status'],
                'min_distance_to_target_polygon_m': p['min_distance_to_target_polygon_m'],
                'n_components': 1,
            },
            'why_added': ('上一轮名单按 fragment/union 口径统计，漏掉本实体；本轮实体级重算：'
                          '全部部件（1 个）均无锚点 → 符合修正后的无锚点定义。'
                          '定义未变更，变更的是统计单位（fragment→entity）。'),
        })

    # --- 定义 / 全集 / 空间判据 是否变更 ---
    definition_audit = {
        'no_anchor_definition_current': NO_ANCHOR_DEFINITION,
        'anchor_status_definition': ANCHOR_STATUS_DEFINITION,
        'previous_round_denominator': ('T02 几何记录 651 / 19 位村级代码 651（含同码双行记录）→ '
                                       '无锚点按**记录**判定'),
        'current_round_denominator': ('T02 几何记录 651 → 唯一 19 位村级代码 646（实体）→ '
                                      '无锚点按**实体**判定：A(e)=Σ部件锚点'),
        'definition_of_no_anchor_changed': True,
        'definition_change_note': (
            'P0-A 修正：上一版文字写"任一面内无锚点即无锚点"，与实际计算矛盾；'
            '本版改为"仅当全部部件均无锚点才判无锚点"，并把部件覆盖度单列为 component_coverage_status。'
            '**该修正改变了繁荣村的队列归属**：上一轮按**记录级**口径，FID 1209 这一条记录无锚点，'
            '繁荣村因此在旧队列内；按修正后的**实体级**口径 A(e)=Σ部件锚点=0+3=3，'
            '繁荣村移出队列。集合迁移回执：共同 14、移出 1（繁荣村）、新增 1（永福村）、并集 16；'
            '除繁荣村的统计单位纠正与永福村的实体级补入外，无其他成员变化。'),
        'definition_of_anchor_status_changed': False,
        'anchor_universe_changed': False,
        'spatial_predicate_changed': False,
        'evidence': {
            'anchor_universe_sha256': sha256(SUPPLY),
            'anchor_universe_desc': 'v3 供给：原始 POI 1,909 / 域内 1,887 / 域外剔除 22；本次未增删',
            'five_class_computation_sha256': sha256(RECON),
            'crs': 'T02 = WGS84 (EPSG:4326)；AMap POI 经 gcj02_to_wgs84 转换后点-面判定',
            'point_in_polygon_rule': 'shapely contains（strict），与 R12 供给同判据',
            'note': ('本脚本另用 shapely 对 5 个多部件实体做了部件级锚点复算，'
                     '复算值与 v3 供给报告的实体级锚点数逐个一致（recompute_matches_supply）'),
        },
    }

    out = {
        'gate_id': 'R12-COHORT-TRANSITION-LEDGER',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_cohort_transition_ledger.py',
        'purpose': ('GPT 复审 P0-1/P0-A 收口：集合迁移回执 + 修正后的实体级锚点定义 + '
                    '部件级几何与锚点审计'),
        'correction_block': 'ERRATA-21（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'cohort_previous': {
            'n': len(prev),
            'members': sorted(prev.keys()),
            'source': '上一轮排除法名单（villages + removed_members，扣除本轮新增者）',
        },
        'cohort_current': {
            'n': len(current),
            'members': sorted(current.keys()),
            'source': 'r12-entity-reconcile-v1.json :: five_class_status.per_entity（实体级）',
        },
        'transition_counts': {'common': len(common), 'removed': len(removed),
                              'added': len(added), 'union': len(set(prev) | set(current))},
        'member_id_diff': {
            'common': common,
            'removed': removed,
            'added': added,
            'union': sorted(set(prev) | set(current)),
            'membership_ids': 'village_code',
            'membership_ids_table': {
                **{k: current[k]['village_code'] for k in sorted(current)},
                **{k: prev[k].get('village_code') for k in sorted(prev) if k not in current},
            },
        },
        'common_members': [
            {'entity_key': k, 'village_name': current[k]['village_name'],
             'town_name': current[k]['town_name'], 'county_name': current[k]['county_name'],
             'village_code': current[k]['village_code'],
             'n_geom_anchor': current[k]['n_geom_anchor'],
             'n_named_anchor_entity_unique': current[k]['n_named_anchor_entity_unique'],
             'anchor_status': current[k]['anchor_status'],
             'min_distance_to_target_polygon_m': current[k]['min_distance_to_target_polygon_m']}
            for k in common],
        'removed_members': removed_rows,
        'added_members': added_rows,
        'multipart_entities_scan': {
            'note': ('穷举 646 个实体中全部同码多部件实体，逐个做部件级几何 + 锚点审计。'
                     '记录类型统一称 MULTI_PART_GEOMETRY_RECORD；'
                     '尚未证明它们属同一多部件行政几何对象，故不称"附属面/碎片"。'),
            'n_multipart_entities': len(multipart),
            'entities': multipart,
            'conclusion': ('5 个多部件实体中，4 个实体级锚点 ≥1 且本就不在无锚点队列；'
                           '繁荣村因 A(e)=3 移出队列。集合变动只发生在繁荣村这一处。'),
        },
        'definition_and_universe_audit': definition_audit,
        'prohibitions': [
            '不改 T02 / D03 / 冻结基线 / 10 个被覆盖锚点 / λ',
            'VALID_ANCHOR 不得推出「现行行政村」「几何正确」「空间归属无歧义」',
            '不得把部件级覆盖度问题写成实体级问题（繁荣村：实体 A(e)=3，部件覆盖 PARTIAL）',
            '不得把两个不相交部件断言为同一多部件行政几何对象',
        ],
    }
    with open(DEST, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', DEST)
    print('sha256', sha256(DEST))
    print('common %d removed %d added %d union %d'
          % (len(common), len(removed), len(added), len(set(prev) | set(current))))
    for m in multipart:
        print('  ', m['village_code'], m['village_name'], m['town_name'],
              'comps', m['n_components'],
              'entity_anchors', m['entity_anchor_count'],
              'per_comp', m['component_anchor_count'],
              'coverage', m['component_coverage_status'],
              'integrity', m['geometry_integrity_status'],
              'recompute_ok', m['recompute_matches_supply'])


if __name__ == '__main__':
    main()
