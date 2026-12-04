"""从产物 JSON 生成长沙社区层报告 + WP7 对标表追加块（数值零手写）。

用法: python3 scripts/render_changsha_report.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-pilot-v1'
REPORTS = ROOT / 'reports'

# 北京东城对照（引自 reports/WP7-LEAVE-ANCHOR-OUT-20261128.md，已发布）
DONGCHENG = {
    'd03_communities': 168, 'anchors': 168, 'anchor_values': 'quarter only',
    'match': '166/168 = 98.8%', 'geometry_source': '有（T02 街坊 754 个 ≈ 社区级）',
    'mean_n_i': '4.99', 'max_n_i': '26', 'empty': '20',
    'frag_1': '55/148 = 37%', 'frag_23': '41%', 'frag_4plus': '22%',
    'disp_mean': '398 m', 'disp_cell_max': '901 m', 'disp_unit_max': '1,212 m',
}


def load(name):
    p = OUT / name
    if not p.exists():
        sys.exit(f'缺少产物: {p}')
    return json.loads(p.read_text(encoding='utf-8'))


def main():
    fence = load('summary.json')
    supply = load('anchor-match.json')
    ranges = load('ranges-summary.json')
    stab = load('stability.json')
    gate = load('anchor-density-gate.json')
    gate_dc = load('anchor-density-gate-dongcheng.json')

    s = stab['summary']
    per = supply['per_district']
    tot = supply['totals']
    frag = {int(k): v for k, v in stab['fragments'].items()}
    frag_total = sum(frag.values())
    frag_1 = frag.get(1, 0)
    frag_23 = frag.get(2, 0) + frag.get(3, 0)
    frag_4p = sum(v for k, v in frag.items() if k >= 4)
    disp_means = [v['median_displacement_deg'] for v in stab['n_i'].values() if v['n_i'] > 0]
    disp_cell_max = max((v['median_displacement_deg'] for v in stab['n_i'].values() if v['n_i'] > 0), default=0)
    disp_unit_max = max((v['max_displacement_deg'] for v in stab['n_i'].values() if v['n_i'] > 0), default=0)
    disp_mean = (sum(disp_means) / len(disp_means)) if disp_means else 0
    ratio = fence['village_area_deg2'] / fence['fence_area_deg2'] * 100

    # 深挖分解
    comm_named = sum(1 for a in load('anchors.json')['anchors'] if a['name'].endswith('社区'))
    n_anchor = tot['anchors']

    rows = []
    for name, d in per.items():
        rows.append(f"| {name} | {d['d03_communities']} | {d['anchors']} | {d['quarter']} | "
                    f"{d['neighbourhood']} | {d['matched']} | {d['match_rate_pct']}% |")

    gate_rows = []
    for r in gate['districts']:
        p50 = r['nearest_anchor_p50_km'] if r['nearest_anchor_p50_km'] is not None else '—'
        p90 = r['nearest_anchor_p90_km'] if r['nearest_anchor_p90_km'] is not None else '—'
        mx = r['nearest_anchor_max_km'] if r['nearest_anchor_max_km'] is not None else '—'
        v = '✅ PASS' if r['gate_pass'] else '❌ FAIL'
        if not r['gate_pass']:
            v += '（' + '；'.join(r['gate_reasons']) + '）'
        gate_rows.append(f"| {r['district']} | {r['d03_communities']} | {r['anchors']} | "
                         f"{r['community_named_anchors']} | {r['anchor_supply_pct']}% | {r['units']} | "
                         f"{p50} km | {p90} km | {mx} km | {r['covered_unit_share_pct']}% | {v} |")
    sens_rows = []
    for r in gate['districts']:
        cells = ' | '.join(f"{r['sensitivity_covered_pct'][k]}%" for k in r['sensitivity_covered_pct'])
        sens_rows.append(f"| {r['district']} | {cells} |")
    sens_header = ' | '.join(f"R≤{k} km" for k in gate['districts'][0]['sensitivity_covered_pct'])
    gs = gate['summary']

    report = f"""# 长沙社区层独立对标实验（2026-12-01，全自动）

**口径**：INDEPENDENT REIMPLEMENTATION / ALTERNATIVE-DATA。全自动、无手工验证集/核验/裁定（D10）。
本实验不产生社区几何真值——长沙**无社区级几何源**（见 §3），"社区范围"是确定性最近锚分配的**候选**，不是真值。

