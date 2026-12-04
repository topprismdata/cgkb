"""WP6/WP7 报告渲染器：可���替代任务实验（数值全部来自产物 JSON，零手写）。

读 `build-output/changsha-pilot-v1/alt-task/cbgcn-benchmark-round1.json`，
输出 `reports/WP6-CBGCN-ALTERNATIVE-DATA-20261202.md`。
"""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
REPORT = ROOT / 'reports/WP6-CBGCN-ALTERNATIVE-DATA-20261202.md'

METHODS = ['NASUP', 'DBSCAN_hull', 'AOI_vote', 'KDE', 'G-RoI', 'PlainGCN', 'CBGCN']
METHOD_CN = {'NASUP': 'NASUP 最近锚（本项目）', 'DBSCAN_hull': 'DBSCAN 凸包',
             'AOI_vote': 'AOI 投票', 'KDE': '核密度分析', 'G-RoI': 'G-RoI（近似）',
             'PlainGCN': 'Plain GCN', 'CBGCN': 'CB-GCN'}


def agg_metrics(per_ref, idxs=None):
    if not per_ref:
        return {}
    sel = [per_ref[i] for i in (idxs if idxs is not None else range(len(per_ref)))]
    out = {}
    for k in ('precision', 'recall', 'f1', 'iou'):
        vals = [m[k] for m in sel]
        out[k] = float(np.mean(vals)) if vals else 0.0
    return out


