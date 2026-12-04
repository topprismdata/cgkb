#!/usr/bin/env python3
"""L5 分状态交付 v2：用 T02 原始乡镇/县级码做匹配，歧义一律挂起不猜。

v1 的缺陷（已作废）：按 (district, name) 匹配并取 `pool[0]` —— 同名跨乡镇时靠行序分配，
且把结果统一标成 REFERENCE_UNVERIFIED。实测 D03 有 8 组同名（16 个实体）。

v2 的匹配证据链（逐级，越靠前越强）：
  1. (county_code, town_code, name) 唯一 → geometry_status=REFERENCE_UNVERIFIED
  2. 同上多条但 town_code 相同（重复行）→ 取 entity_id 最小者，其余 DUPLICATE_ENTITY
  3. (county_code, name) 唯一但乡镇不一致 → mapping_status=CANDIDATE_LINK（几何仍给，但标注仅名称证据）
  4. 仍多条 → AMBIGUOUS_PARKED（不给几何，列出候选）
  5. 无匹配 → NO_GEOMETRY

T02 原始件字段：CJDCQMC=村/社区名、XZXZQDM=乡镇码(9位)、XJXZQDM=县级码(6位)、SJXZQDM=市级码。

产物：build-output/changsha-l5-v2/
"""
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

import shapefile
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-l5-v2'
RAW = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'
D03_VILL = ROOT / 'data/t01/raw/D03/villages_v1.json.gz'
D03_TOWN = ROOT / 'data/t01/raw/D03/townships.csv'
SUPPLY = ROOT / 'build-output/changsha-pilot-v1/supply-matrix-v5.csv'

CS = {'芙蓉区': '430102', '天心区': '430103', '岳麓区': '430104', '开福区': '430105',
      '雨花区': '430111', '望城区': '430112', '长沙县': '430121', '浏阳市': '430181',
      '宁乡市': '430182'}
CS_CODES = set(CS.values())