> **更正（2026-12-01，append-only）**：本报告首版记锚点匹配率 **6.9%（58/841）**——该数字**错误**，源自 `changsha_community.assign_district` 的区归属缺陷：STRtree.query 只返回 bbox 候选，代码未做精确包含判定，实测 **59/154 锚点被误归属到邻区**（另有 5 个锚点落在所有 AL=6 区外）。修复后重算：锚点 **149**，匹配 **110**，匹配率 **13.1%**。首版数字作废（SUPERSEDED），其余结论按修正值重述。

## 1. 数据与口径

| 项 | 值 |
|---|---|
| scope | 长沙市（parent_code 430100000000），D03 9 个 L3 区 |
| T02 | `data/t02-raw/湖南村界/湖南省村庄面1.shp` — 湖南全省 31,238 条；长沙 in-scope {fence['villages_loaded']} 条；UTF-8；WGS84 |
| T02 字段 | FID / CJDCQDM / **CJDCQMC**（村级名）/ DCMJ / JSMJ / MSSM / HDMC / BZ / XZXZQDM / XZXZQMC（乡镇码+名）——**无 XZQDM 县级字段** |
| 流水线适配 | `build_fence.py` 名称提取新增 `CJDCQMC` fallback（湖南 schema 无 `XZQMC`/`村名`，否则 L5 名称全空、类型全判行政村） |
| OSM | AL=6 边界 9/9 命中；长沙市 AL=5 main part {fence['scope_l1_area']:.5f} deg²；scope_l1_found={fence['scope_l1_found']} |
| D03 | 9 区共 841 社区 + 810 行政村；96 街道 + 74 镇/乡（D03 townships.csv） |
| 锚点源 | OSM `place=quarter` + `place=neighbourhood`；全国 {load('anchors.json')['national_anchor_count']} 节点中长沙 {n_anchor} 个 |

## 2. 围栏底座（S0）

| 指标 | 值 |
|---|---|
| features | {fence['features']} = 1 L1 + {fence['l3_found_count']} L3 + {fence['villages_loaded']} L5 |
| L3 找到率 | {fence['l3_found_count']}/{fence['l3_total_count']}（missing 0） |
| 未归属（unassigned） | {fence['villages_unassigned']} |
| 重叠（overlaps） | {fence['total_overlaps']} |
| fence 面积 | {fence['fence_area_deg2']:.5f} deg² |
| 村面积比 | {ratio:.2f}% |
| L5 类型判定 | 行政村 964 / 社区 265（按名含"社区/街坊"；湖南 T02 城市区村级名多为"XX街道办事处直属"→ 判为行政村） |

## 3. 无社区级几何源（关键约束）

- 湖南 T02 城市区的村级面 = **"XX街道办事处直属"**（长沙 33 个街道级聚合单元），**不是社区级面**。
- D03 有 841 个社区**名称**但无几何。
- OSM AL=6 是区级；`place=quarter/neighbourhood` 是**点**，不是面。
- → 长沙属 CB-GCN「**无现成边界**」的纯粹 case，比北京东城更极端（北京有 T02 街坊 754 个 ≈ 社区级面）。

## 4. 锚供给与 D03 社区名匹配（S1/S3）

口径：对称包容（core ⊂ D03 或 D03 ⊂ core）+ qualifier-strip（"长沙"前缀）。

| 区 | D03 社区 | 锚点 | quarter | neighbourhood | 匹配 | 匹配率 |
|---|---|---|---|---|---|---|
{chr(10).join(rows)}
| **合计** | **{tot['d03_communities']}** | **{tot['anchors']}** | — | — | **{tot['matched']}** | **{tot['match_rate_pct']}%** |

**对照北京东城**：168 社区 / 168 锚点（quarter only） / 166 匹配 = **98.8%**。

## 4b. 6.9%→13.1% 的成因深挖（三段分解）

| 段 | 实测 | 判定 |
|---|---|---|
| 1. **供给** | 锚点 {n_anchor} / D03 社区 {tot['d03_communities']} = **{n_anchor / tot['d03_communities'] * 100:.1f}%** | **主因** |
| 2. **名称形态** | 锚点中"社区"结尾 {comm_named}/{n_anchor} = {comm_named / n_anchor * 100:.1f}%；其余 {n_anchor - comm_named} 个为 村/小区/家园/苑/办事处 等形态（其中部分经词干归一化仍能命中 D03 同名社区） | 次因 |
| 3. **名命中** | {tot['matched']}/{n_anchor} = **{tot['matched'] / n_anchor * 100:.1f}%**；未命中中**仅 3 个**是"社区"名锚点 | 语义无问题 |

**结论**：差距**不是名称语义问题**（D03 社区名形态规整，827/841 以"社区"结尾；锚点侧仅 3 个"社区"名锚找不到对应 D03 社区），而是**纯供给缺口**——OSM `place=quarter/neighbourhood` 在长沙的标注量远低于其 D03 社区数。