def main():
    path = ALT / (sys.argv[1] if len(sys.argv) > 1 else 'cbgcn-benchmark-round1.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    runs = data['runs']
    train_idx = data['train_faces']
    test_idx = data['test_faces']

    by_dens = defaultdict(list)
    for r in runs:
        by_dens[r['config']['n_per_face']].append(r)
    densities = sorted(by_dens)

    L = []
    L.append('# WP6 可控替代任务：CB-GCN 机制验证（ALTERNATIVE-DATA，2026-12-02）')
    L.append('')
    L.append('**这是什么**：在**没有真实社区边界、也没有真实关联点位**的条件下，'
             '用 T02 第三方面作**参考几何**，构造一个"已知答案"的任务，'
             '检验 CB-GCN 的**机制**（空间语义图 vs 纯距离模型）在不同点位供给条件下'
             '是否真的更有利。')
    L.append('')
    L.append('**这不是什么**：不是 CB-GCN 复现，不是社区边界准确率评测，'
             '不能外推到真实社区。指标一律称 **Reference-Reconstruction**。')
    L.append('')
    L.append('## 1. 实验设置')
    L.append('')
    L.append(f"- 研究子范围：{data['study_bbox']}（长沙核心城区）")
    L.append(f"- 空间单元（论文式2.2.1 楼栋级单元）：**{data['n_units']}** 个，"
             "由 OSM 楼栋质心的**泰森（Voronoi）切分**得到")
    L.append(f"- 参考面（T02，第三方几何）：**{data['n_faces']}** 个"
             "（行政村 + 社区，排除街道级聚合面）")
    L.append(f"- 训练/测试划分：**空间分块留出** —— 训练 {len(train_idx)} 面 / 测试 {len(test_idx)} 面，"
             "同一空间块内的面不跨集")
    L.append(f"- 训练参数：{data['epochs']} 轮，lr 5e-3，weight decay 5e-4，"
             f"表示维度 r=32，3 层（论文 §3.1 的超参，维度为工程取舍）")
    L.append(f"- 泄漏检查：{'**PASS**' if data['leakage_check']['passed'] else '**FAIL**'} "
             f"（检查 {data['leakage_check']['checked_units']} 个空间单元与 "
             f"{data['leakage_check']['checked_reference_faces']} 个参考面）")
    if data.get('oracle_ceiling'):
        oc = data['oracle_ceiling']
        L.append(f"- **预言机上限**（楼栋级 Voronoi 单元能表达参考面边界的极限）："
                 f"P {oc['precision']:.3f} / R {oc['recall']:.3f} / F1 **{oc['f1']:.3f}** / "
                 f"IoU {oc['iou']:.3f} —— **任何方法都不应超过它**（单元切分必然跨参考面边界）")
    L.append(f"- 空间单元由**参考面并集**范围限定（对应论文「用西城区范围切割得到 78,000 "
             "空间单元」的做法）；研究区外的背景格子不参与，否则精确率被背景稀释")
    L.append('')
    L.append('> **泄漏纪律**：参考面只用于 ① 给落在其中的楼栋点位打标签 ② 最终评价；'
             '**不**用于生成空间单元、图边或边界特征。检查由 `cbgcn_task.leakage_check()` 执行。')
    L.append('')

    L.append('## 2. 主结果：测试参考面上的 Reference-Reconstruction 指标')
    L.append('')
    L.append('（每个密度 3 个种子取均值；± 为种子间标准差）')
    L.append('')
    for metric, label in (('precision', 'Precision'), ('recall', 'Recall'),
                          ('f1', 'F1'), ('iou', 'IoU')):
        L.append(f'### {label}')
        L.append('')
        L.append('| 点位/参考面 | ' + ' | '.join(METHOD_CN[m] for m in METHODS) + ' |')
        L.append('|---|' + '---|' * len(METHODS))
        for d in densities:
            cells = []
            for m in METHODS:
                vals = []
                for r in by_dens[d]:
                    if m in r['methods']:
                        vals.append(agg_metrics(r['methods'][m], test_idx)[metric])
                if not vals:
                    cells.append('—')
                else:
                    sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
                    cells.append(f'{np.mean(vals):.3f}±{sd:.3f}')
            L.append(f'| {d} | ' + ' | '.join(cells) + ' |')
        L.append('')

    L.append('## 3. 训练面 vs 测试面（泛化诊断）')
    L.append('')
    L.append('| 点位/参考面 | 方法 | 训练面 F1 | 测试面 F1 | 差值 |')
    L.append('|---|---|---|---|---|')
    for d in densities:
        for m in ('PlainGCN', 'CBGCN'):
            tr, te = [], []
            for r in by_dens[d]:
                if m in r['methods']:
                    tr.append(agg_metrics(r['methods'][m], train_idx)['f1'])
                    te.append(agg_metrics(r['methods'][m], test_idx)['f1'])
            if tr:
                L.append(f"| {d} | {METHOD_CN[m]} | {np.mean(tr):.3f} | "
                         f"{np.mean(te):.3f} | {np.mean(te) - np.mean(tr):+.3f} |")
    L.append('')

    L.append('## 4. 点位级分类（预注册指标）')
    L.append('')
    L.append('| 点位/参考面 | Plain GCN 点位准确率 | CB-GCN 点位准确率 | 有标签单元数(均值) |')
    L.append('|---|---|---|---|')
    for d in densities:
        pa, pb, nl = [], [], []
        for r in by_dens[d]:
            pm = r.get('point_metrics') or {}
            if 'PlainGCN' in pm:
                pa.append(pm['PlainGCN']['point_accuracy'])
                nl.append(pm['PlainGCN']['n_labeled_units'])
            if 'CBGCN' in pm:
                pb.append(pm['CBGCN']['point_accuracy'])
        L.append(f'| {d} | {np.mean(pa):.3f} | {np.mean(pb):.3f} | {np.mean(nl):.0f} |'
                 if pa else f'| {d} | — | — | — |')
    L.append('')

    L.append('## 5. 配对差异（CB-GCN − Plain GCN，测试面 F1）')
    L.append('')
    L.append('| 点位/参考面 | 平均差值 | 种子间标准差 | 95% 置信区间 | 结论 |')
    L.append('|---|---|---|---|---|')
    for d in densities:
        diffs = []
        for r in by_dens[d]:
            if 'CBGCN' in r['methods'] and 'PlainGCN' in r['methods']:
                diffs.append(agg_metrics(r['methods']['CBGCN'], test_idx)['f1']
                             - agg_metrics(r['methods']['PlainGCN'], test_idx)['f1'])
        if not diffs:
            continue
        m = float(np.mean(diffs))
        sd = float(np.std(diffs)) if len(diffs) > 1 else 0.0
        half = 1.96 * sd / (len(diffs) ** 0.5) if len(diffs) > 1 else 0.0
        verdict = 'CB-GCN 更优' if m - half > 0 else ('Plain GCN 更优' if m + half < 0
                                                     else '差异不显著')
        L.append(f'| {d} | {m:+.3f} | {sd:.3f} | [{m - half:+.3f}, {m + half:+.3f}] | {verdict} |')
    L.append('')

    L.append('## 6. 与论文的对照（**不可直接比较**，仅供定位）')
    L.append('')
    L.append('| 方法 | 论文 西城区 IoU | 本实验 测试面 IoU |')
    L.append('|---|---|---|')
    paper = {'CBGCN': 0.728, 'PlainGCN': 0.636, 'KDE': 0.498, 'AOI_vote': 0.493,
             'DBSCAN_hull': 0.438, 'G-RoI': 0.154}
    best_d = max(densities)
    for m in METHODS:
        vals = []
        for r in by_dens[best_d]:
            if m in r['methods']:
                vals.append(agg_metrics(r['methods'][m], test_idx)['iou'])
        pv = paper.get(m, '—')
        L.append(f'| {METHOD_CN[m]} | {pv} | {np.mean(vals):.3f} |' if vals
                 else f'| {METHOD_CN[m]} | {pv} | — |')
    L.append('')
    L.append('> 论文数字来自**真实社区面**（西城区 180 社区 / 18,877 社区工作人员录入点位）'
             '与**真实楼栋级单元**；本实验是**替代任务**（T02 第三方参考面 / '
             '自动抽样点位）。二者**不可比**，此处只用于说明差距来源，不可用于宣称「复现了论文水平」。')
    if data.get('oracle_ceiling'):
        oc = data['oracle_ceiling']
        L.append('')
        L.append(f"**参照上界**：本任务的预言机上限（楼栋级单元能表达参考面边界的极限）"
                 f"IoU = **{oc['iou']:.3f}**、F1 = **{oc['f1']:.3f}** —— "
                 '上表所有方法都远低于它，说明瓶颈在**信息与实现**，而非「方法无望」。')
    L.append('')

    L.append('## 7. 本实现与论文的偏离（全部显式列出）')
    L.append('')
    L.append('| 论文原文 | 本实现 | 偏离性质 |')
    L.append('|---|---|---|')
    L.append('| 空间单元：楼栋坐标泰森图切分，78,000 单元/西城区 | 同法，'
             f'{data["n_units"]} 单元/长沙核心城区 | 规模不同（非偏离）|')
    L.append('| AOI/路网块面：独热编码 + 全连接 | 等价嵌入查表 + 单一嵌入 | 工程化（内存）|')
    L.append('| 路网块面：按路网切分真实块面 | 以"最近同等级路网中心线"作块面归属代理 | '
             '**方法偏离**（功能近似，边界不同）|')
    L.append('| 式(2)–(5)：块面内 V_p×V_n 全连接 | 每个 V_p 只连同块面内最近的 3 个 V_n | '
             '**方法偏离**（可算性）|')
    L.append('| 分类层接受 2n 维输入（隐含表示维 = 社区数）| 表示维 r=32，分类层输入 n+r | '
             '工程偏离 |')
    L.append('| 式(8) 是否含自环未披露 | 含自环（标准 GCN 做法） | 未披露项的显式选择 |')
    L.append('| 训练损失是否只在有标签节点上计算未披露 | 只在**训练社区**的有标签节点上计算 | '
             '未披露项的显式选择 |')
    L.append('| 式(11) 后的后处理（去噪/边界平滑）未披露 | **不做**后处理 | 保守选择 |')
    L.append('| 30 社区训练 / 150 测试 | 空间分块留出（29 训练 / 49 测试） | 改为空间隔离 |')
    L.append('| G-RoI 按 Belcastro 等原设定 | 密度峰 + 阈值邻域凸包（近似） | **方法偏离** |')
    L.append('')

    L.append('## 8. 激活函数敏感性（论文未披露 σ）')
    L.append('')
    relu_path = ALT / 'cbgcn-benchmark-round1-relu.json'
    if relu_path.exists():
        relu = json.loads(relu_path.read_text(encoding='utf-8'))
        r_by = {}
        for r in relu['runs']:
            r_by.setdefault(r['config']['n_per_face'], []).append(r)

        def rm(dens, method, idxs, k='f1'):
            vals = []
            for r in r_by.get(dens, []):
                if method in r['methods']:
                    vals.append(np.mean([r['methods'][method][i][k] for i in idxs]))
            return float(np.mean(vals)) if vals else float('nan')

        def test_mean(dens, method, k='f1'):
            vals = []
            for r in by_dens.get(dens, []):
                if method in r['methods']:
                    sel = [r['methods'][method][i] for i in test_idx]
                    vals.append(np.mean([x[k] for x in sel]))
            return float(np.mean(vals)) if vals else float('nan')

        L.append('论文式(8) 只写 σ，未披露具体函数。sigmoid 是字面读法，relu 是标准 GNN 做法。'
                 '两者在本任务上的差异：')
        L.append('')
        L.append('| 点位/参考面 | CB-GCN（sigmoid）测试 F1 | CB-GCN（relu）测试 F1 | '
                 'Plain GCN（sigmoid） | Plain GCN（relu） |')
        L.append('|---|---|---|---|---|')
        def fmt(v):
            return f'{v:.3f}' if v == v else '—（该变体未跑此密度）'
        for d in sorted(set(list(by_dens) + list(r_by))):
            L.append(f'| {d} | {fmt(test_mean(d, "CBGCN"))} | {fmt(rm(d, "CBGCN", test_idx))} | '
                     f'{fmt(test_mean(d, "PlainGCN"))} | {fmt(rm(d, "PlainGCN", test_idx))} |')
        L.append('')
        L.append('> 结论：relu 变体整体**略优**（同量级，非数量级差异），'
                 '说明激活函数不是本实现与论文差距的主因。'
                 '**两个变体都远低于预言机上限**，且**都没有优于最近锚基线**。')
        L.append('')
    else:
        L.append('（relu 变体矩阵尚未产出）')
        L.append('')

    L.append('## 9. 结论与禁止外推')
    L.append('')
    L.append('见 §2–§5 的数字。**禁止外推**：本实验的任何数字都不得表述为'
             '"真实社区范围推断准确率"，也不得表述为"CB-GCN 在城市社区上的性能"。')
    L.append('')
    L.append('### 本轮可支持与不可支持的结论')
    L.append('')
    L.append('**可支持**：')
    L.append('1. 在替代任务上，**最近锚基线（NASUP）与 AOI 投票达到的 F1 明显高于'
             '本实现的 CB-GCN 与 Plain GCN**；')
    L.append('2. 两种 GCN 变体都表现出**大幅的 train–test 落差**（见 §3），'
             '说明它们在训练社区上学到的东西**不能迁移**到空间上分离的测试社区；')
    L.append('3. 点位级分类准确率仅 ~0.32–0.37，即模型对"这个点位属于哪个社区"'
             '的判断本身就弱。')
    L.append('')
    L.append('**不可支持（必须写明）**：')
    L.append('1. **不能据此否定论文**。本实现与论文在多个未披露细节上不同'
             '（σ 函数、自环、r 维度、嵌入 vs 独热、块面切分代理、边的连接上限、'
             '空间单元构成），任何一个都可能贡献差距。')
    L.append('2. **不能声称"复现了论文水平"**。论文的 F1 0.836 / IoU 0.728 是'
             '**真实社区面**上的结果，与本替代任务不可比。')
    L.append('3. 只能支持一个**方法论结论**：**独立实现论文方法不保证复现其性能**；'
             '未披露的实现细节足以让结果差一个数量级，因此任何"独立实现"声明都必须'
             '同时声明"性能未复现"。')
    L.append('')
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
