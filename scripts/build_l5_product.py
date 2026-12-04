#!/usr/bin/env python3
"""L5（村/社区）分状态交付：有几何的给几何，没几何的给父级归属与状态。

口径（schema v2）：
  entity_id      = D03 18 位 village code（村/社区统一）
  admin_level    = L5_VILLAGE_COMMUNITY
  entity_type    = ADMIN_DIVISION? 否 —— 村/社区是基层群众自治组织 → AUTONOMOUS_ORG
  geometry_status= REFERENCE_UNVERIFIED（T02 参照几何，未获权威认证）
                 / NO_GEOMETRY（无任何公开几何源）
  父级           = D03 town code → townships.csv 名称；OSM AL=8 可提供父级多边形（另表）

产物：
  build-output/changsha-l5-v1/changsha-l5-covered.geojson   有几何的实体
  build-output/changsha-l5-v1/changsha-l5-index.json        全量实体状态清单
  build-output/changsha-l5-v1/changsha-l5-gap.csv           无几何实体（含父级与候选点数）
  build-output/changsha-l5-v1/changsha-l5-summary.json      统计
"""
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-l5-v1'
FENCE = ROOT / 'build-output/changsha-pilot-v1/长沙市-five-level-fence.geojson'
D03_VILL = ROOT / 'data/t01/raw/D03/villages_v1.json.gz'
D03_TOWN = ROOT / 'data/t01/raw/D03/townships.csv'
SUPPLY = ROOT / 'build-output/changsha-pilot-v1/supply-matrix-v5.csv'