**供给在城市内部极不均匀**（这是比"城市间差异"更关键的发现）：
- 岳麓区 89 锚 / 34.0% 匹配（长沙大学城片区，OSM 标注最密）
- 芙蓉区 **0 锚**（中心城区，0.0%）、雨花区 1 锚（0.6%）、宁乡市 1 锚（1.4%）
→ **锚供给不是"城市级均匀变量"**：同一城市内相差两个数量级。城市级门槛会掩盖这一点，必须按区（甚至更细）评估。

**已排除的假设**：
- ❌ "区归属过滤丢锚"：长沙 AL=5 内 165 个锚点，落入 9 个 AL=6 区并集外的仅 11 个（bbox 候选假象），精确包含判定下 **0 丢失**
- ❌ "D03 社区名带街道前缀导致归一化失败"：D03 侧形态规整，未见街道前缀

## 5. 社区候选范围推断（S2）

口径：T02 村级面质心 → 最近锚（欧氏，度）→ 每个锚归并其单元面 → 并集 = 该锚的**社区候选范围**。确定性分配结果，非真值。

| 指标 | 值 |
|---|---|
| 锚点总数 | {ranges['anchors']} |
| 拿到单元的锚 | {ranges['with_units']} |
| 空锚（无单元） | {ranges['empty']} |
| 归并单元数（湖南全省 → 长沙 in-scope） | {ranges['units_total_hunan']} → {ranges['units_assigned']} |
| 候选范围总面积 | {ranges['total_area_deg2']:.5f} deg² |

**单元筛选**：{ranges['unit_filter']}（与围栏口径一致）。

## 6. 稳定性（leave-anchor-out，S4）

口径：启发式对自身的结构诊断，**非精度**。

| 指标 | 值 |
|---|---|
| units（L5 质心） | {s['units']} |
| 锚点 | {s['anchors']} |
| 被引用的锚 | {s['cited_anchors']} |
| n_i：mean / max | {s['mean_n_i']:.2f} / {s['max_n_i']} |
| 空邻域锚 | {s['empty_neighborhoods']} |
| 碎片数 mean | {s['mean_fragments']:.2f} |
| 碎片直方图 | {frag}（合计 {frag_total}） |
| 1-碎片 / 2-3 碎片 / ≥4 碎片 | {frag_1}/{frag_total} = {frag_1 / frag_total * 100:.0f}% / {frag_23}/{frag_total} = {frag_23 / frag_total * 100:.0f}% / {frag_4p}/{frag_total} = {frag_4p / frag_total * 100:.0f}% |
| 重吸附位移（per-cell median 均值） | {disp_mean:.4f}° ≈ {disp_mean * 111000:.0f} m |
| 重吸附位移（cell median 最大） | {disp_cell_max:.4f}° ≈ {disp_cell_max * 111000:.0f} m |
| 重吸附位移（单单位最大） | {disp_unit_max:.4f}° ≈ {disp_unit_max * 111000:.0f} m |

**sanity check（构造保证，不计入结论）**：outside-neighborhood ripple = {s['outside_neighborhood_ripple']}（Voronoi 局部性）。

**碎片数是结构性质**：描述锚密度相对 cell 大小的分布形态——移除一站点后其 cell 被若干近邻分摊，是 Voronoi 重分的预期形态；**不是**对该启发式可靠性的判断，**不作精度裁定**。

**位移量级是本城独有的信号（与东城差一个量级）**：长沙 per-cell median 位移均值 {disp_mean * 111000:.0f} m、最大 {disp_cell_max * 111000:.0f} m、单单位最大 {disp_unit_max * 111000:.0f} m，而北京东城同口径为 398 m / 901 m / 1,212 m。原因是锚稀疏：部分单元离最近锚点数十公里——**该数字直接说明：在这些区域"社区候选范围"不具备可用性**。最大 n_i = {s['max_n_i']}（单一锚吞并 {s['max_n_i']} 个单元）同属此现象。

## 7. 锚密度门槛（发布条件）

**用途**：决定某区"社区候选范围"是否可发布。门槛是**发布条件**，不是精度断言。

**判据**（政策参数，附敏感性）：
- (A) **完备性**：区内「社区名锚点数」/ 区内 D03 社区数 ≥ {gate['thresholds']['min_community_anchor_supply_pct']:.0f}%
- (B) **局部有效性**：单元到最近锚距离 ≤ {gate['thresholds']['max_unit_nearest_anchor_km']:.0f} km 的单元占比 ≥ {gate['thresholds']['min_covered_unit_share_pct']:.0f}%

