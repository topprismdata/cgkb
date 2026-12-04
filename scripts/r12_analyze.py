#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 长沙市域村级锚点供给普查 —— 分析层（可重跑）。

范围：仅长沙市域（4301 码下 7 县市区 / 77 镇乡 / 651 行政村）。
域外 POI（如邻市溢出的村委会）显式剔除并登记，不静默丢弃。
输出：
  r12-village-anchor-supply-citywide.json
  r12-village-anchor-supply-liuyang.json
  r11-citywide-unit-feasibility.json

用法：
  python3 scripts/r12_analyze.py --tag -v3
"""
import argparse
import collections
import json
import os
import re
import sys
import warnings

warnings.filterwarnings('ignore')
import numpy as np
import shapefile
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from frozen_gs84_to_gcj02 import gcj02_to_wgs84
from cgkb_entity import build_entities

OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
CHANGSHA_CODE = '4301'
CHANGSHA_COUNTIES = {'宁乡市', '岳麓区', '开福区', '望城区', '浏阳市', '长沙县', '雨花区'}
CITYNAME = '长沙市'

# 归一化词表。顺序敏感：长词必须在短词之前，否则「村委会」先被替成「村部」之类。
# 另需剥离「中共」「总支部」「村务监督委员会」「人民调解委员会」等非村委会后缀。
STRIP_TOKENS = [
    # 行政区前缀
    '长沙县', '浏阳市', '宁乡市', '望城区', '岳麓区', '开福区', '雨花区', '长沙市', '湖南省',
    # 组织后缀（长 → 短）
    '村民委员会', '村支部委员会', '支部委员会', '总支委员会', '总支部委员会',
    '村务监督委员会', '人民调解委员会', '村民议事会', '党员先锋岗',
    '村委会', '村部', '村民小组',
    '公共服务中心', '便民服务站', '服务站', '党群服务中心', '综合服务中心',
    '新时代文明实践站', '居家养老服务站', '退役军人服务站', '人社服务窗口',
    '村级服务站', '党建', '中共', '中共支部', '支委会', '委员会', '服务厅',
    # 层级词
    '街道', '镇', '乡', '村', '社区', '居委会', '居民委员会',
]


def cand_names(raw):
    s = raw or ''
    for tok in STRIP_TOKENS:
        s = s.replace(tok, '')
    return re.sub(r'[（）()\[\]【】·、,，.。\s\-—_]', '', s)


def name_variants(cn, village_names):
    """候选名 → 可能匹配的村名集合。

    归一化把「泉山村村民委员会」剥成「泉山」，而 T02 村名是「泉山村」——
    差一个「村」字。故候选集需同时尝试「原样」「补村字」「去村字」三形，
    再加上剥掉镇名前缀的形式（如「东湖塘在凤」→「在凤」）。
    纯子串匹配太松（同名村 → 歧义），故只取能唯一落到 T02 村名的形式。
    """
    cands = {cn}
    if cn:
        cands.add(cn + '村')
        if cn.endswith('村'):
            cands.add(cn[:-1])
    # 剥镇名前缀：'东湖塘在凤' → '在凤' / '在凤村'
    tail = cn
    for t in TAIL_CANDIDATES:
        if tail.startswith(t) and len(tail) > len(t):
            tail = tail[len(t):]
            break
    if tail and tail != cn:
        cands.add(tail)
        cands.add(tail + '村')
        if tail.endswith('村'):
            cands.add(tail[:-1])
    return {c for c in cands if c in village_names}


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
    names = [d['CJDCQMC'] for k, d in vils]
    towns = [d['XZXZQMC'] for k, d in vils]
    counties = [d['XJXZQMC'] for k, d in vils]
    codes = [d['CJDCQDM'] for k, d in vils]   # 村级行政代码（实体主键）
    return vils, geoms, names, towns, counties, codes, STRtree(geoms)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='', help='产物版本后缀，如 -v3')
    args = ap.parse_args()
    tag = args.tag

    vils, geoms, names, towns, counties, codes, tree = load_t02()
    print(f'T02 长沙市域 镇乡村面（几何记录）: {len(vils)}')

    pois_path = os.path.join(OUT, 'r12-village-anchor-pois' + tag + '.json')
    state_path = os.path.join(OUT, 'r12-harvest-state' + tag + '.json')
    pois = json.load(open(pois_path, encoding='utf-8'))
    state = json.load(open(state_path, encoding='utf-8'))
    print(f'POIs: {len(pois)}  towns attempted: {len(state.get("attempted", []))}  '
          f'done: {len(state.get("done", []))}  fails: {len(state.get("fails", []))}')

    # --- 范围过滤：域外 POI 显式剔除并登记 ---
    inscope, outscope = {}, []
    for pid, p in pois.items():
        if p.get('cityname') == CITYNAME and p.get('district') in CHANGSHA_COUNTIES:
            inscope[pid] = p
        else:
            outscope.append({'poi_id': pid, 'name': p.get('name'), 'cityname': p.get('cityname'),
                              'adname': p.get('adname'), 'town_name': p.get('town_name'),
                              'reason': 'OUT_OF_CHANGSHA_SCOPE'})
    print(f'域内 POI: {len(inscope)}  域外剔除: {len(outscope)}')

    # --- 实体对账：同一 19 位村码的多个面合并为一个行政实体 ---
    entity_of_idx, entity_meta = build_entities(codes)
    n_multipart = sum(1 for m in entity_meta if m['n_parts'] > 1)
    print(f'实体对账：几何记录 {len(vils)} → 行政实体 {len(entity_meta)}'
          f'（多部件实体 {n_multipart} 个）')
    if n_multipart:
        for m in entity_meta:
            if m['n_parts'] > 1:
                names_m = [names[i] for i in m['part_idx']]
                towns_m = [towns[i] for i in m['part_idx']]
                print(f"  多部件: {towns_m[0]} {names_m[0]} -> {m['n_parts']} 面")

    # --- POI → 村面几何归属 ---
    # 村名索引：同名村（跨镇/县重名）在此展开，名称匹配歧义由它自然体现
    name_index = collections.defaultdict(list)
    for i, nm in enumerate(names):
        name_index[nm].append(i)
    village_names = set(names)
    # 镇名前缀表：用于把「东湖塘在凤」这类 POI 名剥成「在凤」。
    # 必须同时包含「去后缀的镇名干」（如「白箬铺镇」→「白箬铺」）：
    # 高德 POI 名常写「白箬铺镇光明村村民委员会」或「白箬铺光明村村委会」，
    # 只按完整镇名（带「镇/乡/街道」）剥离会漏掉后者，导致名称匹配漏召。
    # （GPT 2026-12-03 复核指出该示例；实测修正后 POI 级 538→902、村级 437→564）
    global TAIL_CANDIDATES
    stems = set(towns)
    for t in list(stems):
        for suf in ('镇', '乡', '街道'):
            if t.endswith(suf):
                stems.add(t[:-len(suf)])
    TAIL_CANDIDATES = sorted(stems, key=len, reverse=True)
    village_hits = collections.defaultdict(list)
    poi_geom_ok = 0
    poi_multi = 0
    poi_records = []
    for pid, p in inscope.items():
        lon, lat = [float(x) for x in p['location'].split(',')]
        wlon, wlat = gcj02_to_wgs84(lon, lat)
        pt = Point(wlon, wlat)
        hits = list(tree.query(pt, predicate='intersects'))
        if len(hits) > 1:
            poi_multi += 1
        if hits:
            poi_geom_ok += 1
        cn = cand_names(p.get('name'))
        matched = name_variants(cn, village_names)
        name_hits = sorted({i for nm in matched for i in name_index.get(nm, [])})
        poi_records.append({
            'poi_id': pid, 'name': p.get('name'), 'candidate_name': cn,
            'town_name': p.get('town_name'), 'district': p.get('district'),
            'location_gcj02': p.get('location'), 'location_wgs84': [wlon, wlat],
            'typecode': p.get('typecode'),
            'geometric_village_hits': [names[i] for i in hits],
            'geometric_town_hits': sorted({towns[i] for i in hits}),
            'n_geometric_hits': len(hits),
            'name_match': ('NAME_MATCH_UNIQUE' if len(name_hits) == 1
                           else ('NAME_AMBIGUOUS' if len(name_hits) > 1 else 'NAME_NO_MATCH')),
            'name_matched_villages': [names[i] for i in name_hits],
        })
        for i in hits:
            village_hits[i].append(pid)

    # --- 逐村供给 ---
    supply = []
    for i, (k, d) in enumerate(vils):
        vname, tname, cname = names[i], towns[i], counties[i]
        ids = village_hits.get(i, [])
        # 名称匹配是独立证据通道：POI 名归一后等于该村名（且唯一匹配），
        # 与该 POI 是否几何落入本村面无关。
        named = [r for r in poi_records
                 if vname in r.get('name_matched_villages', [])
                 and r['name_match'] == 'NAME_MATCH_UNIQUE']
        # 两个口径必须分开报，不能混在一张表里：
        #   geom_*  = 锚点 POI 的点几何落入该村面（强证据，机器可算）
        #   name_*  = 锚点 POI 名称归一后与村名匹配（弱证据）
        #   any_*   = 两者并集（任一成立即算有锚点）
        # 「无锚点」有两个不同含义：无几何锚点 / 无任何锚点。二者数字不同，必须分别列出。
        supply.append({
            'village_idx': i,
            'village_code': codes[i],
            'entity_id': entity_of_idx[i],
            'village_name': vname, 'town_name': tname, 'county_name': cname,
            'n_anchor_geometrically_inside': len(ids),
            'n_anchor_named_match': len(named),
            'n_anchor_any': len(set(ids) | set(n['poi_id'] for n in named)),
            'status_geom': 'SUPPLIED' if len(ids) > 0 else 'NO_ANCHOR',
            'status_any': 'SUPPLIED' if (ids or named) else 'NO_ANCHOR',
            'anchor_poi_ids': sorted(ids),
            'named_anchor_poi_ids': sorted({n['poi_id'] for n in named}),
        })

    # --- 实体级聚合 ---
    # 同一行政实体的多个面，其锚点取并集：拆面不应把锚点「分给」其中一个面。
    esupply = []
    for m in entity_meta:
        parts = [supply[i] for i in m['part_idx']]
        gids = sorted({pid for pp in parts for pid in pp['anchor_poi_ids']})
        nids = sorted({pid for pp in parts for pid in pp['named_anchor_poi_ids']})
        p0 = parts[0]
        esupply.append({
            'entity_id': m['entity_id'], 'village_code': m['village_code'],
            'n_parts': m['n_parts'], 'part_idx': m['part_idx'],
            'village_name': p0['village_name'], 'town_name': p0['town_name'],
            'county_name': p0['county_name'],
            'n_anchor_geometrically_inside': len(gids),
            'n_anchor_named_match': len(nids),
            'n_anchor_any': len(set(gids) | set(nids)),
            'anchor_poi_ids': gids,
            'named_anchor_poi_ids': nids,
            'status_geom': 'SUPPLIED' if len(gids) > 0 else 'NO_ANCHOR',
            'status_any': 'SUPPLIED' if (gids or nids) else 'NO_ANCHOR',
        })
    supply = esupply   # 后续所有统计一律用实体级
    n_v = len(supply)
    ge1 = sum(1 for s in supply if s['n_anchor_geometrically_inside'] >= 1)
    ge2 = sum(1 for s in supply if s['n_anchor_geometrically_inside'] >= 2)
    nm1 = sum(1 for s in supply if s['n_anchor_named_match'] >= 1)
    any1 = sum(1 for s in supply if s['n_anchor_any'] >= 1)
    no_geom = [s for s in supply if s['n_anchor_geometrically_inside'] == 0]
    no_any = [s for s in supply if s['n_anchor_any'] == 0]
    name_only = [s for s in supply
                 if s['n_anchor_geometrically_inside'] == 0 and s['n_anchor_named_match'] >= 1]
    name_status = collections.Counter(r['name_match'] for r in poi_records)
    by_county = {}
    for c in sorted(CHANGSHA_COUNTIES):
        sub = [s for s in supply if s['county_name'] == c]
        if not sub:
            continue
        by_county[c] = {
            'v': len(sub),
            'ge1': sum(1 for s in sub if s['n_anchor_geometrically_inside'] >= 1),
            'no_geom': sum(1 for s in sub if s['n_anchor_geometrically_inside'] == 0),
            'no_any': sum(1 for s in sub if s['n_anchor_any'] == 0),
            'name_only_no_geom': sum(1 for s in sub
                                     if s['n_anchor_geometrically_inside'] == 0
                                     and s['n_anchor_named_match'] >= 1),
            'ge1_pct': round(100.0 * sum(1 for s in sub if s['n_anchor_geometrically_inside'] >= 1) / len(sub), 1),
        }

    result = {
        'scope': {'city': '长沙市', 'counties': sorted(CHANGSHA_COUNTIES),
                  'n_townships_harvested': len(state.get('attempted', [])),
                  'failed_townships': state.get('fails', [])},
        'n_townships_harvested': len(state.get('attempted', [])),
        'n_townships_completed_strict': len(state.get('done', [])),
        'failed_townships': state.get('fails', []),
        'n_raw_pois_collected': len(pois),
        'n_raw_pois_in_scope': len(inscope),
        'n_out_of_scope_excluded': len(outscope),
        'n_villages': n_v,
        'n_geometry_records': len(vils),
        'entity_reconciliation': {
            'n_entities': len(entity_meta),
            'n_geometry_records': len(vils),
            'n_multipart_entities': n_multipart,
            'multipart_detail': [
                {'village_code': m['village_code'],
                 'village_name': names[m['part_idx'][0]],
                 'town_name': towns[m['part_idx'][0]],
                 'n_parts': m['n_parts'],
                 'part_idx': m['part_idx']}
                for m in entity_meta if m['n_parts'] > 1],
            'note': '同一 19 位村级行政代码的多个几何面合并为一个行政实体（R02 MULTIPART_AND_DUPLICATE_ENTITY_AUDIT）；'
                    '「村」的统计口径一律用实体数，几何记录数单列。',
        },
        'village_anchor_status_geom': {
            'SUPPLIED': ge1, 'NO_ANCHOR': len(no_geom)},
        'village_anchor_status_any': {
            'SUPPLIED': any1, 'NO_ANCHOR': len(no_any)},
        'n_villages_ge1_geom_anchor': ge1,
        'n_villages_ge1_named_anchor': nm1,
        'n_villages_ge1_any_anchor': any1,
        'n_villages_ge2_anchors': ge2,
        'n_villages_no_geom_anchor': len(no_geom),
        'n_villages_no_any_anchor': len(no_any),
        'n_villages_name_only_no_geom': len(name_only),
        # 四分类（GPT 2026-12-03 裁决要求）：几何×名称的互斥四格，比分别报三个数更清晰，
        # 且避免读者误以为所有几何锚点村都同时拥有名称证据。
        'quad_classification': {
            'GEOM_AND_NAME': sum(1 for s in supply
                                 if s['n_anchor_geometrically_inside'] >= 1
                                 and s['n_anchor_named_match'] >= 1),
            'GEOM_ONLY': sum(1 for s in supply
                             if s['n_anchor_geometrically_inside'] >= 1
                             and s['n_anchor_named_match'] == 0),
            'NAME_ONLY': len(name_only),
            'NEITHER': len(no_any),
        },
        'n_villages_no_anchor_records': len(no_any),
        'n_villages_no_anchor_unique': len({(s['village_name'], s['town_name']) for s in no_any}),
        'no_geom_anchor_list': [{'village_name': s['village_name'], 'town_name': s['town_name'],
                                 'county_name': s['county_name'],
                                 'n_named': s['n_anchor_named_match']} for s in no_geom],
        'poi_name_match': dict(name_status),
        'poi_geometrically_inside_a_village': poi_geom_ok,
        'poi_multi_village_hits': poi_multi,
        'anchor_conflicts': {
            'anchor_name_matches_multiple': name_status.get('NAME_AMBIGUOUS', 0),
            'name_vs_geometry_disagree': sum(
                1 for r in poi_records
                if r['name_match'] == 'NAME_MATCH_UNIQUE' and r['n_geometric_hits'] > 0
                and not any(names_h in r['geometric_village_hits']
                            for names_h in [r['candidate_name']])),
        },
        'by_county': by_county,
    }
    out = {'result': result, 'village_supply': supply, 'poi_records': poi_records,
           'out_of_scope_excluded': outscope}
    p1 = os.path.join(OUT, 'r12-village-anchor-supply-citywide' + tag + '.json')
    json.dump(out, open(p1, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'written {p1}')

    # --- 浏阳子集 ---
    ly = [s for s in supply if s['county_name'] == '浏阳市']
    ly_recs = [r for r in poi_records if r['district'] == '浏阳市']
    ly_out = {
        'result': {
            'scope': {'county': '浏阳市'},
            'n_villages': len(ly),
            'village_anchor_status_geom': {
                'SUPPLIED': sum(1 for s in ly if s['status_geom'] == 'SUPPLIED'),
                'NO_ANCHOR': sum(1 for s in ly if s['status_geom'] == 'NO_ANCHOR')},
            'village_anchor_status_any': {
                'SUPPLIED': sum(1 for s in ly if s['status_any'] == 'SUPPLIED'),
                'NO_ANCHOR': sum(1 for s in ly if s['status_any'] == 'NO_ANCHOR')},
            'n_villages_no_geom_anchor': sum(1 for s in ly if s['n_anchor_geometrically_inside'] == 0),
            'n_villages_no_any_anchor': sum(1 for s in ly if s['n_anchor_any'] == 0),
            'n_villages_ge1_geom_anchor': sum(1 for s in ly if s['n_anchor_geometrically_inside'] >= 1),
            'n_villages_ge1_named_anchor': sum(1 for s in ly if s['n_anchor_named_match'] >= 1),
            'n_villages_no_anchor_records': sum(1 for s in ly if s['n_anchor_geometrically_inside'] == 0),
            'n_raw_pois': len(ly_recs),
            'poi_name_match': dict(collections.Counter(r['name_match'] for r in ly_recs)),
        },
        'village_supply': ly, 'poi_records': ly_recs,
    }
    p2 = os.path.join(OUT, 'r12-village-anchor-supply-liuyang' + tag + '.json')
    json.dump(ly_out, open(p2, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'written {p2}')
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
