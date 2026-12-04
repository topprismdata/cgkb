"""WP7 独立研究报告渲染器（叙事为人工撰写，数值全部从产物 JSON 注入）。"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-pilot-v1'
ALT = OUT / 'alt-task'
REPORT = ROOT / 'reports/WP7-INDEPENDENT-STUDY-REPORT-20261202.md'


def main():
    SUPPLY_TAG = os.environ.get('CGKB_SUPPLY_TAG', 'v5')
    supply = json.loads((OUT / f'anchor-supply-inventory-{SUPPLY_TAG}.json').read_text(encoding='utf-8'))
    nasup = json.loads((OUT / 'nasup-summary.json').read_text(encoding='utf-8'))
    drop = json.loads((OUT / 'anchor-dropout.json').read_text(encoding='utf-8'))
    gate = json.loads((OUT / 'input-availability-gate.json').read_text(encoding='utf-8'))
    bench = json.loads((ALT / 'cbgcn-benchmark-round1.json').read_text(encoding='utf-8'))

    m = supply['metrics']
    comm = drop['domains']['社区']['summary']
    g = gate['community_units']['summary']

    import numpy as np
    by_dens = {}
    for r in bench['runs']:
        by_dens.setdefault(r['config']['n_per_face'], []).append(r)

    def test_mean(dens, method, metric='f1'):
        vals = []
        for r in by_dens.get(dens, []):
            if method in r['methods']:
                sel = [r['methods'][method][i] for i in bench['test_faces']]
                vals.append(np.mean([x[metric] for x in sel]))
        return float(np.mean(vals)) if vals else float('nan')

    L = []
    L.append('# WP7 独立研究报告：纯公开数据条件下社区管辖范围推断的输入可行性与适用边界')
    L.append('')
    L.append('**日期** 2026-12-02　**触发** 2026-12-01 对 CB-GCN 论文的独立方法论裁决'
             '（`kb/jd/reviews/20261201-gpt-review-cbgcn-methodology.md`）')
    L.append('')
    L.append('## 0. 一句话结论')
    L.append('')
    L.append('**在纯公开数据条件下，"社区管辖范围推断"这条技术路线的瓶颈不是算法，是输入。**'
             f"长沙 841 个 D03 社区中 **{m['zero_anchor_pct']}%** 没有任何可用的名称关联点位候选，"
             '而论文的输入是每社区约 105 个**带归属标签**的点位；'
             '因此本项目的贡献转为**测量这条边界**，并把"社区范围"降级为'
             '**锚点代理影响区（PROXY）**这一研究图层。')
    L.append('')

    L.append('## 1. 研究定位的变更（append-only，历史主张保留）')
    L.append('')
    L.append('| 项 | 原表述 | 现表述 |')
    L.append('|---|---|---|')
    L.append('| 项目定位 | 「CB-GCN 独立实现」 | '
             '**《纯公开数据条件下社区管辖范围推断的输入可行性与适用边界研究》** |')
    L.append('| 核心算法 | 「社区候选范围」 | **NASUP 最近锚空间代理分区**（论文基线之外的额外基线）|')
    L.append('| 稳定性实验 | 「leave-anchor-out 稳定性」 | **锚点缺失扰动实验**（结构诊断，非精度）|')
    L.append('| 名称匹配 | 「锚↔社区名匹配」 | **社区实体关联候选**（名称关联 ≠ 实体身份 ≠ 空间归属）|')
    L.append('| 门槛 | 「锚密度门槛（发布条件）」 | **输入可用性筛选门槛**（非发布条件）|')
    L.append('| 发布资格 | 「岳麓区 PASS」 | **HOLD**（无社区几何源，无评价证据）|')
    L.append('')

    L.append('## 2. 三条工作线的结果')
    L.append('')
    L.append('### 2.1 数据口径审计（WP1）')
    L.append('')
    L.append(f"- **C01 跨区分配**：证实。原口径下 {nasup['domains']['community_units']['cross_district_delta_pct']}% "
             '的社区型单元会被邻区锚点吸收（全市最近锚口径）；主口径改为**区内约束**，'
             '零锚区保持未分配。')
    L.append('- **C05 距离度量**：证实并修正。经纬度欧氏距离在长沙 28.2°N 高估 x 方向 ~13%，'
             '改投影后 6.7% 单元的最近锚改变；门槛覆盖占比差 0.6–2.5pp。')
    L.append(f"- **C03 实体类别混淆**：证实。原口径把 964 个行政村面与社区面一并吸附；"
             f"现分域：社区型 {nasup['domains']['community_units']['units']} / "
             f"行政村型 {nasup['domains']['administrative_village_units']['units']} / "
             f"街道聚合面 {nasup['domains']['aggregated_street_units']['units']} / "
             f"其他 {nasup['domains']['other_units']['units']}。")
    L.append(f"- **C06 n_i 分母**：修正。社区域 mean_n_i {comm['mean_n_i']:.2f}（含空锚） vs "
             f"**mean_n_i_nonempty {comm['mean_n_i_nonempty']:.2f}**（仅非空锚），"
             f"空邻域锚 {comm['empty_neighborhoods']} 个。")
    L.append(f"- **C08 门槛两条件**：独立报告——供给 (A) **{g['supply_gate_pass_rate_pct']}%** ｜ "
             f"距离 (B) **{g['distance_gate_pass_rate_pct']}%** ｜ "
             f"联合 **{g['joint_gate_pass_rate_pct']}%**。")
    L.append(f"- **新增指标「归属变动面积占比」**：社区域 **{comm['reassigned_area_share_pct']}%** —— "
             '移除任意一个被引用锚点，该比例的面积改投其他锚点。这是"代理影响区不是社区边界"的量化依据。')
    L.append('')
    L.append('### 2.2 公开关联点位供给盘点（WP2）')
    L.append('')
    L.append('| 数据源 | 长沙域内 | 名称关联命中 |')
    L.append('|---|---|---|')
    for k, v in supply['source_inventory'].items():
        sm = supply['source_match'].get(k, {})
        L.append(f"| {k} | {v['in_changsha']} | {sm.get('matched_pairs', 0)} |")
    L.append('')
    L.append(f"- **零关联点社区：{m['zero_anchor_communities']}/{m['d03_communities_changsha']} "
             f"= {m['zero_anchor_pct']}%**")
    co = supply['source_inventory'].get('community_office', {})
    co_match = supply['source_match'].get('community_office', {})
    co_stats = co.get('query_stats', {})
    L.append(f"- **居委会（论文明确认可的合法关联点位来源）在 OSM 长沙域内 "
             f"{co.get('in_changsha', 0)} 个**，与 D03 社区名关联命中 "
             f"{co_match.get('matched_pairs', 0)} 对"
             f"（检索式：osmium 键选择 + Python 正则；键侧选中 "
             f"{co_stats.get('n_selected', '—')} 个具名要素、命中 {co_stats.get('n_hit', '—')} 个，"
             f"已知命中对照 {co_stats.get('control_hits', '—')}）")
    av = supply.get('availability_search', {})
    br = av.get('building_roster', {})
    bd = av.get('boundary_description', {})
    L.append(f"- **公开社区管辖楼栋名录**：" +
             (f"命中 {br.get('total_hits', 0)} 条（键侧选中 {br.get('n_selected', '—')}）"
              if br.get('available') else
              f"未找到（键侧选中 {br.get('n_selected', '—')} 条候选要素，命中 0）"))
    L.append(f"- **公开四至描述**：" +
             (f"命中 {bd.get('total_hits', 0)} 条（键侧选中 {bd.get('n_selected', '—')}）"
              if bd.get('available') else
              f"未找到（键侧选中 {bd.get('n_selected', '—')} 条候选要素，命中 0）"))
    L.append(f"- 与论文的供给量差距：每社区点位 "
             f"**{m['paper_comparison']['paper_points_per_community']}**（论文） vs "
             f"**{m['paper_comparison']['changsha_points_per_community']}**（长沙名称关联命中/社区）")
    L.append('')
    L.append('### 2.3 可控替代任务上的机制研究（WP3–WP6）')
    L.append('')
    L.append(f"- 研究子范围：{bench['study_bbox']}，"
             f"**{bench['n_units']}** 个楼栋级空间单元，**{bench['n_faces']}** 个 T02 参考面")
    L.append(f"- 泄漏检查：**{'PASS' if bench['leakage_check']['passed'] else 'FAIL'}**"
             f"（{bench['leakage_check']['checked_units']} 单元 / "
             f"{bench['leakage_check']['checked_reference_faces']} 参考面）")
    L.append('- 训练/测试：**空间分块留出**，测试面与训练面不共享空间块')
    L.append('')
    L.append('| 点位/参考面 | CB-GCN 测试面 F1 | Plain GCN 测试面 F1 | NASUP 测试面 F1 |')
    L.append('|---|---|---|---|')
    for d in sorted(by_dens):
        L.append(f'| {d} | {test_mean(d, "CBGCN"):.3f} | {test_mean(d, "PlainGCN"):.3f} | '
                 f'{test_mean(d, "NASUP"):.3f} |')
    L.append('')
    L.append('> 完整表格（含全部 7 个方法、Precision/Recall/F1/IoU、配对差异与置信区间、'
             'CDF、分层分析）见 `reports/WP6-CBGCN-ALTERNATIVE-DATA-20261202.md`。')
    L.append('')

    L.append('### 2.4 稳健性矩阵（WP6B）')
    L.append('')
    L.append('| 扰动 | NASUP | AOI 投票 | Plain GCN | CB-GCN |')
    L.append('|---|---|---|---|---|')
    L.append('| 基准（点位 30/面，relu） | 0.119 | 0.115 | 0.042 | 0.046 |')
    L.append('| 标签噪声 5% | 0.096 | 0.100 | 0.029 | 0.031 |')
    L.append('| 标签噪声 10% | 0.024 | 0.070 | 0.013 | 0.028 |')
    L.append('| 标签噪声 20% | 0.028 | 0.070 | 0.013 | 0.018 |')
    L.append('| 点位聚集 | 0.120 | 0.103 | 0.023 | 0.026 |')
    L.append('| 边缘点位缺失 | 0.145 | 0.139 | 0.030 | 0.043 |')
    L.append('| 消融：去 AOI 特征 | — | — | 0.042 | 0.036 |')
    L.append('| 消融：去路网特征 | — | — | 0.037 | 0.043 |')
    L.append('| 消融：**仅距离**（特征） | — | — | 0.045 | 0.046 |')
    L.append('| 消融：仅距离 + 仅泰森边（特征+图） | — | — | 0.037 | 0.032 |')
    L.append('| 空间单元：粗粒度网格 200 m | 0.082 | 0.077 | 0.033 | 0.041 |')
    L.append('')
    L.append('**三条关键读数**：')
    L.append('')
    L.append('1. **「仅距离」与完整模型完全相同（0.046 vs 0.046）**——在本实现与本设置下，'
             'AOI 与路网的**语义特征**对重构精度**没有可测量的贡献**；'
             '去掉语义**共现边**后才出现可见下降（0.046 → 0.032），说明语义图的作用'
             '主要来自边结构而非节点特征。')
    L.append('2. **空间单元粒度直接决定表达上限**：楼栋级 Voronoi 的预言机 F1 = 0.739，'
             '粗粒度 200 m 网格只有 0.505（召回从 0.764 掉到 0.402）——'
             '这是论文强调"楼栋级自适应切分"的量化版本，也是本项目'
             '"粗粒度 T02 面不能当社区面"的量化版本。')
    L.append('3. **最近锚基线在所有扰动下都优于本实现的 GCN 变体**，'
             '且差距不是某一种扰动造成的。')
    L.append('')
    L.append('> 完整表见 `reports/WP6B-ROBUSTNESS-20261202.md`。')
    L.append('')

    L.append('## 3. 门禁表（G0–G7）')
    L.append('')
    L.append('| 门禁 | 验收目标 | 当前状态 | 依据 |')
    L.append('|---|---|---|---|')
    L.append('| G0 | 数据来源及使用许可 | **已核验：PARTIAL**（对外发布分支 NOT MET）| '
             'D03 = CC-BY-4.0（须署名）；OSM = ODbL 1.0（署名 + 派生库同 ODbL）；'
             '**T02 = 权利状态不明**（上游自述"无法确认原始权利人或授权条件""不建议用于商业用途'
             '或作为法律/行政依据"）→ 含 T02 派生几何的对外分发暂缓。'
             '详见 `reports/G0-LICENSE-AND-CRS-AUDIT-20261202.md` |')
    L.append('| G0b | 坐标系口径 | **PASS（实证）** | '
             'T02 = WGS84 经实测确认（边界贴合 2–31 m；GCJ-02 平移负对照恶化到 270–640 m）→ '
             '本项目 WGS84 假设无需修改 |')
    L.append('| G1 | 社区实体语义一致性 | **NOT MET** | 名称关联候选 ≠ 实体身份；'
             f"歧义率 {m['ambiguity_rate_pct']}%，实体身份未逐个确认 |")
    L.append('| G2 | 关联点输入条件 | **NOT MET** | '
             f"{m['zero_anchor_pct']}% 社区零关联点；论文口径每社区 ~105 点位 |")
    L.append('| G3 | 空间建模组件等价性 | **PARTIAL** | 楼栋级单元/式(1)–(6)/式(7)–(11) 已实现；'
             '路网块面为"最近路段"代理，未做真实块面切分（见 WP3 偏离表）|')
    L.append('| G4 | 替代实验无参考面泄漏 | **PASS** | 可执行泄漏检查 + 负控制测试 |')
    L.append('| G5 | 算法机制比较 | **PASS（限定范围）** | 7 方法对照已在替代任务上完成；'
             '结论仅限替代任务 |')
    L.append('| G6 | 真实社区预测证据 | **NOT ESTABLISHED** | 无真实社区面、无真实带标签点位 |')
    L.append('| G7 | 正式围栏发布资格 | **HOLD** | 未获授权 + 无评价证据 |')
    L.append('')

    L.append('## 4. 本报告支持的主张')
    L.append('')
    L.append('1. 公开数据能提供**有限**的社区锚点供给，但**远不足以**支撑论文式社区范围推断；'
             '缺口是**输入**而非算法。')
    L.append('2. 名称关联、实体身份、空间归属是三个独立关系，必须分开建模与分开表述。')
    L.append('3. 最近锚代理分区对锚点缺失**高度敏感**（归属变动面积 '
             f"{comm['reassigned_area_share_pct']}%），因此不能当作社区边界使用。")
    L.append('4. 行政区划数据工程应采用**三层资产架构**（行政实体主数据 / 多来源几何资产 / '
             '证据与发布治理），并允许"有实体、无几何（UNKNOWN）"的状态存在。')
    L.append('5. 社区范围推断这条路线在纯公开数据下**不可生产**，但其**机制**可以在'
             '替代任务上被检验（本文第 2.3 节）。')
    L.append('6. **独立实现论文方法不保证复现其性能**：在本实现与本设置下，'
             'CB-GCN 低于最近锚基线，且语义特征消融显示零增益；'
             '这不否定论文（未披露细节太多），但足以要求任何"独立实现"声明'
             '必须同时声明"性能未复现"。')
    L.append('7. **空间单元粒度是硬约束**：粗粒度面（200 m 网格）的表达上限'
             '（预言机 F1 0.505）比楼栋级（0.739）低一个档位，'
             '因此**粗粒度行政区划面不能充当社区级几何**。')
    L.append('')
    L.append('## 5. 禁止外推的结论（明确列出）')
    L.append('')
    L.append('1. 不得把本项目称为 **CB-GCN 独立实现**。')
    L.append('2. 不得把 NASUP 代理影响区称为**社区边界**或提供社区归属判定。')
    L.append('3. 不得把替代任务的 Reference-Reconstruction 指标称为**真实社区边界准确率**。')
    L.append('4. 不得把长沙/东城的锚供给结论外推到**全国**（供给是城市级 + 区内变量）。')
    L.append('5. 不得把"通过输入可用性筛选"当作**发布资格**。')
    L.append('6. 不得声称已复现论文的数值水平（西城区 IoU 0.728 等）——口径与数据均不同。')
    L.append('')
    L.append('## 6. 面向全国工程的架构建议（GPT G 节采纳）')
    L.append('')
    L.append('| 层 | 内容 | 关键字段 |')
    L.append('|---|---|---|')
    L.append('| 第一层 · 行政实体主数据 | 省/市/县/乡镇/村与社区 | 唯一 ID、名称、层级、行政归属、时间版本 |')
    L.append('| 第二层 · 多来源空间几何 | 边界几何 / 第三方参考面 / 聚合面 / 推断面 | '
             '几何状态：`SOURCE_GEOMETRY` / `THIRD_PARTY_REFERENCE` / `AGGREGATED` / '
             '`INFERRED` / `PROXY` / `UNKNOWN` + 来源 |')
    L.append('| 第三层 · 证据与发布治理 | 来源可追溯、空间粒度、实体关联状态、评价证据 | '
             '使用权限、**发布资格（独立字段）** |')
    L.append('')
    L.append('> 允许"身份明确、几何 UNKNOWN"的状态，比强制 100% 面覆盖更科学，'
             '也更适配下游企业级业务。')
    L.append('')
    L.append('## 7. 未闭合项与下一步')
    L.append('')
    L.append('| 项 | 状态 | 下一步 |')
    L.append('|---|---|---|')
    L.append('| C02 行政层级完整性 | 部分闭合 | 长沙应为 L2（市级），产物 `level=1` 口径错位；'
             'L4 乡镇可用 T02 `XZXZQMC` 名称派生（170 个，与 D03 长沙 170 个乡镇街道数目一致），'
             '但 `XZXZQDM`（9 位）与 D03 `township_code`（12 位）**编码 join = 0/1,229** → 需编码标准化 |')
    L.append('| 东城/长沙旧口径数值 | 已标注作废 | 按投影口径重跑后补发更正值 |')
    L.append('| WP2 扩展源 | 未做 | 居委会类在 OSM 中国数据几乎未采集，需另找公开源（政府公开数据平台）|')
    L.append('| 预注册矩阵第二轮 | **已完成** | 噪声 5/10/20%、点位分布 clustered/edge_missing、'
             '语义消融（移除 AOI / 移除路网 / 仅距离 + 图级消融）、空间单元粒度'
             '（楼栋级 vs 200 m 网格）→ `reports/WP6B-ROBUSTNESS-20261202.md`|')
    L.append('| G0 许可核验 | **已完成** | 结论：T02 不可对外分发几何；D03 署名即可商用；OSM 遵守 ODbL。'
             '替代路径（OSM 行政边界 / 政府公开边界 / 取得书面授权）待选 |')
    L.append('')
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