def type_of(name):
    return '社区' if name.endswith('社区') else '行政村'


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- D03 实体 ----
    with gzip.open(D03_VILL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    town_name = {}
    with open(D03_TOWN, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            code = str(r.get('township_code') or '')
            if len(code) >= 9:
                town_name[code[:9]] = r.get('township_name')
    cand = {}
    with open(SUPPLY, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            cand[r['d03_id']] = int(r['total_candidates'])

    ents = []
    for dn, dc in CS.items():
        for v in (vg.get(dc + '000000') or {}).get('villages') or []:
            t = v.get('type')
            if t not in ('社区', '行政村'):
                continue
            ents.append({'id': v.get('code'), 'name': v['name'], 'type': t,
                         'district': dn, 'county': dc, 'town': str(v.get('town') or ''),
                         'town_name': town_name.get(str(v.get('town') or ''), 'UNKNOWN'),
                         'n_candidates': cand.get(str(v.get('code')), 0)})

    # 证据链：T02 与 D03 的**乡镇码不同源**（实测 东门村：T02 430181126 vs D03 430181100，
    # 但两边乡镇名都是「沙市镇」）→ 第三级键用**乡镇名**，乡镇码仅作辅助证据记录。
    by3 = defaultdict(list); by2 = defaultdict(list)
    for e in ents:
        by3[(e['county'], e['town_name'], e['name'])].append(e)
        by2[(e['county'], e['name'])].append(e)

    # ---- T02 原始面（仅长沙 9 区市）----
    r = shapefile.Reader(str(RAW))
    fields = [x[0] for x in r.fields[1:]]
    polys = []
    for sr in r.iterShapeRecords():
        d = dict(zip(fields, sr.record))
        cc = str(d.get('XJXZQDM') or '')
        if cc not in CS_CODES:
            continue
        g = shape(sr.shape.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        polys.append({'name': str(d.get('CJDCQMC') or '').strip(),
                      'county': cc, 'town': str(d.get('XZXZQDM') or ''),
                      'town_name': str(d.get('XZXZQMC') or ''),
                      'geom': g})
    print(f'D03 实体 {len(ents)} | T02 长沙面 {len(polys)}', flush=True)

    # 多部件村：同一 (县, 乡镇码, 名) 可能有多个面 → 先并集（实测长沙 19 个键 / 39 个面）
    grouped = defaultdict(list)
    for p in polys:
        grouped[(p['county'], p['town'], p['name'])].append(p)
    merged = []
    for k, ps in grouped.items():
        g = ps[0]['geom'] if len(ps) == 1 else shapely.union_all([x['geom'] for x in ps])
        merged.append({'name': ps[0]['name'], 'county': ps[0]['county'], 'town': ps[0]['town'],
                       'town_name': ps[0]['town_name'], 'geom': g, 'n_parts': len(ps)})
    print(f'面合并：{len(polys)} → {len(merged)} 组（多部件键 {sum(1 for x in merged if x["n_parts"]>1)} 个）', flush=True)

    assigned, used = {}, set()
    parked, dup = [], []
    status_counter = Counter()

    for p in merged:
        key3 = (p['county'], p['town_name'], p['name'])
        cands = by3.get(key3) or []
        if not cands:
            cands2 = by2.get((p['county'], p['name'])) or []
            cands2 = [e for e in cands2 if e['type'] == type_of(p['name'])]
            if len(cands2) == 1:
                e = cands2[0]
                assigned[e['id']] = (p, 'CANDIDATE_LINK')
                status_counter['CANDIDATE_LINK'] += 1
            elif len(cands2) > 1:
                parked.append({'polygon_name': p['name'], 'polygon_town': p['town_name'],
                               'candidates': [{'id': x['id'], 'town': x['town_name'],
                                               'name': x['name']} for x in cands2]})
                status_counter['AMBIGUOUS_PARKED'] += 1
            else:
                status_counter['UNMATCHED_POLYGON'] += 1
            continue
        # key3 命中：先按类型过滤
        typed = [e for e in cands if e['type'] == type_of(p['name'])]
        if not typed:
            status_counter['TYPE_MISMATCH'] += 1
            continue
        if len(typed) == 1:
            assigned[typed[0]['id']] = (p, 'REFERENCE_UNVERIFIED')
            status_counter['REFERENCE_UNVERIFIED'] += 1
        else:
            # 同 (县,乡镇,名) 多条 = 重复行 → 确定性取最小 ID，其余标 DUPLICATE
            typed_sorted = sorted(typed, key=lambda x: str(x['id']))
            keep = typed_sorted[0]
            assigned[keep['id']] = (p, 'REFERENCE_UNVERIFIED')
            status_counter['REFERENCE_UNVERIFIED'] += 1
            for other in typed_sorted[1:]:
                dup.append({'id': other['id'], 'name': other['name'],
                            'town': other['town_name'], 'kept_id': keep['id']})
                status_counter['DUPLICATE_ENTITY'] += 1

    # ---- 输出 ----
    feats = []
    for e in ents:
        if e['id'] in assigned:
            p, mstat = assigned[e['id']]
            feats.append({'type': 'Feature',
                          'geometry': shapely.geometry.mapping(p['geom']),
                          'properties': {
                              'entity_id': e['id'], 'name': e['name'],
                              'name_t02': p['name'], 'entity_type': 'AUTONOMOUS_ORG',
                              'admin_level': 'L5_VILLAGE_COMMUNITY', 'tree_depth': 5,
                              'geometry_source_level': 'L5_VILLAGE_COMMUNITY',
                              'district': e['district'], 'district_code': e['county'],
                              'town_code': e['town'], 'town_name': e['town_name'],
                              'source_codes': f"D03:{e['id']};T02:XZXZQDM={p['town']}",
                              'town_code_t02': p['town'],
                              'town_code_d03': e['town'],
                              'town_code_matches': p['town'] == e['town'],
                              'n_t02_parts': p['n_parts'],
                              'mapping_status': mstat,
                              'geometry_status': 'REFERENCE_UNVERIFIED',
                              'release_status': 'HOLD',
                              'n_candidates': e['n_candidates']}})
    (OUT / 'changsha-l5-covered.geojson').write_text(
        json.dumps({'type': 'FeatureCollection', 'features': feats}, ensure_ascii=False),
        encoding='utf-8')

    with open(OUT / 'changsha-l5-gap.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['entity_id', 'name', 'type', 'district', 'town_code', 'town_name',
                    'n_candidates', 'reason'])
        for e in ents:
            if e['id'] in assigned:
                continue
            reason = ('AMBIGUOUS_PARKED'
                      if any(e['id'] == c['id'] for g in parked for c in g['candidates'])
                      else ('DUPLICATE_ENTITY' if any(e['id'] == x['id'] for x in dup)
                            else 'NO_GEOMETRY'))
            w.writerow([e['id'], e['name'], e['type'], e['district'], e['town'],
                        e['town_name'], e['n_candidates'], reason])

    with open(OUT / 'changsha-l5-parked.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['t02_polygon_name', 't02_town', 'n_candidates', 'candidate_ids'])
        for g in parked:
            w.writerow([g['polygon_name'], g['polygon_town'], len(g['candidates']),
                        '|'.join(f"{c['id']}:{c['town']}" for c in g['candidates'])])

    idx = {'product': 'changsha_l5_index', 'version': 'v2',
           'note': ('REFERENCE_UNVERIFIED=县+乡镇+名唯一匹配；CANDIDATE_LINK=仅县+名唯一、乡镇不一致；'
                    'AMBIGUOUS_PARKED/DUPLICATE_ENTITY/NO_GEOMETRY 均无几何'),
           'entities': []}
    amb_ids = {c['id'] for g in parked for c in g['candidates']}
    dup_ids = {x['id'] for x in dup}
    for e in ents:
        if e['id'] in assigned:
            st = assigned[e['id']][1]
        elif e['id'] in amb_ids:
            st = 'AMBIGUOUS_PARKED'
        elif e['id'] in dup_ids:
            st = 'DUPLICATE_ENTITY'
        else:
            st = 'NO_GEOMETRY'
        idx['entities'].append({'entity_id': e['id'], 'name': e['name'], 'type': e['type'],
                                'district': e['district'], 'town_code': e['town'],
                                'town_name': e['town_name'],
                                'n_candidates': e['n_candidates'], 'status': st})
    (OUT / 'changsha-l5-index.json').write_text(json.dumps(idx, ensure_ascii=False, indent=1),
                                                encoding='utf-8')

    st = Counter(x['status'] for x in idx['entities'])
    summary = {
        'n_entities': len(ents),
        'n_polygons_changsha': len(polys),
        'status_counts': dict(st),
        'n_with_geometry': sum(1 for x in idx['entities']
                               if x['status'] in ('REFERENCE_UNVERIFIED', 'CANDIDATE_LINK')),
        'n_without_geometry': sum(1 for x in idx['entities']
                                  if x['status'] not in ('REFERENCE_UNVERIFIED', 'CANDIDATE_LINK')),
        'by_type': {t: {'n': sum(1 for e in ents if e['type'] == t),
                        'with_geometry': sum(1 for e in ents if e['type'] == t
                                             and e['id'] in assigned)}
                    for t in ('社区', '行政村')},
        'parked_polygons': len(parked),
        'parked_entities': len(amb_ids),
        'duplicate_entities': len(dup_ids),
        'unmatched_polygons': status_counter.get('UNMATCHED_POLYGON', 0),
        'type_mismatch_polygons': status_counter.get('TYPE_MISMATCH', 0),
    }
    (OUT / 'changsha-l5-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                  encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print('\n挂起（不猜）的歧义组:')
    for g in parked[:10]:
        print('  ', g['polygon_name'], g['polygon_town'], '→', [c['id'] for c in g['candidates']])
    print('\n重复行:', dup[:10])
    print('WROTE', OUT)


if __name__ == '__main__':
    main()