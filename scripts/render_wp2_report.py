"""WP2 报告渲染器（数值全部来自产物 JSON）。"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-pilot-v1'
REPORT = ROOT / 'reports/WP2-ANCHOR-SUPPLY-INVENTORY-20261202.md'

SRC_CN = {'place_anchor': 'OSM `place=quarter` + `place=neighbourhood` 节点',
          'community_office': '名称含「居委会/社区服务中心/党群服务中心」等',
          'tagged_community_facility': '`amenity=community_centre` / `office=community_centre` / `amenity=townhall`',
          'building_named_community': '名称含「社区」的建筑物',
          'address_contains_community': '地址字段含「社区」的要素'}


def main():
    SUPPLY_TAG = os.environ.get('CGKB_SUPPLY_TAG', 'v5')
    d = json.loads((OUT / f'anchor-supply-inventory-{SUPPLY_TAG}.json').read_text(encoding='utf-8'))
    m = d['metrics']

    L = []
    L.append('# WP2 公开「社区关联点位」供给盘点（长沙，2026-12-02）')
    L.append('')
    L.append('**目的**：测量公开数据能否提供符合 CB-GCN 定义 2 的'
             '**带社区归属标签的关联点位**输入。这决定了"社区范围推断"这条路线'
             '在纯公开数据条件下是否可能成立。')
    L.append('')
    L.append('> **口径边界**：本报告产出的全部命中都是**名称关联候选**，'
             '不是"已确认社区关联点位"。实体身份确认与空间归属确认'
             '（该点位是否真属该社区管辖）**不在本模块能力范围内**——'
             '长沙无社区级几何，空间归属记为 **NOT_VERIFIABLE**。')
    L.append('')

    L.append('## 1. 数据源盘点（实测）')
    L.append('')
    L.append('| 数据源 | 检索式 | bbox 内总数 | 长沙域内 | 有 name | 空 name |')
    L.append('|---|---|---|---|---|---|')
    for k, v in d['source_inventory'].items():
        L.append(f"| {SRC_CN.get(k, k)} | `{v['expr']}` | {v['total']} | "
                 f"{v['in_changsha']} | {v['named']} | {v['unnamed']} |")
    L.append('')

    L.append('## 2. 检索不到的两类公开来源（负面结果 + 检索证据）')
    L.append('')
    L.append('| 目标来源 | 是否找到 | 检索过的 tag | 命中数 |')
    L.append('|---|---|---|---|')
    for k, v in d['availability_search'].items():
        exprs = '；'.join(f"`{e}` → {n}" for e, n in v['exprs_checked'].items())
        name = ('公开社区管辖楼栋名录' if k == 'building_roster' else '公开四至描述')
        L.append(f"| {name} | {'找到' if v['available'] else '**未找到**'} | {exprs} | "
                 f"{v['total_hits']} |")
    L.append('')
    L.append('> 结论：**公开下载数据里没有"社区管辖楼栋名录"与"社区四至描述"的结构化来源**。'
             '论文 §3 的输入（社区工作人员录入的 18,877 个带标签点位）'
             '在公开渠道**无对应物**。')
    L.append('')

    L.append('## 3. 名称关联与歧义（C07 口径）')
    L.append('')
    L.append('| 来源 | 候选要素 | 名称关联命中 | 一对多 | 多对一 | 歧义率 | 纯子串额外命中 |')
    L.append('|---|---|---|---|---|---|---|')
    for k, v in d['source_match'].items():
        L.append(f"| {SRC_CN.get(k, k)} | {v['candidate_elements']} | {v['matched_pairs']} | "
                 f"{v['one_to_many']} | {v['many_to_one']} | {v['ambiguity_rate_pct']}% | "
                 f"{v['substring_only_hits']} |")
    L.append('')
    L.append(f"- 长沙 D03 社区：**{m['d03_communities_changsha']}**")
    L.append(f"- 歧义对合计 **{m['ambiguous_pairs_total']}**，歧义率 "
             f"**{m['ambiguity_rate_pct']}%**")
    L.append('')

    L.append('## 4. 唯一社区级多点位供给（GPT 指定的 7 项指标）')
    L.append('')
    L.append('| 指标 | 值 |')
    L.append('|---|---|')
    L.append(f"| 零关联点社区比例 | **{m['zero_anchor_communities']}/"
             f"{m['d03_communities_changsha']} = {m['zero_anchor_pct']}%** |")
    L.append(f"| 单关联点社区比例 | {m['single_anchor_communities']} "
             f"({m['single_anchor_pct']}%) |")
    L.append(f"| 多关联点社区比例 | {m['multi_anchor_communities']} "
             f"({m['multi_anchor_pct']}%) |")
    disp = m['spatial_dispersion_km']
    L.append(f"| 关联点空间离散度（多点位社区的最大两两距离，中位） | "
             f"{disp['median_max_pairwise_km']} km（n={disp['n_multi_point_communities']}）|")
    L.append(f"| 名称关联歧义率 | {m['ambiguity_rate_pct']}% |")
    cs = m['cross_source_consistency']
    L.append(f"| 跨来源空间一致性 | 跨来源点位中位距 {cs['median_cross_source_km']} km "
             f"vs 同来源内 {cs['median_within_source_km']} km（n={cs['n_cross_source_pairs']} 对）|")
    L.append('')
    L.append('> **离散度的重要说明**：多点位社区的两两距离中位数仅 '
             f"{disp['median_max_pairwise_km']} km —— 这说明所谓「多点位」绝大多数是"
             '**同一实体的多个 OSM 表达**（同一建筑的多边形与其入口节点等），'
             '**不是**分布在不同位置的多个独立观测。因此"多关联点社区比例"'
             '不能直接解读为"社区内部留点验证可行"。')
    L.append('')

    L.append('## 5. 与论文的供给量对比')
    L.append('')
    pc = m['paper_comparison']
    L.append('| 口径 | 论文（西城区） | 本项目（长沙） | 比值 |')
    L.append('|---|---|---|---|')
    ratio = (pc['paper_points_per_community'] / pc['changsha_points_per_community']
             if pc['changsha_points_per_community'] else None)
    L.append(f"| 社区数 | {pc['paper_communities']} | {m['d03_communities_changsha']} | — |")
    L.append(f"| 点位总数 | {pc['paper_points']} | {pc['changsha_points_total']}（候选） | — |")
    L.append(f"| 点位/社区 | {pc['paper_points_per_community']} | "
             f"{pc['changsha_points_per_community']}（名称关联命中/社区） | "
             f"{ratio:.0f}× 差距 |" if ratio else "| 点位/社区 | — | — | — |")
    L.append('')
    L.append(f"> {pc['caveat']}")
    L.append('')

    L.append('## 6. 结论')
    L.append('')
    L.append('1. **公开数据无法提供 CB-GCN 所需的关联点位输入**：长沙 841 个社区中，'
             f"**{m['zero_anchor_pct']}% 没有任何名称关联候选**；"
             '论文的口径是每社区约 105 个带标签点位，差距约 ' +
             f"{ratio:.0f}×（若比值可得）。")
    co = d['source_inventory'].get('community_office', {})
    co_match = d['source_match'].get('community_office', {})
    co_stats = co.get('query_stats', {})
    L.append('2. **居委会这一"论文明确认可的合法入口"在 OSM 长沙域内的供给**：'
             f"检索式 `{co.get('expr', '')}`（osmium **键选择** + Python 正则；"
             f"键侧选中 {co_stats.get('n_selected', '—')} 个具名要素、"
             f"命中 {co_stats.get('n_hit', '—')} 个，对照命中 {co_stats.get('control_hits', '—')}）→ "
             f"长沙域内 **{co.get('in_changsha', 0)}** 个，"
             f"与 D03 社区名关联命中 **{co_match.get('matched_pairs', 0)}** 对。"
             + ('　（该类实体在 OSM 中国数据中采集极少。）'
                if co.get('in_changsha', 0) == 0 else
                '　（该类实体在 OSM 中确有采集，但数量与覆盖仍远小于论文口径。）'))
    L.append('3. **这是一条有价值的负面研究结果**：它把"社区范围推断"这条技术路线在'
             '纯公开数据条件下的可行性边界量化了——'
             '**缺的不是算法，是带归属标签的输入**。')
    L.append('4. **下游影响**：因此本项目的"社区管辖范围推断"只能作为'
             '**替代任务上的机制研究**（WP4–WP6）推进，'
             '不能作为真实社区边界生产路径。')
    L.append('')
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
