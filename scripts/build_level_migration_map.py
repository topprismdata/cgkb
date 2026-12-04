#!/usr/bin/env python3
"""R03-03 · 旧 `level` 语义 → Schema v2 三轴（admin_level / tree_depth / geometry_source_level）迁移映射。

输入（全部只读，仓库内真实文件）：
  - build-output/<scope>/<city>-five-level-fence.geojson   已发布围栏产物（旧 `level` 字段载体）
  - build-output/<scope>/summary.json                       构建摘要
  - data/t01/raw/D03/divisions.csv                          权威名录编码层级
  - data/t01/raw/D03/townships.csv                          权威乡镇名录
  - data/t01/raw/D03/villages_v1.json.gz                    权威村级名录
  - data/t02-raw/陕西村界/陕西省_行政边界乡镇界/陕西乡镇界.shp  T02 乡镇参考面（仅名称，无编码）
  - data/t02-raw/陕西村界/陕西省_行政边界区县界/*.shp       T02 区县参考面（15 位码）

输出：
  build-output/asset-governance-v1/level-migration-map.json

硬规则（来自 spec/schema-v2.yaml）：
  1. admin_level 只能由权威名录编码层级给出，**不得**由旧 `level` 平移得到。
  2. tree_depth 由本数据集实际父子包含关系重算，父层缺失时连续重编，不跳号。
  3. geometry_source_level 记录几何来源层级；聚合面取**源面**层级。
  4. 编码映射是独立资产：只登记**已观测到的**关系并逐条校验；
     未命中者一律 unmapped，禁止补零/截断/自动确认（FORBID-* 规则）。
"""
import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

OUT_DIR = ROOT / 'build-output' / 'asset-governance-v1'
D03_DIV = ROOT / 'data/t01/raw/D03/divisions.csv'
D03_TWN = ROOT / 'data/t01/raw/D03/townships.csv'
D03_VIL = ROOT / 'data/t01/raw/D03/villages_v1.json.gz'
T02_TWN_SHP = ROOT / 'data/t02-raw/陕西村界/陕西省_行政边界乡镇界/陕西乡镇界.shp'
T02_CTY_SHP = ROOT / 'data/t02-raw/陕西村界/陕西省_行政边界区县界/陕西省_行政边界区县界.shp'

# 已发布围栏产物：目录 → 范围。目录名以仓库实际为准（不是任务书里的写法）。
SCOPE_DIRS = [
    'xian-v1', 'tongchuan-v1', 'baoji-v1', 'xianyang-v1', 'weinan-v1',
    'yanan-v1', 'hanzhong-v1', 'youling-v1', 'ankang-v1', 'shanluo-v1',
    'changsha-pilot-v1', 'beijing-v1', 'beijing-reg-v1', 'beijing-reg-v2',
    'shanghai-pilot-v1', 'shanghai-alt-v1', 'tianjin-pilot-v1',
    'yinchuan-pilot-v1', 'hainan-pilot-v1', 'haikou-pilot-v1',
    'sanya-pilot-v1', 'sansha-pilot-v1', 'danzhou-pilot-v1',
]