CS = {'芙蓉区': '430102', '天心区': '430103', '岳麓区': '430104', '开福区': '430105',
      '雨花区': '430111', '望城区': '430112', '长沙县': '430121', '浏阳市': '430181',
      '宁乡市': '430182'}


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- D03 全量 L5 实体（带稳定编码与父级 town code）----
    with gzip.open(D03_VILL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    ents = []
    for dn, dc in CS.items():
        for v in (vg.get(dc + '000000') or {}).get('villages') or []:
            t = v.get('type')
            if t not in ('社区', '行政村'):
                continue
            ents.append({'entity_id': v.get('code'), 'name': v['name'], 'type': t,
                         'district': dn, 'district_code': dc,
                         'town_code': v.get('town'), 'county': v.get('county')})
    # 父级名称
    # 编码格式不一致：villages 的 town 是 9 位（430102011），townships.csv 是 12 位（430102011000）
    # → 用 12 位的**前 9 位**作键（R03 自查：直接 join 会全部落到 UNKNOWN）
    town_name = {}
    with open(D03_TOWN, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            code = str(r.get('township_code') or '')
            if len(code) >= 9:
                town_name[code[:9]] = r.get('township_name')
    for e in ents:
        e['town_name'] = town_name.get(str(e['town_code']), 'UNKNOWN')

    # ---- 候选点（v5 供给矩阵，按稳定编码）----
    cand = {}
    with open(SUPPLY, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            cand[r['d03_id']] = int(r['total_candidates'])
    for e in ents:
        e['n_candidates'] = cand.get(str(e['entity_id']), 0)

    # ---- T02 已有 L5 几何（名称 × 区 匹配）----
    d = json.load(open(FENCE, encoding='utf-8'))
    t02 = []
    for f in d['features']:
        if f['properties'].get('level') != 5:
            continue
        nm = str(f['properties'].get('unit') or '')
        t02.append({'name': nm, 'district': f['properties'].get('county'),
                    'geom': shape(f['geometry']), 'props': f['properties']})
    by_key = defaultdict(list)
    for t in t02:
        by_key[(t['district'], t['name'])].append(t)

    matched, unmatched = [], []
    used = set()
    for e in ents:
        key = (e['district'], e['name'])
        pool = [t for t in by_key.get(key, []) if id(t) not in used]
        if pool:
            t = pool[0]
            used.add(id(t))
            matched.append((e, t))
        else:
            unmatched.append(e)

    # ---- 输出：有几何 ----
    feats = []
    for e, t in matched:
        feats.append({
            'type': 'Feature',
            'geometry': shapely.geometry.mapping(t['geom']),
            'properties': {
                'entity_id': e['entity_id'], 'name': e['name'],
                'name_t02': t['name'], 'entity_type': 'AUTONOMOUS_ORG',
                'admin_level': 'L5_VILLAGE_COMMUNITY', 'tree_depth': 5,
                'geometry_source_level': 'L5_VILLAGE_COMMUNITY',
                'district': e['district'], 'district_code': e['district_code'],
                'town_code': e['town_code'], 'town_name': e['town_name'],
                'source_codes': f"D03:{e['entity_id']};T02:{t['props'].get('data_source')}",
                'geometry_status': 'REFERENCE_UNVERIFIED',
                'release_status': 'HOLD',
                'n_candidates': e['n_candidates'],
            },
        })
    (OUT / 'changsha-l5-covered.geojson').write_text(
        json.dumps({'type': 'FeatureCollection', 'features': feats}, ensure_ascii=False),
        encoding='utf-8')

    # ---- 输出：缺失清单 ----
    with open(OUT / 'changsha-l5-gap.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['entity_id', 'name', 'type', 'district', 'town_code', 'town_name',
                    'n_candidates', 'geometry_status'])
        for e in unmatched:
            w.writerow([e['entity_id'], e['name'], e['type'], e['district'],
                        e['town_code'], e['town_name'], e['n_candidates'], 'NO_GEOMETRY'])

    # ---- 索引（全量状态）----
    idx = {'product': 'changsha_l5_index', 'version': 'v1',
           'scope': '长沙市 D03 L5 实体（社区/行政村）',
           'note': 'geometry_status 为 REFERENCE_UNVERIFIED 的几何来自 T02（对外分发 HOLD）；'
                   'NO_GEOMETRY 表示无任何公开几何源',
           'entities': [{
               'entity_id': e['entity_id'], 'name': e['name'], 'type': e['type'],
               'district': e['district'], 'town_code': e['town_code'], 'town_name': e['town_name'],
               'n_candidates': e['n_candidates'],
               'geometry_status': 'REFERENCE_UNVERIFIED' if (e, None) in [] else None,
           } for e in ents]}
    matched_ids = {e['entity_id'] for e, _ in matched}
    for r in idx['entities']:
        r['geometry_status'] = ('REFERENCE_UNVERIFIED' if r['entity_id'] in matched_ids
                                else 'NO_GEOMETRY')
    (OUT / 'changsha-l5-index.json').write_text(json.dumps(idx, ensure_ascii=False, indent=1),
                                                encoding='utf-8')

    # ---- 统计 ----
    by_district = defaultdict(lambda: defaultdict(int))
    for e in ents:
        k = e['district']
        by_district[k]['rows'] += 1
        by_district[k][e['type']] += 1
        if e['entity_id'] in matched_ids:
            by_district[k]['with_geometry'] += 1
            by_district[k][e['type'] + '_with_geometry'] += 1
    summary = {
        'n_entities': len(ents),
        'n_with_geometry': len(matched),
        'n_no_geometry': len(unmatched),
        'coverage_pct': round(len(matched) / len(ents) * 100, 2),
        'by_type': {
            '社区': {'n': sum(1 for e in ents if e['type'] == '社区'),
                     'with_geometry': sum(1 for e in ents if e['type'] == '社区'
                                          and e['entity_id'] in matched_ids)},
            '行政村': {'n': sum(1 for e in ents if e['type'] == '行政村'),
                       'with_geometry': sum(1 for e in ents if e['type'] == '行政村'
                                            and e['entity_id'] in matched_ids)},
        },
        'by_district': {k: dict(v) for k, v in by_district.items()},
        'gap_with_candidates': sum(1 for e in unmatched if e['n_candidates'] > 0),
        'gap_without_candidates': sum(1 for e in unmatched if e['n_candidates'] == 0),
    }
    (OUT / 'changsha-l5-summary.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')

    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print('WROTE', OUT)


if __name__ == '__main__':
    main()