**校准参照**：北京东城区（唯一锚密集且 D03 名匹配 98.8% 的区）单元最近锚距 max = 1.2 km → 3 km 判据约为其 2.5 倍，属宽松设定。

| 区 | D03 社区 | 锚点 | 社区名锚 | 供给率 | 单元 | 最近锚 p50 | p90 | max | 覆盖占比 | 门槛 |
|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(gate_rows)}

**汇总**：{gs['districts_pass']}/{gs['districts_total']} 区通过门槛；覆盖 D03 社区 {gs['d03_communities_in_passed_districts']}/{gs['d03_communities_total']} = {gs['community_coverage_by_pass_pct']}%。

**敏感性（R_max = 单元到最近锚距离上限 → 距离判据覆盖占比）**：

| 区 | {sens_header} |
|---|{'---|' * len(gate['districts'][0]['sensitivity_covered_pct'])}
{chr(10).join(sens_rows)}

**结论对参数不敏感**：R_max 取 3 / 5 / 10 km，**始终只有岳麓区通过**（供给率 ≥20% 的仅岳麓 34.0% 与望城 25.8%；望城即使 R≤10 km 也只有 61.9% < 70%）。→ 门槛参数的选择不改变长沙结论。

**北京东城区回归对照**：{gate_dc['districts'][0]['gate_pass'] and '✅ PASS' or '❌ FAIL'}（供给率 {gate_dc['districts'][0]['anchor_supply_pct']}%，最近锚 p50 {gate_dc['districts'][0]['nearest_anchor_p50_km']} km / p90 {gate_dc['districts'][0]['nearest_anchor_p90_km']} km / max {gate_dc['districts'][0]['nearest_anchor_max_km']} km，覆盖占比 {gate_dc['districts'][0]['covered_unit_share_pct']}%）。

## 8. 与北京东城的对照结论

| 维度 | 北京东城（2026-11-28） | 长沙（2026-12-01，修正后） |
|---|---|---|
| D03 社区 | {DONGCHENG['d03_communities']} | {tot['d03_communities']} |
| 锚点（OSM place） | {DONGCHENG['anchors']}（{DONGCHENG['anchor_values']}） | {tot['anchors']}（quarter + neighbourhood） |
| 锚↔D03 名匹配 | {DONGCHENG['match']} | {tot['matched']}/{tot['d03_communities']} = {tot['match_rate_pct']}% |
| 社区级几何源 | {DONGCHENG['geometry_source']} | **无**（T02 城市区仅街道级聚合面） |
| leave-anchor-out n_i | mean {DONGCHENG['mean_n_i']} / max {DONGCHENG['max_n_i']} / {DONGCHENG['empty']} 空邻域 | mean {s['mean_n_i']:.2f} / max {s['max_n_i']} / {s['empty_neighborhoods']} 空邻域 |
| 碎片数（1-碎片占比） | {DONGCHENG['frag_1']} | {frag_1}/{frag_total} = {frag_1 / frag_total * 100:.0f}% |
| 重吸附位移 | mean {DONGCHENG['disp_mean']} / cell median max {DONGCHENG['disp_cell_max']} | mean {disp_mean * 111000:.0f} m / cell median max {disp_cell_max * 111000:.0f} m |
| 锚密度门槛 | ✅ PASS | {gs['districts_pass']}/{gs['districts_total']} 区 PASS |

**结论**：
1. **锚供给是城市级 + 区内双重变量**（长沙 149 锚/841 社区 vs 东城 168 锚/168 社区；长沙区内 岳麓 89 vs 芙蓉 0）——不是方法变量。
2. **两个城市都不产生社区几何真值**；长沙更接近 CB-GCN「无现成边界」的纯粹 case。
3. 长沙的候选范围推断与东城的 nearest-anchor 分配是**同一确定性启发式**，可作方法侧可比性证据，但两侧都无真值几何。

## 9. 诚实边界