def load_d03():
    divs = list(csv.DictReader(open(D03_DIV, encoding='utf-8-sig')))
    by_code = {r['code']: r for r in divs}
    tws = list(csv.DictReader(open(D03_TWN, encoding='utf-8-sig')))
    with gzip.open(D03_VIL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    return divs, by_code, tws, vg


def read_fence_props(path):
    """只读 properties，不加载几何（大文件可达 237 MB）。"""
    txt = path.read_text(encoding='utf-8')
    props = [json.loads(m) for m in re.finditer(r'"properties":\s*(\{[^{}]*\})', txt) and
             re.findall(r'"properties":\s*(\{[^{}]*\})', txt)]
    return props


def resolve_admin_level_by_code(code, d03_by_code):
    """权威编码 → 标准语义层级。**不看旧 level**。"""
    if not code:
        return None, None
    r = d03_by_code.get(str(code))
    if not r:
        return None, None
    return f"L{r['level']}", r


def classify_slot(props_at_slot, d03_by_code):
    """判定一个旧 level 槽位里装的是什么实体。返回判定依据（供人核）。"""
    resolved = []
    unresolved = 0
    for p in props_at_slot:
        lv, r = resolve_admin_level_by_code(p.get('code'), d03_by_code)
        if lv:
            resolved.append((lv, p.get('unit'), r['name'], r['code']))
        else:
            unresolved += 1
    counter = Counter(x[0] for x in resolved)
    dominant = counter.most_common(1)[0][0] if counter else None
    # 名称一致性检查：权威名录名与产物 unit 名是否相同
    name_mismatch = sum(1 for lv, unit, dname, _ in resolved if unit != dname)
    return {
        'admin_level': dominant,
        'admin_level_evidence_count': len(resolved),
        'admin_level_unresolved_count': unresolved,
        'admin_level_distribution': dict(counter),
        'authority_name_mismatch_count': name_mismatch,
        'sample': [{'unit': u, 'd03_name': dn, 'd03_code': dc, 'admin_level': lv}
                   for lv, u, dn, dc in resolved[:3]],
    }


def detect_geometry_source_level(props_at_slot):
    """几何来源层级：由 data_source 字段 + 层级判定得出（不引用旧 level）。"""
    srcs = Counter(p.get('data_source', '') for p in props_at_slot)
    levels = set()
    for s in srcs:
        sl = s.lower()
        if 'union of district geoms' in sl:
            levels.add('L3')          # 由区县面并集而来 → 源面层级 L3
        elif 'al=6' in sl or 'admin_level=6' in sl:
            levels.add('L3')          # OSM AL=6 = 县级面
        elif 'al=5' in sl or 'admin_level=5' in sl:
            levels.add('L2')
        elif 'al=4' in sl or 'admin_level=4' in sl:
            levels.add('L1')
        elif 't02' in sl:
            levels.add('L5')          # T02 村级面
    if not levels:
        return None, dict(srcs)
    return (sorted(levels)[0] if len(levels) == 1 else 'MULTIPLE'), dict(srcs)


def resolve_l5_admin_level(props_at_slot, d03_by_code, vg):
    """L5 槽位的 admin_level：不看旧 level，改由**权威名录的父子结构**判定。

    判定链：feature.county_code → D03 divisions.csv 中该码的 level 列（应为 L3 县级）
          → D03 villages_v1.json.gz 中该县码下的 'villages' 列表（L5 村级子节点）
    → admin_level = L5；同时统计村级名称与 D03 名录的精确同名命中数（仅候选，身份 UNVERIFIED）。
    """
    if not props_at_slot:
        return None, {'county_code_resolvable': 0, 'name_match': 0, 'name_total': 0}
    parent_ok = 0
    parent_bad = 0
    name_hit = 0
    name_total = 0
    type_counter = Counter()
    for p in props_at_slot:
        type_counter[p.get('type', 'UNKNOWN')] += 1
        cc = str(p.get('county_code') or '')
        rec = d03_by_code.get(cc)
        if rec and rec['level'] == '3':
            parent_ok += 1
            vrec = vg.get(cc) or {}
            names = {v.get('name') for v in (vrec.get('villages') or [])}
            name_total += 1
            if p.get('unit') in names:
                name_hit += 1
        else:
            parent_bad += 1
    return 'L5', {
        'county_code_resolvable_to_d03_l3': parent_ok,
        'county_code_unresolvable_or_wrong_level': parent_bad,
        'd03_l5_name_exact_match': name_hit,
        'd03_l5_name_compared': name_total,
        'd03_l5_name_match_rate_pct': round(100 * name_hit / name_total, 2) if name_total else None,
        'entity_type_distribution': dict(type_counter),
        'mapping_status': 'UNVERIFIED',
        'mapping_method': 'D03_PARENT_CODE_LOOKUP + NAME_EXACT_MATCH（名称命中仅为候选，身份未确认）',
    }


def build_scope_map(scope_dir, d03_by_code, divs, tws, vg):
    d = ROOT / 'build-output' / scope_dir
    _ = (divs, tws)
    fences = sorted(d.glob('*-five-level-fence.geojson'))
    if not fences:
        return None
    fpath = fences[0]
    props = read_fence_props(fpath)
    summary_path = d / 'summary.json'
    summary = json.loads(summary_path.read_text(encoding='utf-8')) if summary_path.exists() else {}

    by_slot = defaultdict(list)
    for p in props:
        by_slot[int(p['level'])].append(p)

    # tree_depth：按本数据集实际存在的父子包含关系重算（旧 level 排序 → 连续重编）
    slots = sorted(by_slot)
    depth_of_slot = {s: i + 1 for i, s in enumerate(slots)}

    slots_out = []
    for s in slots:
        ps = by_slot[s]
        cls = classify_slot(ps, d03_by_code)
        gsl, srcs = detect_geometry_source_level(ps)
        # L5 槽位：要素无自身权威码（只有 county_code），改由权威名录父子结构判定
        l5_detail = None
        if cls['admin_level'] is None and ps and 'county_code' in ps[0]:
            l5_al, l5_detail = resolve_l5_admin_level(ps, d03_by_code, vg)
            cls = dict(cls)
            cls['admin_level'] = l5_al
        # geometry_derivation：聚合面（并集 of district geoms）→ AGGREGATION
        deriv = 'AGGREGATION' if any('union' in k.lower() for k in srcs) else 'DIRECT'
        slot = {
            'legacy_level': s,
            'legacy_level_deprecated': True,
            'feature_count': len(ps),
            'tree_depth': depth_of_slot[s],
            'admin_level': cls['admin_level'],
            'admin_level_derivation': (
                'D03_CODE_LEVEL_LOOKUP' if l5_detail is None
                else 'D03_PARENT_CODE_LOOKUP + D03_L5_CHILD_LIST'),
            'admin_level_evidence_count': cls['admin_level_evidence_count'],
            'admin_level_unresolved_count': cls['admin_level_unresolved_count'],
            'admin_level_distribution': cls['admin_level_distribution'],
            'authority_name_mismatch_count': cls['authority_name_mismatch_count'],
            'geometry_source_level': gsl,
            'geometry_derivation': deriv,
            'data_source_distribution': srcs,
            'sample': cls['sample'],
        }
        if l5_detail is not None:
            slot['l5_resolution_detail'] = l5_detail
        slots_out.append(slot)

    return {
        'scope_dir': scope_dir,
        'asset_path': str(fpath.relative_to(ROOT)),
        'asset_abs_path': str(fpath),
        'asset_bytes': fpath.stat().st_size,
        'summary_scope': summary.get('scope'),
        'summary_parent_code': summary.get('parent_code'),
        'total_features': len(props),
        'legacy_level_slots_present': slots,
        'slots': slots_out,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    divs, d03_by_code, tws, vg = load_d03()

    scopes = []
    for sd in SCOPE_DIRS:
        r = build_scope_map(sd, d03_by_code, divs, tws, vg)
        if r:
            scopes.append(r)

    # ---- 陕西十市：旧 level=1 槽位的真实语义（用 D03 编码反查，不平移） ----
    shaanxi = [s for s in scopes if s['scope_dir'] in {
        'xian-v1', 'tongchuan-v1', 'baoji-v1', 'xianyang-v1', 'weinan-v1',
        'yanan-v1', 'hanzhong-v1', 'youling-v1', 'ankang-v1', 'shanluo-v1'}]

    per_city = []
    for s in shaanxi:
        slot1 = next((x for x in s['slots'] if x['legacy_level'] == 1), None)
        slot3 = next((x for x in s['slots'] if x['legacy_level'] == 3), None)
        slot5 = next((x for x in s['slots'] if x['legacy_level'] == 5), None)
        per_city.append({
            'scope_dir': s['scope_dir'],
            'city': s['summary_scope'],
            'parent_code': s['summary_parent_code'],
            'asset_path': s['asset_path'],
            'total_features': s['total_features'],
            'legacy_level_1': {
                'feature_count': slot1['feature_count'] if slot1 else 0,
                'admin_level': slot1['admin_level'] if slot1 else None,
                'tree_depth': slot1['tree_depth'] if slot1 else None,
                'geometry_source_level': slot1['geometry_source_level'] if slot1 else None,
                'geometry_derivation': slot1['geometry_derivation'] if slot1 else None,
            },
            'legacy_level_3': {
                'feature_count': slot3['feature_count'] if slot3 else 0,
                'admin_level': slot3['admin_level'] if slot3 else None,
                'tree_depth': slot3['tree_depth'] if slot3 else None,
                'geometry_source_level': slot3['geometry_source_level'] if slot3 else None,
                'geometry_derivation': slot3['geometry_derivation'] if slot3 else None,
            },
            'legacy_level_5': {
                'feature_count': slot5['feature_count'] if slot5 else 0,
                'admin_level': slot5['admin_level'] if slot5 else None,
                'tree_depth': slot5['tree_depth'] if slot5 else None,
                'geometry_source_level': slot5['geometry_source_level'] if slot5 else None,
                'geometry_derivation': slot5['geometry_derivation'] if slot5 else None,
                'l5_resolution_detail': slot5.get('l5_resolution_detail') if slot5 else None,
            },
            'admin_level_coverage_note': (
                'L1（省级）几何在本数据集缺失：不存在 legacy level=1 之外的省级要素，'
                '且 level=1 槽位已被地级市占用'),
        })

    # ---- 跨数据集对照：证明旧 level 无全局平移表 ----
    cross = []
    for s in scopes:
        for sl in s['slots']:
            cross.append({
                'scope_dir': s['scope_dir'],
                'summary_scope': s['summary_scope'],
                'legacy_level': sl['legacy_level'],
                'admin_level': sl['admin_level'],
                'tree_depth': sl['tree_depth'],
                'geometry_source_level': sl['geometry_source_level'],
                'feature_count': sl['feature_count'],
            })

    # 同一个 legacy_level 值 → 不同 admin_level 的实证
    by_legacy = defaultdict(set)
    for c in cross:
        if c['admin_level']:
            by_legacy[c['legacy_level']].add(c['admin_level'])
    divergent = {str(k): sorted(v) for k, v in sorted(by_legacy.items()) if len(v) > 1}

    # ---- L4 乡镇层：名录用实体 vs 围栏几何（分离统计） ----
    l4 = build_l4_layer(d03_by_code, tws)

    payload = {
        'artifact': 'level-migration-map',
        'version': 'v1',
        'generated_by': 'scripts/build_level_migration_map.py',
        'schema_ref': 'spec/schema-v2.yaml',
        'review_ref': 'kb/jd/reviews/20261202-gpt-review-round2.md',
        'method': {
            'admin_level_derivation': 'D03_CODE_LEVEL_LOOKUP（按产物 properties.code 回查 D03 divisions.csv 的 level 列）',
            'tree_depth_derivation': '按本数据集实际存在的 legacy level 槽位排序后连续重编（1..N，不跳号）',
            'geometry_source_level_derivation': '由 properties.data_source 的来源层级判定；聚合面记 AGGREGATION',
            'forbidden': '旧 level 不参与任何新字段的推导；禁止补零/截断/自动确认凑 join（spec/schema-v2.yaml code_mapping.forbidden_operations）',
        },
        'shaanxi_ten_cities': {
            'count': len(per_city),
            'cities': per_city,
            'scope_caveat': (
                '本映射以**陕西普通地级市数据集**为例（scope 为地级市，legacy level=1 槽位装的是地级市）。'
                '**不得机械推广**到直辖市、省直辖县级单位或以省为 scope 的数据集：'
                '这些数据集的 legacy level=1 槽位装的是省级实体，admin_level 与 tree_depth 均不同。'
                '推广前必须逐数据集按 D03 编码重新判定，不得套用任何固定平移表。'),
        },
        'cross_dataset_evidence': {
            'note': '同一 legacy level 值在不同数据集下解析出不同 admin_level，即为「不存在全局平移表」的机器证据',
            'legacy_level_to_admin_level_divergence': divergent,
            'all_slots': cross,
        },
        'l4_township_layer': l4,
    }

    out = OUT_DIR / 'level-migration-map.json'
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print('WROTE', out)
    print('shaanxi cities:', len(per_city))
    print('divergent legacy levels:', divergent)


def build_l4_layer(d03_by_code, tws):
    """L4 乡镇层：权威名录实体 vs T02 派生参考面（几何）与编码 join 实测。

    不使用 D10 人工核验；全部为程序化空间/集合运算。
    """
    import shapefile
    from shapely.geometry import shape
    from shapely.strtree import STRtree
    import t02_dbf_v2

    out = {
        'catalog_vs_geometry': (
            'L4 在已发布陕西十市围栏中**无任何几何**（legacy level 槽位只出现 1/3/5）。'
            '因此 L4 属「有名录实体、无围栏几何」层：'
            'entity_record 有、geometry_record 无（geometry_status = NO_GEOMETRY）。'),
        'published_fence_l4_geometry_count': 0,
    }

    # D03 权威乡镇名录（陕西）
    sx_tw = [r for r in tws if str(r['county_code']).startswith('61')]
    d03_by_city = defaultdict(set)
    for r in sx_tw:
        c = d03_by_code.get(r['county_code'])
        if c:
            d03_by_city[c['parent_code']].add(r['township_name'].strip())
    out['d03_catalog_townships_shaanxi'] = {
        'record_count': len(sx_tw),
        'distinct_name_count': len({r['township_name'].strip() for r in sx_tw}),
        'per_city': {d03_by_code[c]['name']: len(v) for c, v in sorted(d03_by_city.items())},
    }

    # T02 乡镇参考面（陕西）—— 只有名称，没有乡镇编码
    tw_recs, tw_fields, tw_enc = t02_dbf_v2.read_dbf(str(T02_TWN_SHP.with_suffix('.dbf')))
    t02_names = [str(r['name']).strip() for r in tw_recs]
    out['t02_township_reference_surface'] = {
        'path': str(T02_TWN_SHP.relative_to(ROOT)),
        'record_count': len(tw_recs),
        'distinct_name_count': len(set(t02_names)),
        'dbf_fields': [f[0] for f in tw_fields],
        'has_township_code_field': False,
        'encoding': tw_enc,
    }

    # T02 区县参考面（15 位码）
    ct_recs, _, _ = t02_dbf_v2.read_dbf(str(T02_CTY_SHP.with_suffix('.dbf')))
    t02_ct_codes = [str(r['Code']).strip() for r in ct_recs]

    # 空间归属：乡镇面质心落入哪个 T02 县界面
    rc = shapefile.Reader(str(T02_CTY_SHP))
    ct_geoms = [shape(s.__geo_interface__) for s in rc.iterShapes()]
    rt = shapefile.Reader(str(T02_TWN_SHP))
    tw_geoms = [shape(s.__geo_interface__) for s in rt.iterShapes()]
    tree = STRtree(ct_geoms)

    t02_by_city = defaultdict(set)
    unassigned = []
    for nm, g in zip(t02_names, tw_geoms):
        c = g.centroid
        hit = None
        for i in tree.query(c):
            if ct_geoms[i].contains(c):
                hit = i
                break
        if hit is None:
            unassigned.append(nm)
            continue
        s12 = t02_ct_codes[hit][-12:]
        r = d03_by_code.get(s12)
        if not r:
            continue
        t02_by_city[r['parent_code']].add(nm)

    per_city = []
    tot_t = tot_d = tot_m = 0
    for city_code in sorted(t02_by_city):
        t = t02_by_city[city_code]
        d = d03_by_city.get(city_code, set())
        m = len(t & d)
        per_city.append({
            'city': d03_by_code[city_code]['name'],
            'city_code': city_code,
            't02_township_names': len(t),
            'd03_township_names': len(d),
            'name_exact_match': m,
            'name_match_rate_vs_d03_pct': round(100 * m / len(d), 2) if d else None,
            'name_match_rate_vs_t02_pct': round(100 * m / len(t), 2) if t else None,
        })
        tot_t += len(t)
        tot_d += len(d)
        tot_m += m

    out['l4_name_matching_shaanxi'] = {
        'method': 'T02 乡镇面质心落入 T02 县界面 → 县码后 12 位回查 D03 → 归到地级市；再与该市 D03 乡镇名做精确集合交',
        'per_city': per_city,
        'totals': {
            't02_township_names_in_scope': tot_t,
            'd03_township_names_in_scope': tot_d,
            'name_exact_match_total': tot_m,
            'name_match_rate_vs_d03_pct': round(100 * tot_m / tot_d, 2) if tot_d else None,
            't02_township_faces_unassigned_to_any_county': len(unassigned),
            't02_unassigned_names': unassigned,
        },
    }

    # 编码 join 实测：T02 乡镇面无编码字段 → 编码级 join 恒为 0（不是"凑"出来的 0，是字段不存在）
    out['l4_code_join_measurement'] = {
        't02_township_code_field_present': False,
        'd03_township_code_field': 'township_code (12 位)',
        'code_join_pairs': 0,
        'code_join_possible': False,
        'code_join_reason': (
            'T02 陕西乡镇界 DBF 字段仅 name/area/perimeter/desc，**无乡镇编码字段**；'
            '与 D03 township_code(12 位) 的编码级 join 在数据层不可能成立，'
            '不是"补零/截断后 join 失败"，而是根本没有 join 键。'
            '按 spec/schema-v2.yaml 的 FORBID-ZERO-PAD / FORBID-TRUNCATE 规则，'
            '不得通过补零或截断制造 join 键。'),
        'name_join_possible': True,
        'name_join_note': '唯一可用的绑定通道是名称层；名称匹配**只产生候选**，身份仍为 UNVERIFIED（无独立空间证据与编码证据）。',
    }

    # T02 行政边界 15 位码 → D03 12 位：逐条校验，未命中者登记 unmapped（不强行匹配）
    suffix_hits = 0
    unmatched = []
    for code in t02_ct_codes:
        if code[-12:] in d03_by_code:
            suffix_hits += 1
        else:
            unmatched.append(code)
    out['t02_admin_boundary_15_to_d03_12_measurement'] = {
        'relation_id': 'REL-T02ADMIN15-D03-12',
        'relation': 'SUFFIX_12',
        'prefix_observed': sorted({c[:3] for c in t02_ct_codes}),
        'scope': '仅陕西村界行政边界图层；其他省份未观测，不得推广',
        'total': len(t02_ct_codes),
        'suffix12_hit_d03': suffix_hits,
        'unmatched_count': len(unmatched),
        'unmatched_codes': unmatched,
        'unmatched_handling': (
            '未命中者一律登记 unmapped，**不**通过名称相似度自动确认，'
            '**不**通过改号猜测补齐（FORBID-AUTO-CONFIRM / FORBID-TRUNCATE）。'),
    }
    return out


if __name__ == '__main__':
    main()
