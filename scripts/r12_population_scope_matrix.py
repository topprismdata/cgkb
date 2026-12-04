#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 研究总体与口径对账(GPT 勘误第 20 块 P0-5 / P0-6)。

GPT 独立评审要求:
- P0-5: 明确「研究总体」到底是 D03 现势乡镇行政村集合,还是 T02 历史集合;两者分母不同,
  必须分别给出,不得混用。
- P0-6: 给出口径对账矩阵(记录级 / 村级代码级 / (县,镇,名)组合级 / 实体级),
  并解释 T02 长沙域 1,229 = 村 864 + 社区 263 + 居委会 5 + 其他 97 的构成。

本脚本只读 T02 / D03 / R12 供给产物,输出:
  build-output/changsha-rural-preflight-r01/r12-population-scope-matrix-v1.json
"""
import csv
import gzip
import hashlib
import json
import os
from collections import Counter, defaultdict

import shapefile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-population-scope-matrix-v1.json')

T02_SHP = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
D03_VILL = os.path.join(ROOT, 'data/t01/raw/D03/villages.csv.gz')
D03_TOWN = os.path.join(ROOT, 'data/t01/raw/D03/townships.csv')
SUPPLY = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                      'r12-village-anchor-supply-citywide-v3.json')

# 长沙市 9 个区县市(县级)——T02 中 XJXZQMC 为区县市名, XZXZQMC 为乡镇名
CS_COUNTIES = ['芙蓉区', '天心区', '岳麓区', '开福区', '雨花区',
               '望城区', '长沙县', '浏阳市', '宁乡市']
CS_COUNTY_CODE6 = {'430102', '430103', '430104', '430105', '430111',
                   '430112', '430121', '430181', '430182'}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def classify(name):
    n = (name or '').strip()
    # 「居委会」比「社区」更具体，优先判定（例：「霞凝港社区居委会」计为居委会）
    if '居委会' in n:
        return '居委会'
    if '社区' in n:
        return '社区'
    if n.endswith('村'):
        return '村'
    return '其他'


def load_t02():
    r = shapefile.Reader(T02_SHP)
    fields = [x[0] for x in r.fields[1:]]
    rows = []
    for rec in r.records():
        d = dict(zip(fields, rec))
        d['_county'] = (d.get('XJXZQMC') or '').strip()
        d['_town'] = (d.get('XZXZQMC') or '').strip()
        d['_name'] = (d.get('CJDCQMC') or '').strip()
        d['_code'] = (d.get('CJDCQDM') or '').strip()
        d['_class'] = classify(d['_name'])
        rows.append(d)
    return rows


def main():
    t02_all = load_t02()
    t02_cs = [d for d in t02_all if d['_county'] in CS_COUNTIES]

    # ---------- T02 长沙域四分类 ----------
    four = Counter(d['_class'] for d in t02_cs)
    others = [d for d in t02_cs if d['_class'] == '其他']
    other_suffix = Counter()
    for d in others:
        n = d['_name']
        if not n:
            other_suffix['(空名)'] += 1
        elif n.endswith('区'):
            other_suffix['以"区"结尾'] += 1
        elif n.endswith('乡'):
            other_suffix['以"乡"结尾'] += 1
        elif n.endswith('镇'):
            other_suffix['以"镇"结尾'] += 1
        elif n.endswith('林场'):
            other_suffix['以"林场"结尾'] += 1
        elif n.endswith('管理处'):
            other_suffix['以"管理处"结尾'] += 1
        else:
            other_suffix['其他形态:' + n[-2:]] += 1
    other_examples = [{'name': d['_name'], 'town': d['_town'], 'county': d['_county']}
                      for d in others[:20]]

    vil = [d for d in t02_cs if d['_class'] == '村']
    t02_code_ct = Counter(d['_code'] for d in vil)
    t02_combo_ct = Counter((d['_county'], d['_town'], d['_name']) for d in vil)
    t02_dup_codes = {k: v for k, v in t02_code_ct.items() if v > 1}
    t02_dup_combos = {k: v for k, v in t02_combo_ct.items() if v > 1}

    # ---------- D03 现势 ----------
    town_name = {}
    with open(D03_TOWN, encoding='utf-8-sig') as f:
        for d in csv.DictReader(f):
            # villages.csv 的 town_code 为 9 位(如 430102011)，townships.csv 的
            # township_code 为 12 位(如 430102011000) → 用前 9 位做连接键
            town_name[d['township_code'][:9]] = d['township_name']
    d03_cs = []
    with gzip.open(D03_VILL, 'rt', encoding='utf-8-sig') as f:
        for d in csv.DictReader(f):
            if d['county_code'][:6] in CS_COUNTY_CODE6:
                d03_cs.append(d)
    d03_type = Counter(d['type'] for d in d03_cs)

    # ---------- R12 供给 646 的四口径矩阵 ----------
    sup = json.load(open(SUPPLY, encoding='utf-8'))
    rows = sup['village_supply']
    sup_code_ct = Counter(r['village_code'] for r in rows)
    sup_combo_ct = Counter((r['county_name'], r['town_name'], r['village_name']) for r in rows)
    sup_ent_ct = Counter(r['entity_id'] for r in rows)
    multipart = [{'village_code': r['village_code'], 'village_name': r['village_name'],
                  'town_name': r['town_name'], 'n_parts': r.get('n_parts'),
                  'part_idx': r.get('part_idx'),
                  'n_geom_anchor': r.get('n_anchor_geometrically_inside'),
                  'status_geom': r.get('status_geom')}
                 for r in rows if (r.get('n_parts') or 1) > 1]

    # ---------- 交叉：T02 历史村名 vs D03 现势行政村名(乡级范围内) ----------
    d03_admin = [d for d in d03_cs if d['type'] == '行政村']
    d03_comm = [d for d in d03_cs if d['type'] == '社区']
    d03_by_town = defaultdict(set)
    for d in d03_admin:
        t = town_name.get(d['town_code'], '')
        d03_by_town[t].add(d['village_name'])
    t02_by_town = defaultdict(set)
    for d in vil:
        t02_by_town[d['_town']].add(d['_name'])

    def town_key(n):
        n = (n or '').strip()
        for suf in ('街道', '镇', '乡'):
            if n.endswith(suf):
                return n[:-len(suf)]
        return n

    d03_norm = {town_key(k): v for k, v in d03_by_town.items()}
    t02_norm = {town_key(k): v for k, v in t02_by_town.items()}
    shared_towns = sorted(set(d03_norm) & set(t02_norm))

    only_t02 = {}
    only_d03 = {}
    for t in shared_towns:
        a = t02_norm[t] - d03_norm[t]
        b = d03_norm[t] - t02_norm[t]
        if a:
            only_t02[t] = sorted(a)
        if b:
            only_d03[t] = sorted(b)

    # --- crosswalk 候选映射（未裁决） ---
    crosswalk_pairs = []
    for t in sorted(set(only_t02) | set(only_d03)):
        for nm in only_t02.get(t, []):
            crosswalk_pairs.append({
                'source_entity': {'dataset': 'T02', 'town': t, 'name': nm},
                'target_entity': None,
                'relation': 'NO_MATCH',
                'evidence_ids': [],
                'adjudication_status': 'UNRESOLVED',
                'candidate_relations': ['ADMIN_VILLAGE_ABOLISHED', 'PARENT_CHANGED', 'CROSS_DATASET_COVERAGE'],
            })
        for nm in only_d03.get(t, []):
            crosswalk_pairs.append({
                'source_entity': None,
                'target_entity': {'dataset': 'D03', 'town': t, 'name': nm},
                'relation': 'NO_MATCH',
                'evidence_ids': [],
                'adjudication_status': 'UNRESOLVED',
                'candidate_relations': ['ADMIN_VILLAGE_CREATED', 'PARENT_CHANGED', 'CROSS_DATASET_COVERAGE'],
            })

    out = {
        'gate_id': 'R12-POPULATION-SCOPE-MATRIX',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_population_scope_matrix.py',
        'purpose': 'GPT P0-5 研究总体定义 + P0-6 口径对账矩阵（记录级/村级代码级/(县,镇,名)组合级/实体级）',
        'inputs': {
            't02_shapefile': os.path.relpath(T02_SHP, ROOT),
            't02_sha256': sha256(T02_SHP),
            'd03_villages': os.path.relpath(D03_VILL, ROOT),
            'd03_villages_sha256': sha256(D03_VILL),
            'd03_townships': os.path.relpath(D03_TOWN, ROOT),
            'd03_townships_sha256': sha256(D03_TOWN),
            'r12_supply_v3': os.path.relpath(SUPPLY, ROOT),
            'r12_supply_v3_sha256': sha256(SUPPLY),
        },
        't02_scope': {
            'scope_rule': "XJXZQMC ∈ 长沙市 9 区县市（芙蓉/天心/岳麓/开福/雨花/望城/长沙县/浏阳/宁乡）",
            'n_records_changsha': len(t02_cs),
            'n_records_all_hunan': len(t02_all),
            'four_class_counts': dict(four),
            'four_class_rule': '名称含"居委会"→居委会；否则含"社区"→社区；以"村"结尾→村；其余→其他',
            'other_breakdown_by_suffix': dict(other_suffix),
            'other_examples_first20': other_examples,
            'village_level': {
                'n_records': len(vil),
                'n_unique_village_codes': len(t02_code_ct),
                'n_unique_county_town_name_combos': len(t02_combo_ct),
                'n_duplicate_codes': len(t02_dup_codes),
                'duplicate_codes_detail': [{'village_code': k, 'n_records': v,
                                            'names': sorted({d['_name'] for d in vil if d['_code'] == k}),
                                            'towns': sorted({d['_town'] for d in vil if d['_code'] == k})}
                                           for k, v in sorted(t02_dup_codes.items())],
                'n_duplicate_combos': len(t02_dup_combos),
                'duplicate_combos_detail': [{'county': k[0], 'town': k[1], 'name': k[2], 'n_records': v}
                                            for k, v in sorted(t02_dup_combos.items())],
            },
            'note_on_1229': '1,229 = 村 %d + 社区 %d + 居委会 %d + 其他 %d（四类互斥，规则见 four_class_rule）'
                            % (four['村'], four['社区'], four['居委会'], four['其他']),
            'reconciliation_with_errata_19': (
                '勘误第 19 块写「1,229 = 961 村名 + 268 社区/居委会名」。实测：社区 263 + 居委会 5 = 268 与其一致，'
                '但「961」并非村名数，而是「村 864 + 其他 97」的合计 —— 其余 97 条是城区街道直属单位(33) 与'
                '国有农场/林场/水库/分场/渔场/院校/部队等非村级单位(64)。故村名实为 864，不是 961。'),
        },
        'd03_current_scope': {
            'scope_rule': "county_code 前 6 位 ∈ 长沙市 9 区县市代码（430102/430103/430104/430105/430111/430112/430121/430181/430182）",
            'n_village_rows': len(d03_cs),
            'type_counts': dict(d03_type),
            'n_administrative_villages': len(d03_admin),
            'n_communities': len(d03_comm),
            'n_townships_in_scope': len({d['town_code'] for d in d03_cs}),
        },
        'r12_supply_646_matrix': {
            'record_level_definition': ('P0-C 修正：**记录级 = T02 原始几何记录数 = 651**（不是 646）；'
                                        '646 是「唯一村级代码 / 唯一(县,镇,名)组合 / 唯一实体」三个口径的共同值'),
            'raw_geometry_records': sup['result'].get('n_geometry_records'),
            'record_level': sup['result'].get('n_geometry_records'),
            'village_code_level': len(sup_code_ct),
            'village_code_duplicates': {k: v for k, v in sup_code_ct.items() if v > 1},
            'county_town_name_combo_level': len(sup_combo_ct),
            'county_town_name_combo_duplicates': {str(k): v for k, v in sup_combo_ct.items() if v > 1},
            'entity_level_d03_entity': len(sup_ent_ct),
            'geometry_records': sup['result'].get('n_geometry_records'),
            'multipart_entities': len(multipart),
            'multipart_detail': multipart,
            'reading': ('原始几何记录 651；唯一村级代码 646；唯一(县,镇,名)组合 646；唯一实体 646。'
                        '651 与 646 的差 5 条来自 5 个同码多部件实体（各 2 部件）——'
                        '这些多出的记录统一称 MULTI_PART_GEOMETRY_RECORD（**不称"附属面/碎片"**：'
                        '尚未证明它们属同一多部件行政几何对象）。R12 队列一律用实体级（646）口径。'),
            'multipart_record_terminology': 'MULTI_PART_GEOMETRY_RECORD',
            'component_geometry_audit': (
                '部件级几何与锚点审计（指纹 / 面积 / 两两 IoU / 距离 / 覆盖度）见 '
                'r12-cohort-transition-ledger-v1.json :: multipart_entities_scan.entities'),
            'distance_method_note': ('部件间距离用等距圆柱缩放后平面距离，并以最近点对 haversine '
                                      '大圆距离交叉验证；T02 属性字段 DCMJ 是实体总面积，不可当部件面积用'),
        },
        'population_cross_check': {
            'n_shared_town_units': len(shared_towns),
            'town_name_normalization': '去街道/镇/乡后缀后匹配（如 青竹湖街道↔青竹湖镇）',
            't02_village_names_absent_from_d03_current_same_town': only_t02,
            'd03_current_admin_villages_absent_from_t02_same_town': only_d03,
            'total_t02_names_absent': sum(len(v) for v in only_t02.values()),
            'total_d03_names_absent': sum(len(v) for v in only_d03.values()),
            'interpretation': ('T02 是 2014–2015 年历史村面；D03 是 2025 年现势名录。二者差集'
                               '是「行政体制变更」信号，不能单凭缺席判定撤销；需逐个查调整公告。'),
        },
        'crosswalk_layer': {
            'purpose': '把 T02 与 D03 的双向差集转成可追溯的行政实体沿革映射（GPT 复审 §5.3 要求）',
            'relation_enum': ['SAME_ENTITY', 'POSSIBLE_RENAME', 'POSSIBLE_MERGER', 'POSSIBLE_SPLIT',
                               'PARENT_CHANGED', 'NO_MATCH', 'AMBIGUOUS'],
            'adjudication_status_default': 'UNRESOLVED',
            'note': ('本层只登记**未裁决的候选映射**，不得据此断言撤销/合并/更名。'
                     '差集是两个不同数据集之间的差异，不是"N 个撤销 + M 个新增"。'
                     '同名村可能因乡镇调整改变父级编码 → 必须区分 5 种解释：'
                     '撤销 / 合并 / 更名 / 父级变更 / 数据集覆盖差异。'),
            'pairs': crosswalk_pairs,
            'counts': {
                't02_only': sum(len(v) for v in only_t02.values()),
                'd03_only': sum(len(v) for v in only_d03.values()),
                'pairs_registered': len(crosswalk_pairs),
                'adjudicated': 0,
            },
        },
        'prohibitions': [
            '不改 T02 / D03 / 冻结基线 / λ',
            '不得把 D03 现势名录当作 T02 村面的真值或反过来',
            '不得把 T02 缺名直接写成「已撤销」',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('T02 长沙域 %d = %s' % (len(t02_cs), dict(four)))
    print('T02 村级记录 %d / 唯一代码 %d / 组合 %d / 重复代码 %d'
          % (len(vil), len(t02_code_ct), len(t02_combo_ct), len(t02_dup_codes)))
    print('D03 长沙 %d %s' % (len(d03_cs), dict(d03_type)))
    print('供给矩阵: 记录 %d / 代码 %d / 组合 %d / 实体 %d / 多部件 %d'
          % (len(rows), len(sup_code_ct), len(sup_combo_ct), len(sup_ent_ct), len(multipart)))
    print('交叉: 共同乡镇 %d；T02 有 D03 无 %d；D03 有 T02 无 %d'
          % (len(shared_towns), sum(len(v) for v in only_t02.values()),
             sum(len(v) for v in only_d03.values())))


if __name__ == '__main__':
    main()