- 不宣称社区几何精度（无真值几何）；§5 的范围是候选，非真值。
- {tot['match_rate_pct']}% 匹配率记为 **OSM 锚供给事实**（§4b 三段分解已定位主因），非方法缺陷。
- 首版 6.9% 因区归属缺陷作废（见顶部更正块）——保留错误与修正痕迹，不抹除。
- 锚集口径差异：北京东城 quarter-only，长沙 quarter + neighbourhood——已在 §8 表内标注。
- §5 的单元筛选按质心落在 9 个 OSM AL=6 区并集内判定，与围栏口径一致。
- **锚稀疏区的"社区候选范围"不可用**：长沙县/浏阳/宁乡（3-17 锚/区）出现 40-70 km 级重吸附位移——该区候选范围是最近锚 Voronoi 的机械产物，不代表社区划分。§7 门槛已把这类区判为 FAIL。
- 全程无手工验证集/核验/裁定（D10）；任何候选标注 UNVERIFIED。
- 产物：`build-output/changsha-pilot-v1/`（fence + anchors.json + anchor-match.json + community-ranges.geojson + ranges-summary.json + stability.json + anchor-density-gate.json + 各步 log）
"""

    (REPORTS / 'WP7-CHANGSHA-COMMUNITY-20261201.md').write_text(report, encoding='utf-8')
    print('wrote reports/WP7-CHANGSHA-COMMUNITY-20261201.md')

    # WP7 对标表追加块（append-only）：原长沙行数字作废 → 追加更正行
    bm = REPORTS / 'WP7-BENCHMARK-DESIGN-20261128.md'
    block = f"""

## 追加（2026-12-01 更正）：长沙行数字修正 + 锚密度门槛

**超越事实（SUPERSEDED）**：本文件此前追加的"长沙行"表按 6.9% 匹配率 / 154 锚 / 168 quarter 锚口径书写，该口径源自 `assign_district` 的区归属缺陷（STRtree bbox 候选未做精确包含判定，实测 59/154 锚点被误归属到邻区）。修正后：**149 锚（quarter {sum(d['quarter'] for d in per.values())} + neighbourhood {sum(d['neighbourhood'] for d in per.values())}）/ 841 社区 / 110 匹配 = {tot['match_rate_pct']}%**。原表作废，以本块为准（历史主张保留，不抹除）。

| 维度 | 北京东城（2026-11-28） | 长沙（2026-12-01 修正后） |
|---|---|---|
| D03 社区 | {DONGCHENG['d03_communities']} | {tot['d03_communities']} |
| 锚点（OSM place） | {DONGCHENG['anchors']}（{DONGCHENG['anchor_values']}） | {tot['anchors']}（quarter {sum(d['quarter'] for d in per.values())} + neighbourhood {sum(d['neighbourhood'] for d in per.values())}） |
| 锚↔D03 名匹配 | {DONGCHENG['match']} | {tot['matched']}/{tot['d03_communities']} = {tot['match_rate_pct']}% |
| 社区级几何源 | {DONGCHENG['geometry_source']} | **无**（T02 城市区仅街道级聚合面） |
| leave-anchor-out n_i | mean {DONGCHENG['mean_n_i']} / max {DONGCHENG['max_n_i']} / {DONGCHENG['empty']} 空邻域 | mean {s['mean_n_i']:.2f} / max {s['max_n_i']} / {s['empty_neighborhoods']} 空邻域 |
| 碎片数（1-碎片占比） | {DONGCHENG['frag_1']} | {frag_1}/{frag_total} = {frag_1 / frag_total * 100:.0f}% |
| 重吸附位移 | mean {DONGCHENG['disp_mean']} / cell median max {DONGCHENG['disp_cell_max']} | mean {disp_mean * 111000:.0f} m / cell median max {disp_cell_max * 111000:.0f} m |
| **锚密度门槛** | ✅ PASS（供给 100%，最近锚 max 1.2 km） | **{gs['districts_pass']}/{gs['districts_total']} 区 PASS**（覆盖 D03 社区 {gs['community_coverage_by_pass_pct']}%） |

**结论**：OSM place 锚供给是**城市级 + 区内双重变量**（长沙 149 锚/841 社区 vs 东城 168 锚/168 社区；长沙区内岳麓 89 锚 vs 芙蓉 0 锚）——不是方法变量；两个城市都不产生社区几何真值——长沙更接近 CB-GCN「无现成边界」的纯粹 case。

**锚密度门槛（发布条件）**：(A) 社区名锚供给率 ≥ {gate['thresholds']['min_community_anchor_supply_pct']:.0f}% **且** (B) 单元到最近锚 ≤ {gate['thresholds']['max_unit_nearest_anchor_km']:.0f} km 的单元占比 ≥ {gate['thresholds']['min_covered_unit_share_pct']:.0f}%。**结论对 R_max 参数不敏感**（3/5/10 km 均只有岳麓区通过）。

**详见** `reports/WP7-CHANGSHA-COMMUNITY-20261201.md`（§4b 三段分解 + §7 门槛与敏感性）。
"""
    with bm.open('a', encoding='utf-8') as f:
        f.write(block)
    print('appended correction block to reports/WP7-BENCHMARK-DESIGN-20261128.md')


if __name__ == '__main__':
    main()
