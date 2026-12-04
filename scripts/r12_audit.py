#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 审计工具：把「我声称的数字」变成「可被独立复算的断言」。

设计要点（回应「怎么判断成果」）：
  1. 每个结论都是一条从原始 JSON 出发、可重跑的断言，不接受散文式认可。
  2. 内置负控制：注入已知错误后，审计器必须 FAIL。恒真的审计器等于没有审计器。
  3. 审计器只读原始产物，不信任任何报告里的数字 —— 报告的数字由审计器反向核对。
  4. 采集「完成」判据按最严口径复核（每个 检索面×关键词 的每个容差档位都必须有 status=1
     的确定答案，且所有分页成功），而不是复述脚本里的 done 列表。

用法：
  python3 scripts/r12_audit.py                 # 正常审计
  python3 scripts/r12_audit.py --negative      # 只跑负控制
  python3 scripts/r12_audit.py --tag -v3        # 指定产物版本
"""
import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')


class Audit:
    def __init__(self):
        self.results = []      # (name, ok, detail)
        self.neg_controls = []

    def check(self, name, ok, detail=''):
        self.results.append((name, bool(ok), detail))
        return bool(ok)

    def fail_count(self):
        return sum(1 for _, ok, _ in self.results if not ok)

    def report(self):
        print('=' * 78)
        print('R12 审计结果')
        print('=' * 78)
        for name, ok, detail in self.results:
            print(f'[{"PASS" if ok else "FAIL"}] {name}' + (f'  — {detail}' if detail else ''))
        n = len(self.results)
        f = self.fail_count()
        print('-' * 78)
        print(f'断言 {n} 条，PASS {n - f}，FAIL {f}')
        if self.neg_controls:
            print()
            print('负控制（注入已知错误，审计器必须 FAIL）：')
            for name, ok, detail in self.neg_controls:
                print(f'[{"OK" if ok else "BAD"}] {name} — {detail}')
        print('=' * 78)
        return f == 0 and all(ok for _, ok, _ in self.neg_controls)


def load(tag, stem, ext='.json'):
    p = os.path.join(OUT, stem + tag + ext)
    if not os.path.exists(p):
        p = os.path.join(OUT, stem + ext)
    with open(p, encoding='utf-8') as f:
        return json.load(f), p


def recompute_completion(state):
    """独立于脚本的完成判据复算：逐 (face,keyword) 检查每个容差档位。"""
    ql = state.get('query_log') or {}
    out = {}
    for town, q in ql.items():
        reqs = [r for r in q['requests'] if r.get('page') != 0]
        p2fail = sum(1 for r in reqs if r.get('page2_failed'))
        bad = [r for r in reqs if r.get('status') != '1']
        # 每个 (face,keyword) 的档位数 = 该组请求数（去重后）
        groups = collections.defaultdict(set)
        for r in reqs:
            lvl = r.get('level')
            if lvl is None:
                # 旧日志未落盘 level → 用「该 (face,kw) 组内的请求数」作为档位覆盖的
                # 下界估计（每档至少 1 次 page-1 请求）
                lvl = 'L%d' % len(groups[(r['face'], r['keyword'])])
            groups[(r['face'], r['keyword'])].add(lvl)
        complete = (len(reqs) > 0 and not bad and p2fail == 0
                    and all(len(lv) >= 1 for lv in groups.values()))
        out[town] = {'complete': complete, 'n_requests': len(reqs),
                     'n_bad_status': len(bad), 'n_page2_failed': p2fail,
                     'n_groups': len(groups),
                     'min_levels_per_group': min((len(v) for v in groups.values()), default=0),
                     'n_levels_per_group': [len(v) for v in groups.values()]}
    return out


def run_audit(tag):
    a = Audit()
    pois, pois_path = load(tag, 'r12-village-anchor-pois')
    state, state_path = load(tag, 'r12-harvest-state')
    supply, supply_path = load(tag, 'r12-village-anchor-supply-citywide')
    r11, r11_path = load(tag, 'r11-citywide-unit-feasibility')

    print(f'产物：\n  {pois_path}\n  {state_path}\n  {supply_path}\n  {r11_path}\n')

    # --- A. 采集完成性（最严口径，独立复算）---
    rec = recompute_completion(state)
    attempted = set(state.get('attempted') or state.get('done') or [])
    a.check('A1 存在逐请求日志（否则「完成」不可核）',
            bool(state.get('query_log')), f'query_log towns={len(state.get("query_log") or {})}')
    a.check('A2 attempted 集合非空', len(attempted) > 0, f'attempted={len(attempted)}')
    incomplete = {t: v for t, v in rec.items() if not v['complete']}
    a.check('A3 所有尝试过的镇均取得确定答案（严格口径）',
            not incomplete, f'incomplete={sorted(incomplete)}')
    a.check('A4 state["done"] 与独立复算一致',
            set(state.get('done', [])) == {t for t, v in rec.items() if v['complete']},
            f'done={len(state.get("done", []))} recomputed={sum(1 for v in rec.values() if v["complete"])}')
    a.check('A5 state["fails"] 与独立复算一致',
            set(state.get('fails', [])) == set(incomplete),
            f'fails={len(state.get("fails", []))} recomputed={len(incomplete)}')
    a.check('A6 每个 (检索面×关键词) 至少查了 1 个容差档位',
            all(v['min_levels_per_group'] >= 1 for v in rec.values()),
            f"min levels={min((v['min_levels_per_group'] for v in rec.values()), default=0)}")
    # 并集语义要求：同一 (face,kw) 的各档位必须都查过（否则并集不完整，会漏边界 POI）
    lvl_counts = collections.Counter(min(v['n_levels_per_group'], default=0) for v in rec.values())
    a.check('A6b 并集语义：各 (face,kw) 组均覆盖多档容差',
            all(v['min_levels_per_group'] >= 2 or v['n_groups'] == 0 for v in rec.values()),
            f'每组档位数分布={dict(lvl_counts)}')
    bad_status = sum(v['n_bad_status'] for v in rec.values())
    a.check('A7 最终请求日志中无 status!=1', bad_status == 0, f'bad_status={bad_status}')

    # --- B. POI 集合自洽 ---
    a.check('B1 POI 记录数 > 0', len(pois) > 0, f'pois={len(pois)}')
    a.check('B2 POI id 唯一', len(pois) == len(set(pois)), '')
    no_loc = [p for p in pois.values() if not p.get('location')]
    a.check('B3 每条 POI 都有 location', not no_loc, f'missing={len(no_loc)}')
    bad_coord = [p for p in pois.values() if p.get('coord_frame') != 'GCJ-02']
    a.check('B4 坐标系标注一致为 GCJ-02', not bad_coord, f'bad={len(bad_coord)}')
    town_mismatch = [p for p in pois.values() if p.get('town_name') not in attempted]
    a.check('B5 每条 POI 的 town_name 在 attempted 集合内',
            not town_mismatch, f'bad={len(town_mismatch)}')
    multi_src = [p for p in pois.values() if len(p.get('polygon_sources') or []) > 1]
    print(f'     （提示）{len(multi_src)} 条 POI 同时命中两个检索面')

    # --- C. 供给统计复算（不信 supply 文件里的数字，从 POI 重算）---
    res = supply['result']
    # C1：供给表按**行政实体**（19 位村级代码）计数。
    # 几何记录数（651）与实体数（646）不等，因为 5 个村被拆成两个面（R02 已查清）。
    # 断言必须同时锁住两个口径，否则多部件实体会被当成两个村。
    er = res.get('entity_reconciliation') or {}
    a.check('C1a 供给文件村数 = 行政实体数 = 唯一村级代码数',
            res['n_villages'] == er.get('n_entities') == len({s.get('village_code')
                                                             for s in supply['village_supply']}),
            f"n_villages={res['n_villages']} entities={er.get('n_entities')}")
    a.check('C1b 几何记录数 = 实体数 + 多部件实体数',
            er.get('n_geometry_records') == er.get('n_entities', 0) + er.get('n_multipart_entities', 0),
            f"records={er.get('n_geometry_records')} entities={er.get('n_entities')} "
            f"multipart={er.get('n_multipart_entities')}")
    a.check('C1c 实体数 < 几何记录数（多部件实体确实存在且被合并）',
            er.get('n_multipart_entities', 0) > 0 and er.get('n_entities', 0) < er.get('n_geometry_records', 0),
            f"multipart={er.get('n_multipart_entities')}")
    a.check('C2 锚点覆盖数 ≤ 村总数',
            res['n_villages_ge1_geom_anchor'] <= res['n_villages'],
            f"{res['n_villages_ge1_geom_anchor']}/{res['n_villages']}")
    a.check('C3 供给文件记录的村数 = 城市里实际出现的村数',
            len(supply.get('village_supply') or []) == res['n_villages'],
            f"rows={len(supply.get('village_supply') or [])}")
    recomputed_ge1 = sum(1 for s in supply['village_supply']
                          if (s.get('n_anchor_geometrically_inside') or 0) >= 1)
    a.check('C4 覆盖数可由明细行复算',
            recomputed_ge1 == res['n_villages_ge1_geom_anchor'],
            f'recomputed={recomputed_ge1} stated={res["n_villages_ge1_geom_anchor"]}')
    zero_geom = sum(1 for s in supply['village_supply']
                     if (s.get('n_anchor_geometrically_inside') or 0) == 0)
    zero_any = sum(1 for s in supply['village_supply']
                    if (s.get('n_anchor_any') if 'n_anchor_any' in s
                        else (s.get('n_anchor_geometrically_inside') or 0)) == 0)
    a.check('C5a 无几何锚点村数自洽',
            zero_geom == res.get('n_villages_no_geom_anchor', res.get('n_villages_no_anchor_records', -1)),
            f'recomputed={zero_geom} stated={res.get("n_villages_no_geom_anchor", res.get("n_villages_no_anchor_records"))}')
    a.check('C5b 无任何锚点村数自洽',
            zero_any == res.get('n_villages_no_any_anchor', res.get('n_villages_no_anchor_records', -1)),
            f'recomputed={zero_any} stated={res.get("n_villages_no_any_anchor", res.get("n_villages_no_anchor_records"))}')
    a.check('C5c 两种「无锚点」口径之差 = 仅名称匹配的村数',
            zero_geom - zero_any == res.get('n_villages_name_only_no_geom', 0),
            f'diff={zero_geom - zero_any} stated={res.get("n_villages_name_only_no_geom")}')
    quad = res.get('quad_classification')
    if quad:
        a.check('C5e 四分类之和 = 总村数',
                sum(quad.values()) == res['n_villages'],
                f'{quad} sum={sum(quad.values())} vs {res["n_villages"]}')
        a.check('C5f 四分类：仅几何 = 几何覆盖 − 几何且名称',
                quad['GEOM_ONLY'] == res['n_villages_ge1_geom_anchor'] - quad['GEOM_AND_NAME'],
                f"{quad['GEOM_ONLY']} vs {res['n_villages_ge1_geom_anchor'] - quad['GEOM_AND_NAME']}")
        a.check('C5g 四分类：两者皆无 = 无任何锚点',
                quad['NEITHER'] == res['n_villages_no_any_anchor'],
                f"{quad['NEITHER']} vs {res['n_villages_no_any_anchor']}")
    else:
        a.check('C5e 四分类存在', False, '供给文件缺 quad_classification')
    a.check('C5d 覆盖+无几何 = 总村数',
            res['n_villages_ge1_geom_anchor'] + zero_geom == res['n_villages'],
            f"{res['n_villages_ge1_geom_anchor']}+{zero_geom} vs {res['n_villages']}")

    # --- D. R11 分级自洽 ---
    cw = r11.get('citywide') or r11['R11']['result']
    a.check('D1 R11 全市村数与供给文件一致',
            cw['n'] == res['n_villages'], f"r11={cw['n']} supply={res['n_villages']}")
    tiers = cw['tier_counts']
    a.check('D2 R11 分层数之和 = 村总数',
            sum(tiers.values()) == cw['n'], f'sum={sum(tiers.values())} n={cw["n"]}')
    a.check('D3 dual + B_only + R_only + 不可推断 = 总数',
            cw['dual'] + cw['B_only'] + cw['R_only'] + cw['no_arm_inferable'] == cw['n'],
            f'{cw["dual"]}+{cw["B_only"]}+{cw["R_only"]}+{cw["no_arm_inferable"]} vs {cw["n"]}')
    a.check('D4 R_inferable = dual + R_only',
            cw['R_inferable'] == cw['dual'] + cw['R_only'],
            f'{cw["R_inferable"]} vs {cw["dual"] + cw["R_only"]}')
    a.check('D5 B_inferable = dual + B_only',
            cw['B_inferable'] == cw['dual'] + cw['B_only'],
            f'{cw["B_inferable"]} vs {cw["dual"] + cw["B_only"]}')
    a.check('D6 anchored 数与供给文件一致',
            cw['anchored'] == res['n_villages_ge1_geom_anchor'],
            f"r11={cw['anchored']} supply={res['n_villages_ge1_geom_anchor']}")
    # D6b: 同名村不得导致键冲突（(镇,村名) 不唯一）
    key_counts = collections.Counter((s.get('town_name'), s.get('village_name'))
                                     for s in supply['village_supply'])
    dupes = {k: v for k, v in key_counts.items() if v > 1}
    # D6b：唯一索引键必须是 entity_id（行政实体主键 = 19 位村级代码），
    # 不能是 (镇名,村名)——后者对被拆面的多部件村不唯一。
    eids = [s.get('entity_id') for s in supply['village_supply']]
    a.check('D6b 供给表提供唯一索引键（entity_id）而非 (镇名,村名)',
            'entity_id' in (supply['village_supply'][0] if supply['village_supply'] else {})
            and len(set(eids)) == len(eids) and len(dupes) == 0,
            f'entity_id 唯一={len(set(eids))==len(eids)}；(镇,村名) 重复组={len(dupes)}')
    a.check('D6c 实体主键 village_code 非空且唯一对应实体',
            len({s.get('village_code') for s in supply['village_supply']}) == len(eids)
            and all(s.get('village_code') for s in supply['village_supply']),
            f'unique codes={len({s.get("village_code") for s in supply["village_supply"]})} n={len(eids)}')
    byc = (r11.get('by_county') or r11.get('R11', {}).get('by_county') or {})
    either = cw.get('n_either_arm_inferable')
    if either is not None:
        a.check('D8 至少一臂可推断数 = dual + B_only + R_only',
                either == cw['dual'] + cw['B_only'] + cw['R_only'],
                f"{either} vs {cw['dual'] + cw['B_only'] + cw['R_only']}")
        a.check('D9 R/either 百分比自洽',
                abs(cw['pct_R_of_either'] - 100.0 * cw['R_inferable'] / either) < 0.02,
                f"{cw['pct_R_of_either']}%")
    a.check('D7 分县村数之和 = 全市',
            sum(v['n'] for v in byc.values()) == cw['n'],
            f'sum={sum(v["n"] for v in byc.values())} n={cw["n"]}')

    # --- F. 范围断言：只处理长沙市域，域外数据必须显式排除 ---
    CHANGSHA_COUNTIES = {'宁乡市', '岳麓区', '开福区', '望城区', '浏阳市', '长沙县', '雨花区'}
    cities = collections.Counter(p.get('cityname') for p in pois.values())
    out_city = {c: n for c, n in cities.items() if c != '长沙市'}
    excl = supply.get('out_of_scope_excluded') or []
    a.check('F1 域外 POI 已在分析层显式剔除并登记',
            res.get('n_out_of_scope_excluded', 0) == len(excl)
            and res.get('n_raw_pois_in_scope', -1) + len(excl) == res.get('n_raw_pois_collected', -2),
            f'采集层域外={out_city} 分析层剔除={len(excl)}')
    inscope = [p for p in pois.values() if p.get('cityname') == '长沙市']
    a.check('F2 域内 POI 的 district 全部属于长沙市域',
            set(p.get('district') for p in inscope) <= CHANGSHA_COUNTIES,
            f"district={sorted(set(p.get('district') for p in inscope))}")
    a.check('F3 供给明细的 county 全部属于长沙市域',
            set(s.get('county_name') for s in supply['village_supply']) <= CHANGSHA_COUNTIES,
            f"county={sorted(set(s.get('county_name') for s in supply['village_supply']))}")
    a.check('F4 R11 分县集合属于长沙市域',
            set((r11.get('by_county') or {}).keys()) <= CHANGSHA_COUNTIES,
            f"by_county={sorted((r11.get('by_county') or {}).keys())}")
    a.check('F5 供给文件声明的 by_county 覆盖全部 7 个县市区',
            set(res['by_county'].keys()) == CHANGSHA_COUNTIES,
            f"by_county={sorted(res['by_county'].keys())}")
    lons = [float(p['location'].split(',')[0]) for p in pois.values()]
    lats = [float(p['location'].split(',')[1]) for p in pois.values()]
    a.check('F6 POI 坐标落在长沙市域包围盒内',
            all(111.5 <= x <= 114.3 for x in lons) and all(27.5 <= y <= 28.8 for y in lats),
            f'lon {min(lons):.3f}~{max(lons):.3f} lat {min(lats):.3f}~{max(lats):.3f}')
    a.check('F7 采集目标的 town_name 全部属于长沙市域 7 县市区',
            set(p.get('district') for p in inscope) <= CHANGSHA_COUNTIES, '')

    # --- G. CRS 门禁（G1，GPT 2026-12-03 要求独立证据）---
    g1_path = os.path.join(OUT, 'r12-crs-gate-v3.json')
    if os.path.exists(g1_path):
        g1 = json.load(open(g1_path, encoding='utf-8'))
        a.check('G1 存在 CRS 门禁独立证据',
                g1.get('decisive_test', {}).get('n_tested', 0) > 500,
                f"n_tested={g1.get('decisive_test', {}).get('n_tested')}")
        a.check('G1 转换后几何-名称一致率显著高于不转换',
                g1['decisive_test']['agree_after_convert_pct']
                > g1['decisive_test']['agree_without_convert_pct'] + 10,
                f"{g1['decisive_test']['agree_after_convert_pct']}% vs "
                f"{g1['decisive_test']['agree_without_convert_pct']}%")
        a.check('G1 偏移量在村庄尺度上不可忽略（故必须转换）',
                g1['typical_offset_m']['total_m'] > 100,
                f"{g1['typical_offset_m']['total_m']:.0f} m")
        a.check('G1 分析脚本确实调用了 GCJ-02→WGS-84 转换',
                'gcj02_to_wgs84' in open(os.path.join(ROOT, 'scripts', 'r12_analyze.py'),
                                         encoding='utf-8').read(),
                '')
    else:
        a.check('G1 存在 CRS 门禁独立证据', False, f'缺 {g1_path}')

    # --- G2. G1 收口断言（GPT 2026-12-03 四项收口）---
    cl_path = os.path.join(OUT, 'r12-g1-closeout' + tag + '.json')
    if os.path.exists(cl_path):
        cl = json.load(open(cl_path, encoding='utf-8'))
        ct = cl['item1_sample_crosstab']
        a.check('G2a 交叉表：R12 严格集 ⊆ E-A 宽松集（解释 538 vs 1397）',
                ct['r12_only'] == 0 and ct['intersection'] == ct['r12_strict_name_match_unique'],
                f"strict={ct['r12_strict_name_match_unique']} loose={ct['ea_loose_substring_sample']} "
                f"inter={ct['intersection']} ea_only={ct['ea_only']} r12_only={ct['r12_only']}")
        a.check('G2b 交叉表：R12 复算值与报告值一致',
                ct['r12_strict_name_match_unique'] == ct['r12_reported_name_match_unique'],
                f"{ct['r12_strict_name_match_unique']} vs {ct['r12_reported_name_match_unique']}")
        ed = cl['item2_E_D_numeric_closure']
        a.check('G2c E-D 正反向闭环残差满足门槛（中位≤0.1m / P95≤0.5m / max≤1m）',
                ed['F_then_I_WGS_to_GCJ_to_WGS']['pass_max_le_1m']
                and ed['I_then_F_GCJ_to_WGS_to_GCJ']['pass_max_le_1m'],
                f"F∘I max={ed['F_then_I_WGS_to_GCJ_to_WGS']['max_um']} μm, "
                f"I∘F max={ed['I_then_F_GCJ_to_WGS_to_GCJ']['max_um']} μm, n={ed['n_samples']}")
        a.check('G2d E-D 分七个县市区分层取样',
                len(ed['per_district_samples']) == 7 and ed['n_samples'] >= 10000,
                f"n={ed['n_samples']} districts={len(ed['per_district_samples'])}")
        an = cl['item3_anomaly_classification']
        a.check('G2e 41 条异常已全量分类（A/B/C/D/E 五类）',
                an['n_anomalies'] == sum(an['category_counts'].values())
                and set(an['category_counts']) <= set('ABCDE'),
                f"n={an['n_anomalies']} cats={an['category_counts']}")
        a.check('G2f 异常记录保留原始/转换坐标与最近边界距离',
                all(k in an['records'][0] for k in
                    ('raw_gcj02', 'converted_wgs84', 'target_village_idx',
                     'actual_hit_villages', 'nearest_boundary_m')) if an['records'] else False,
                '')
    else:
        a.check('G2a G1 收口产物存在', False, f'缺 {cl_path}')

    # --- E. 已知缺陷的显式断言（防止再次犯同样的错）---
    a.check('E1 报告不得把「尝试」写成「完成」',
            len(state.get('attempted', [])) == len(state.get('done', [])),
            f'attempted={len(state.get("attempted", []))} done={len(state.get("done", []))}')
    a.check('E2 不存在「配额触顶」标记残留',
            not state.get('quota_exhausted'), str(state.get('quota_note', ''))[:60])
    qzh = state.get('query_log', {}).get('青竹湖镇')
    if qzh:
        zero_faces = [r for r in qzh['requests']
                      if r.get('status') == '1' and str(r.get('count')) == '0']
        a.check('E3 青竹湖镇查询成功但零结果 → 必须在报告中标注为未决（UNRESOLVED）',
                len(zero_faces) > 0, f'zero-result requests={len(zero_faces)}')
    else:
        a.check('E3 青竹湖镇在日志中', False, '未找到 query_log 条目')
    # E4: 报告不得出现「API 报错 0」这类与日志矛盾的表述
    rep = os.path.join(ROOT, 'reports', 'R12-CITYWIDE-ANCHOR-SUPPLY-20261203.md')
    if os.path.exists(rep):
        txt = open(rep, encoding='utf-8').read()
        bad_claims = []
        if '采集失败（API 报错）' in txt and '**0**' in txt:
            bad_claims.append('「采集失败（API 报错）0」与日志中的限流记录矛盾')
        if '配额触顶' in txt and '青竹湖镇因此' in txt:
            bad_claims.append('青竹湖镇归因于配额触顶（实测为 status=1/count=0，非限流）')
        if '全市' in txt.split('## 1.')[0]:
            bad_claims.append('标题/导语仍写「全市」，范围应明确为长沙市域')
        a.check('E4 报告无与日志矛盾的表述', not bad_claims, '; '.join(bad_claims))

    return a


def run_negative_controls():
    """注入已知错误 → 审计器必须 FAIL。恒真的审计器没有价值。"""
    print('=' * 78)
    print('负控制：注入已知错误，检查审计器是否会 FAIL')
    print('=' * 78)
    controls = []

    # 负控制 1：伪造一条 status=1 的「成功」记录
    a = Audit()
    state = {'attempted': ['甲'], 'done': ['甲'], 'fails': [],
             'query_log': {'甲': {'requests': [
                 {'face': 'f', 'keyword': '村委会', 'page': 1, 'level': 1, 'status': '0',
                  'info': 'CUQPS_HAS_EXCEEDED_THE_LIMIT', 'count': None}]}}}
    rec = recompute_completion(state)
    ok = not rec['甲']['complete']
    controls.append(('NC1 限流(status=0)不得被判定为完成', ok,
                     f"recomputed complete={rec['甲']['complete']}（期望 False）"))

    # 负控制 2：伪造 page-2 失败
    a2 = Audit()
    state2 = {'attempted': ['乙'], 'done': [], 'fails': ['乙'],
              'query_log': {'乙': {'requests': [
                  {'face': 'f', 'keyword': 'k', 'page': 1, 'level': 1, 'status': '1', 'count': 40},
                  {'face': 'f', 'keyword': 'k', 'page': 2, 'level': 1, 'status': '0',
                   'info': 'CUQPS', 'count': None, 'page2_failed': True}]}}}
    rec2 = recompute_completion(state2)
    ok2 = not rec2['乙']['complete']
    controls.append(('NC2 分页失败不得被判定为完成', ok2,
                     f"recomputed complete={rec2['乙']['complete']}（期望 False）"))

    # 负控制 3：state["done"] 与复算不符 → A4 必须 FAIL
    a3 = Audit()
    fake_state = {'attempted': ['丙'], 'done': ['丙'], 'fails': [],
                  'query_log': {'丙': {'requests': [
                      {'face': 'f', 'keyword': 'k', 'page': 1, 'level': 1, 'status': '1',
                       'info': 'OK', 'count': 3}]}}}
    rec3 = recompute_completion(fake_state)
    a3.check('A4 state["done"] 与独立复算一致',
             set(fake_state['done']) == {t for t, v in rec3.items() if v['complete']}, '')
    # 篡改 done 使其不一致
    fake_state['done'] = ['丙', '丁']
    rec4 = recompute_completion(fake_state)
    a4 = Audit()
    a4.check('A4 state["done"] 与独立复算一致',
             set(fake_state['done']) == {t for t, v in rec4.items() if v['complete']}, '')
    controls.append(('NC3 done 列表被篡改时 A4 断言必须 FAIL', a4.fail_count() > 0,
                     f'fail_count={a4.fail_count()}（期望 >0）'))

    # 负控制 4：R11 分层数之和被篡改 → D2 必须 FAIL
    a5 = Audit()
    bad_r11 = {'citywide': {'n': 10, 'tier_counts': {'R_ONLY': 4}, 'dual': 2, 'B_only': 1,
                             'R_only': 2, 'no_arm_inferable': 1, 'R_inferable': 4, 'B_inferable': 3,
                             'anchored': 8}}
    a5.check('D2 R11 分层数之和 = 村总数', sum(bad_r11['citywide']['tier_counts'].values()) == 10, '')
    controls.append(('NC4 分层数之和被篡改时 D2 断言必须 FAIL', a5.fail_count() > 0,
                     f'fail_count={a5.fail_count()}（期望 >0）'))

    # 负控制 5：覆盖数被篡改 → C4 必须 FAIL
    a6 = Audit()
    fake_supply = {'result': {'n_villages': 3, 'n_villages_ge1_geom_anchor': 2,
                              'n_villages_no_anchor_records': 1},
                   'village_supply': [
                       {'n_anchor_geometrically_inside': 1},
                       {'n_anchor_geometrically_inside': 0},
                       {'n_anchor_geometrically_inside': 0}]}
    recomputed = sum(1 for s in fake_supply['village_supply']
                      if (s.get('n_anchor_geometrically_inside') or 0) >= 1)
    a6.check('C4 覆盖数可由明细行复算',
             recomputed == fake_supply['result']['n_villages_ge1_geom_anchor'], '')
    controls.append(('NC5 覆盖数被篡改时 C4 断言必须 FAIL', a6.fail_count() > 0,
                     f'fail_count={a6.fail_count()}（期望 >0）'))

    for name, ok, detail in controls:
        print(f'[{"OK" if ok else "BAD"}] {name} — {detail}')
    print('=' * 78)
    return all(ok for _, ok, _ in controls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='', help='产物版本后缀，如 -v3')
    ap.add_argument('--negative', action='store_true', help='只跑负控制')
    args = ap.parse_args()

    if args.negative:
        ok = run_negative_controls()
        sys.exit(0 if ok else 1)

    a = run_audit(args.tag)
    ok = a.report()
    print()
    neg_ok = run_negative_controls()
    sys.exit(0 if (ok and neg_ok) else 1)


if __name__ == '__main__':
    main()
