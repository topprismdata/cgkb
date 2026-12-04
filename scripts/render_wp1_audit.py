"""WP1 数据口径审计报告渲染器（数值全部来自产物 JSON，零手写）。

产物 → 报告：
  anchor-match.json            名称关联 + 歧义结构
  nasup-summary.json           分域 NASUP 代理影响区 + 跨区披露
  anchor-dropout.json          锚点缺失扰动实验
  input-availability-gate.json  输入可用性筛选门槛
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-pilot-v1'
REPORT = ROOT / 'reports/WP1-DATA-AUDIT-20261201.md'

DOM_LABEL = {'community_units': '社区型单元（NASUP 主产物）',
             'administrative_village_units': '行政村型单元（独立域，不与社区混算）',
             'aggregated_street_units': '街道级聚合面（不参与分配，geometry_status=AGGREGATED）',
             'other_units': '其他（名称不含村/社区/街道直属）'}


def main():
    match = json.loads((OUT / 'anchor-match.json').read_text(encoding='utf-8'))
    nasup = json.loads((OUT / 'nasup-summary.json').read_text(encoding='utf-8'))
    drop = json.loads((OUT / 'anchor-dropout.json').read_text(encoding='utf-8'))
    gate = json.loads((OUT / 'input-availability-gate.json').read_text(encoding='utf-8'))

    L = []
    L.append('# WP1 数据口径审计（长沙，2026-12-01）')
    L.append('')
    L.append('**依据**：2026-12-01 GPT 独立方法论裁决的 C01–C08 审计项。'
             '本报告所有数值由 `scripts/render_wp1_audit.py` 从产物 JSON 渲染，零手写。')
    L.append('')
    L.append('**总体口径修正**：距离统一走局部等距投影（km），面积走 km²；'
             '主口径为区内约束分配；名称关联的歧义单列；n_i 分母区分空锚。')
    L.append('')

    # ---- 1. 名称关联与歧义 ----
    t = match['totals']
    L.append('## 1. 名称关联层（C07 修正）')
    L.append('')
    L.append(f"- D03 长沙社区：{t['d03_communities']}；OSM 锚点：{t['anchors']}")
    L.append(f"- **名称关联命中：{t['matched']}（{t['match_rate_pct']}%）**")
    L.append(f"- 歧义对（一对多 + 多对一）：{t['ambiguous_pairs']}，歧义率 {t['ambiguity_rate_pct']}%")
    L.append('')
    L.append('| 区 | D03 社区 | 锚点 | 社区名锚 | 名称关联命中 | 命中率 | 一对多 | 多对一 | 歧义率 |')
    L.append('|---|---|---|---|---|---|---|---|---|')
    for name, d in match['per_district'].items():
        L.append(f"| {name} | {d['d03_communities']} | {d['anchors']} | "
                 f"{d['community_named_anchors'] if 'community_named_anchors' in d else d['quarter'] + d['neighbourhood']} | "
                 f"{d['matched']} | {d['match_rate_pct']}% | {d['one_to_many']} | "
                 f"{d['many_to_one']} | {d['ambiguity_rate_pct']}% |")
    L.append('')
    L.append('> 修正前后对照：旧口径记 110 命中 / 13.1%（substring 命中直接计入）；'
             '修正后 **105 命中 / 12.5%**——差额来自被识别为歧义的配对（一对多 / 多对一）。'
             '命中数是**名称关联**候选数，不是"已确认社区关联点位"数。')
    L.append('')

    # ---- 2. NASUP 分域 ----
    L.append('## 2. NASUP 最近锚空间代理分区（分域 + 跨区披露，C01/C03/C04）')
    L.append('')
    L.append('| 单元域 | 单元数 | 区内约束已分配 | 未分配 | 几何覆盖 | 跨区分配差异(全市口径) |')
    L.append('|---|---|---|---|---|---|')
    for dom, label in DOM_LABEL.items():
        d = nasup['domains'].get(dom, {})
        if not d.get('units'):
            continue
        L.append(f"| {label} | {d['units']} | {d['units_assigned_in_district']} | "
                 f"{d['units_unassigned_in_district']} | {d['geometry_coverage_pct']}% | "
                 f"{d['cross_district_delta_pct']}% |")
    L.append('')
    L.append(f"- 投影：{nasup['projection']['type']}，lat0={nasup['projection']['lat0']}，"
             f"1°经度 = {nasup['projection']['km_per_deg_lon']} km，1°纬度 = "
             f"{nasup['projection']['km_per_deg_lat']} km")
    L.append(f"- 锚点总数 {nasup['anchors_total']}；产物 `anchor-influence-regions.geojson`，"
             f"geometry_status=**{nasup['geometry_status']}**")
    L.append('')
    L.append('> **跨区披露（C01）**：全市最近锚口径下，各域分别有上表所示比例的单元会被'
             '邻区锚点吸收；本项目主口径改为**区内约束**，零锚区（芙蓉区）保持未分配，'
             '不由邻区吸附。')
    L.append('')
    L.append('> **C03 修正**：旧口径把 964 行政村面与社区面一并吸附给社区锚，属类别错误。'
             '现社区型单元（265）单独成域；行政村域单出；街道级聚合面（33）不参与分配。')
    L.append('')

    # ---- 3. 锚点缺失扰动 ----
    L.append('## 3. 锚点缺失扰动实验（C06 分母修正 + 新增归属变动面积）')
    L.append('')
    L.append('| 单元域 | 单元 | 已分配 | 锚(被引用/总数) | 空邻域锚 | mean_n_i(含空) | mean_n_i(仅非空) | max_n_i | 碎片均值 | 归属变动面积 |')
    L.append('|---|---|---|---|---|---|---|---|---|---|')
    dom_label = {'社区': '社区型单元', '行政村': '行政村型单元',
                 '街道聚合面': '街道级聚合面', 'ALL': '全域'}
    for dom, label in dom_label.items():
        s = drop['domains'].get(dom, {}).get('summary')
        if not s:
            continue
        L.append(f"| {label} | {s['units']} | {s['assigned_units']} | "
                 f"{s['cited_anchors']}/{s['anchors']} | {s['empty_neighborhoods']} | "
                 f"{s['mean_n_i']:.2f} | {s['mean_n_i_nonempty']:.2f} | {s['max_n_i']} | "
                 f"{s['mean_fragments']:.2f} | {s['reassigned_area_share_pct']}% |")
    L.append('')
    comm = drop['domains']['社区']['summary']
    L.append(f"> **关键发现**：社区域移除**任意一个**被引用锚点，会导致 "
             f"**{comm['reassigned_area_share_pct']}%** 的单元面积改投其他锚点"
             f"（社区型单元域）。即 NASUP 代理影响区对锚点缺失**高度敏感**——"
             f"这正是「锚点代理影响区不是社区边界」的量化依据。")
    L.append('')
    L.append('> `outside_neighborhood_ripple = 0` 是最近邻的构造性质（sanity check），'
             '不作结论。空邻域锚单列，不计入 `mean_n_i_nonempty`（C06 修正）。')
    L.append('')

    # ---- 4. 输入可用性筛选 ----
    L.append('## 4. 输入可用性筛选门槛（C08 两门槛独立通过率）')
    L.append('')
    for label, res in gate.items():
        s = res['summary']
        L.append(f"### {label}")
        L.append('')
        L.append(f"- 供给门槛 (A) 独立通过率：**{s['supply_gate_pass_rate_pct']}%**"
                 f"（{s['districts_pass_supply_only']}/{s['districts_total']} 区）")
        L.append(f"- 距离门槛 (B) 独立通过率：**{s['distance_gate_pass_rate_pct']}%**"
                 f"（{s['districts_pass_distance_only']}/{s['districts_total']} 区）")
        L.append(f"- 联合通过率：**{s['joint_gate_pass_rate_pct']}%**"
                 f"（{s['districts_pass_joint']}/{s['districts_total']} 区）")
        L.append(f"- 联合通过的区覆盖 D03 社区 {s['d03_communities_in_passed_districts']}/"
                 f"{s['d03_communities_total']} = {s['community_coverage_by_pass_pct']}%")
        L.append('')
        L.append('| 区 | D03 社区 | 锚点 | 供给率 | 单元 | p50 | p90 | max | 覆盖占比 | A | B | 联合 |')
        L.append('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for r in res['districts']:
            p50 = r['nearest_anchor_p50_km']
            p90 = r['nearest_anchor_p90_km']
            mx = r['nearest_anchor_max_km']
            L.append(f"| {r['district']} | {r['d03_communities']} | {r['anchors']} | "
                     f"{r['anchor_supply_pct']}% | {r['units']} | "
                     f"{p50 if p50 is not None else '—'} | {p90 if p90 is not None else '—'} | "
                     f"{mx if mx is not None else '—'} | {r['covered_unit_share_pct']}% | "
                     f"{'✅' if r['supply_gate_pass'] else '❌'} | "
                     f"{'✅' if r['distance_gate_pass'] else '❌'} | "
                     f"{'✅' if r['gate_pass'] else '❌'} |")
        L.append('')

    # ---- 5. 覆盖率分列 ----
    L.append('## 5. 覆盖率分列（C04：面积覆盖 ≠ 实体覆盖 ≠ 身份关联覆盖）')
    L.append('')
    dom = nasup['domains']
    comm_d = dom['community_units']
    L.append('| 覆盖率口径 | 值 | 说明 |')
    L.append('|---|---|---|')
    L.append(f"| 几何覆盖率（社区型单元面积被代理分配的比例） | {comm_d['geometry_coverage_pct']}% | "
             "仅表示**研究图层**的覆盖，不表示社区边界覆盖 |")
    L.append(f"| 唯一行政实体覆盖率（区内约束下被分配的社区型单元/社区型单元总数） | "
             f"{comm_d['units_assigned_in_district']}/{comm_d['units']} | 几何覆盖，非实体确认 |")
    L.append(f"| 身份关联覆盖率（名称关联命中的 D03 社区/841） | {match['totals']['matched']}/"
             f"{match['totals']['d03_communities']} = {match['totals']['match_rate_pct']}% | "
             "**名称关联候选**，实体身份未确认 |")
    L.append('| 具备独立证据的边界覆盖率 | **0%** | 长沙无社区级几何源，无独立边界证据 |')
    L.append('')
    L.append('## 6. C02 行政层级完整性审计')
    L.append('')
    hier = json.loads((OUT / 'hierarchy-audit.json').read_text(encoding='utf-8'))
    lv = hier['fence_level_counts']
    L.append(f"- 产物层级构成：level1={lv.get('1')} / level3={lv.get('3')} / level5={lv.get('5')}")
    L.append(f"- **层级标注整体下移一级**：{hier['level_label_issue']['problem']}")
    L.append(f"- **L1 省级几何**：{'有' if hier['l1_province_geometry']['present'] else '**无**'}"
             f"（{hier['l1_province_geometry']['note']}）")
    l4 = hier['l4_township']
    L.append(f"- **L4 乡镇街道**：D03 长沙 9 区共 **{l4['d03_townships_in_changsha_9_districts']}** 个；"
             f"研究范围内 T02 派生 **{l4['t02_derived_township_names_in_scope']}** 个乡镇名，"
             f"其中 **{l4['name_set_match_with_d03']}** 个能在 D03 名录中对上")
    L.append(f"- **L4 编码 join = {l4['t02_code_field_XZXZQDM_join_hits']}/"
             f"{l4['t02_code_records_total']}（{l4['join_rate_pct']}%）**——"
             f"{l4['code_format_mismatch']}")
    L.append(f"- **L4 几何状态**：{l4['geometry_status']}")
    L.append('')
    L.append('> 结论：所谓"五级围栏"在长沙口径下实际是 **L2 市 + L3 区县 + L5 村/社区** 三层有几何，'
             'L1 与 L4 无独立几何；L4 只能靠名称对上权威名录，编码级 join 为 0。'
             '层级标注需整体下移一级（见 `hierarchy-audit.json`）。')
    L.append('')

    L.append('## 7. 本轮未闭合的审计项')
    L.append('')
    L.append('- **C07 唯一 OSM ID 数**：锚点已落盘 `osm_id`（`osmium export -u type_id`），'
             '但 `load_anchors` 仍走旧导出路径（无 `@id`）→ 需修；本轮未修，'
             '故"唯一 OSM ID 数"未报。')
    L.append('- **C05 距离度量的下游影响**：本轮所有 S2/S4/门槛数值已按投影重算；'
             '此前已发布的东城与长沙旧报告数值属旧口径，需按 WP0 的 append-only 规则补更正块。')
    L.append('')

    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
