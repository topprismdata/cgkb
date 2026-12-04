#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R09/R10/R11 长沙市域空间单元可行性（零模型）。

范围：仅长沙市域（7 县市区 / 77 镇乡 / 651 行政村）。
R09 楼栋 Voronoi 臂可行性、R10 路网块臂可行性、R11 两臂可推断性分级。

B/R 两臂是**独立谓词**不是互斥分层：
  B_feasible = 楼栋数 ≥ 3
  R_feasible = 路网块数 ≥ 3
  anchored   = 几何锚点数 ≥ 1
  B_inferable = B_feasible AND anchored
  R_inferable = R_feasible AND anchored
某村可同时是两臂候选（dual），必须计入两臂各自的���母。

用法：
  python3 scripts/r11_feasibility.py --tag=-v3
"""
import argparse
import collections
import json
import os
import sys
import warnings

warnings.filterwarnings('ignore')
import numpy as np
import shapefile
from shapely.geometry import shape, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from frozen_gs84_to_gcj02 import gcj02_to_wgs84
from cgkb_entity import build_entities

OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
BUILDINGS = os.path.join(ROOT, 'build-output/changsha-pilot-v1/buildings-changsha.json')
ROADS = '/Users/mac/Downloads/边界数据-路网-到街道带海岸线-四级路网-湖南省-长沙市.geojson'
KM2 = 10846.0
CHANGSHA_CODE = '4301'


def kind(n):
    if n.endswith('镇'):
        return '镇'
    if n.endswith('乡'):
        return '乡'
    if n.endswith('街道'):
        return '街道'
    return '其他'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='', help='产物版本后缀，如 -v3')
    args = ap.parse_args()
    tag = args.tag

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
    codes = [d['CJDCQDM'] for k, d in vils]
    tree = STRtree(geoms)
    print(f'T02 长沙市域 镇乡村面（几何记录）: {len(vils)}')

    # 实体对账：同一 19 位村码的多个面合并为一个行政实体（见 cgkb_entity.py / R02）
    entity_of_idx, entity_meta = build_entities(codes)
    n_ent = len(entity_meta)
    print(f'实体对账：几何记录 {len(vils)} → 行政实体 {n_ent}')
    ent_geom = []
    for m in entity_meta:
        u = unary_union([geoms[i] for i in m['part_idx']])
        ent_geom.append(u if u.is_valid else u.buffer(0))

    # ---------- R09 楼栋 ----------
    bj = json.load(open(BUILDINGS, encoding='utf-8'))
    bcnt = [0] * len(geoms)
    ent_bcnt = [0] * n_ent
    for p in bj:
        pt = Point(p['lon'], p['lat'])
        hits = tree.query(pt, predicate='intersects')
        for j in hits:
            bcnt[j] += 1
        # 实体级：同一实体的多个部件只计一次（同一栋楼不得被两个面各计一次）
        for e in {entity_of_idx[j] for j in hits}:
            ent_bcnt[e] += 1
    r09 = []
    for i in range(len(geoms)):
        a = geoms[i].area * KM2
        r09.append({'name': names[i], 'town': towns[i], 'n_buildings': bcnt[i],
                    'area_km2': round(a, 3),
                    'buildings_per_km2': round(bcnt[i] / a, 3) if a > 0 else None,
                    'feasible_ge3': bcnt[i] >= 3, 'feasible_ge10': bcnt[i] >= 10})
    r09_res = {
        'n_villages': len(r09),
        'n_ge3_buildings': sum(1 for x in r09 if x['feasible_ge3']),
        'n_ge10_buildings': sum(1 for x in r09 if x['feasible_ge10']),
        'n_zero': sum(1 for x in r09 if x['n_buildings'] == 0),
        'pct_ge3': round(sum(1 for x in r09 if x['feasible_ge3']) / len(r09) * 100, 1),
        'total_buildings_in_villages': sum(bcnt),
        'note': '楼栋零星分布；楼栋 Voronoi 在村尺度会产生巨大、跨村的单元',
    }

    # ---------- R10 路网块 ----------
    rg = [shape(f['geometry']) for f in json.load(open(ROADS, encoding='utf-8'))['features']]
    blk = [0] * len(geoms)
    blk_area = [0.0] * len(geoms)
    ent_blk = [0] * n_ent
    ent_blk_area = [0.0] * n_ent
    for g in rg:
        hits = tree.query(g, predicate='intersects')
        for j in hits:
            blk[j] += 1
            blk_area[j] += g.intersection(geoms[j]).area
        for e in {entity_of_idx[j] for j in hits}:
            ent_blk[e] += 1
            ent_blk_area[e] += g.intersection(ent_geom[e]).area
    r10 = []
    for i in range(len(geoms)):
        frac = blk_area[i] / geoms[i].area if geoms[i].area > 0 else 0
        r10.append({'name': names[i], 'town': towns[i], 'n_blocks': blk[i],
                    'block_area_km2': round(blk_area[i] * KM2, 3),
                    'village_area_km2': round(geoms[i].area * KM2, 3),
                    'block_area_fraction': round(frac, 4)})
    rb = [x['n_blocks'] for x in r10]
    r10_res = {
        'n_villages': len(r10), 'n_blocks_total_citywide': len(rg),
        'villages_with_ge1_block': sum(1 for x in r10 if x['n_blocks'] >= 1),
        'villages_with_ge3_blocks': sum(1 for x in r10 if x['n_blocks'] >= 3),
        'blocks_per_village_min': min(rb),
        'blocks_per_village_median': sorted(rb)[len(rb) // 2],
        'blocks_per_village_max': max(rb),
        'block_area_fraction_median': round(sorted(x['block_area_fraction'] for x in r10)[len(r10) // 2], 4),
        'mean_block_area_km2': round(sum(g.area for g in rg) / len(rg) * KM2, 3),
        'semantic_check': '源为「四级路网」面状块（非线要素）',
        'limitation': '块面语义为「四级路网」而非论文 H/M/O 三级分层；块面粒度均 4.00 km²，对小村可能过粗',
    }

    # ---------- R11 分级 ----------
    supply = json.load(open(os.path.join(OUT, 'r12-village-anchor-supply-citywide' + tag + '.json'),
                            encoding='utf-8'))
    # 供给表已按行政实体聚合（实体主键 = 19 位村级代码）。
    # 必须用 entity_id 索引：(镇名, 村名) 并不唯一
    # （沿溪桥村/仙湖村/双龙村/繁荣村/沩峰村 各被拆成 2 个几何面，
    #  用 (镇,村名) 建键会静默取到错行，导致 anchored 计数虚高）。
    sup = {s['entity_id']: s for s in supply['village_supply']}
    missing = [i for i in range(n_ent) if i not in sup]
    assert not missing, f'供给表缺少 entity_id: {missing[:10]}'
    rows11 = []
    for m in entity_meta:
        e = m['entity_id']
        s = sup.get(e, {'n_anchor_geometrically_inside': 0, 'n_anchor_named_match': 0})
        i0 = m['part_idx'][0]
        rows11.append({'entity_id': e, 'village_code': m['village_code'],
                        'n_parts': m['n_parts'],
                        'name': names[i0], 'town': towns[i0], 'county': counties[i0],
                        'n_buildings': ent_bcnt[e], 'n_blocks': ent_blk[e],
                        'n_anchor_geom': s['n_anchor_geometrically_inside'],
                        'n_anchor_named': s['n_anchor_named_match']})
    for x in rows11:
        f = {'B_feasible': x['n_buildings'] >= 3,
             'R_feasible': x['n_blocks'] >= 3,
             'anchored': x['n_anchor_geom'] >= 1}
        x.update(f)
        x['B_inferable'] = f['B_feasible'] and f['anchored']
        x['R_inferable'] = f['R_feasible'] and f['anchored']
        x['tier'] = ('DUAL_B_R' if x['B_inferable'] and x['R_inferable'] else
                     'B_ONLY' if x['B_inferable'] else
                     'R_ONLY' if x['R_inferable'] else
                     'SPATIAL_ONLY_NO_ANCHOR' if (f['B_feasible'] or f['R_feasible']) else
                     'ANCHOR_ONLY_NO_UNIT' if f['anchored'] else 'NO_EVIDENCE')
    n = len(rows11)
    cnt = collections.Counter(x['tier'] for x in rows11)

    def agg(rs):
        return {'n': len(rs), 'tier_counts': dict(collections.Counter(x['tier'] for x in rs)),
                'B_feasible': sum(1 for x in rs if x['B_feasible']),
                'R_feasible': sum(1 for x in rs if x['R_feasible']),
                'anchored': sum(1 for x in rs if x['anchored']),
                'B_inferable': sum(1 for x in rs if x['B_inferable']),
                'R_inferable': sum(1 for x in rs if x['R_inferable']),
                'dual': sum(1 for x in rs if x['B_inferable'] and x['R_inferable']),
                'B_only': sum(1 for x in rs if x['B_inferable'] and not x['R_inferable']),
                'R_only': sum(1 for x in rs if x['R_inferable'] and not x['B_inferable']),
                'no_arm_inferable': sum(1 for x in rs if not x['B_inferable'] and not x['R_inferable']),
                'spatial_no_anchor': sum(1 for x in rs if (x['B_feasible'] or x['R_feasible']) and not x['anchored']),
                'anchor_no_unit': sum(1 for x in rs if x['anchored'] and not x['B_feasible'] and not x['R_feasible']),
                'no_evidence': sum(1 for x in rs if not x['anchored'] and not x['B_feasible'] and not x['R_feasible'])}

    cw = agg(rows11)
    for k in ('pct_B_inferable', 'pct_R_inferable', 'pct_dual', 'pct_no_arm'):
        cw[k] = round(100.0 * cw[{'pct_B_inferable': 'B_inferable', 'pct_R_inferable': 'R_inferable',
                                  'pct_dual': 'dual', 'pct_no_arm': 'no_arm_inferable'}[k]] / cw['n'], 1)
    # 至少一臂可推断的村数（GPT 2026-12-03 建议的第三种分母）：503 = dual + B_only + R_only
    either = sum(1 for x in rows11 if x['B_inferable'] or x['R_inferable'])
    cw['n_either_arm_inferable'] = either
    cw['pct_R_of_either'] = round(100.0 * cw['R_inferable'] / either, 2) if either else None
    cw['pct_B_of_either'] = round(100.0 * cw['B_inferable'] / either, 2) if either else None
    cw['pct_Ronly_of_either'] = round(100.0 * cw['R_only'] / either, 2) if either else None
    cw['pct_Bonly_of_either'] = round(100.0 * cw['B_only'] / either, 2) if either else None
    cw['pct_dual_of_either'] = round(100.0 * cw['dual'] / either, 2) if either else None
    ly = [x for x in rows11 if x['county'] == '浏阳市']
    byc = {}
    for c in sorted({x['county'] for x in rows11}):
        byc[c] = agg([x for x in rows11 if x['county'] == c])

    out = {
        'scope': {'city': '长沙市', 'counties': sorted({x['county'] for x in rows11})},
        'R09': {'result': r09_res, 'rows': r09},
        'R10': {'result': r10_res, 'rows': r10},
        'R11': {'result': {'n_villages': n, 'tier_counts': dict(cnt), **cw,
                           'terminology_note': 'GPT 2026-12-03 裁决：本文档的「可推断 / inferable」仅指'
                                                '**输入条件满足**（input-eligible），不等于已生成边界，'
                                                '更不等于推断成功。只有在实际生成边界并通过独立质量验证后，'
                                                '才可使用结果性术语。',
                           'predicate_definitions': {
                               'B_feasible': '楼栋数≥3（楼栋Voronoi 空间单元候选可用）',
                               'R_feasible': '路网块数≥3（路网块面 空间单元候选可用）',
                               'anchored': '几何锚点数≥1',
                               'B_inferable': 'B_feasible AND anchored',
                               'R_inferable': 'R_feasible AND anchored'},
                           'denominator_note': '两臂为独立谓词，dual 村同时计入两臂分母'},
                'by_county': byc, 'liuyang': agg(ly), 'rows': rows11},
    }
    p = os.path.join(OUT, 'r11-citywide-unit-feasibility' + tag + '.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'written {p}')
    print(json.dumps({'citywide': cw, 'liuyang': agg(ly)}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
