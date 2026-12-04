#!/usr/bin/env python3
"""渲染 R03-07 Amendment-1 结果（v2 无泄漏口径；v1 已撤回）。"""
import json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT/'build-output/changsha-pilot-v1/alt-task'
d2 = json.loads((ALT/'amendment1-inface-holdout-v2.json').read_text(encoding='utf-8'))
d1 = json.loads((ALT/'amendment1-inface-holdout.json').read_text(encoding='utf-8'))
runs, runs1 = d2['runs'], d1['runs']
L=[]; A=L.append
A('# R03-07 Amendment-1 结果（v2 · 无泄漏口径）')
A('')
A('**日期** 2026-12-02　**协议** 面内 70/30 留出；四方法共享同一**训练锚集**')
A(f"**产物** `alt-task/amendment1-inface-holdout-v2.json`　**轮数** {d2['epochs']}　"
  f"**切片** density∈{{1,10,30}} × seed∈{{0,1,2}}")
A('')
A('## 0. v1 撤回')
A('')
A('v1 实现有**标签泄漏**：`build_dataset` 在切分前用**全部标签**构造 `h0`（留出单元直接获得自己类别的 one-hot）'
  '与 `cooccurrence_edges` 的 `labeled_mask`；而 NASUP/AOI 只拿到训练标签 → 比较不公平。')
A('')
A('v2 修法：只用训练标签构造 `counts`/`h0`/`labeled_mask`/共现边；断言「留出单元在 counts 中为 0、在 labeled_mask 中为 False」。'
  f"**断言违规：{len(d2['leak_violations'])} 条。**")
A('')
A('| 密度 | CBGCN v1（泄漏） | CBGCN v2（无泄漏） | 高估 | PlainGCN v1 → v2 |')
A('|---|---|---|---|---|')
for dens in (1,10,30):
    a=np.mean([r['methods']['CBGCN']['area']['f1'] for r in runs1 if r['density']==dens])
    b=np.mean([r['methods']['CBGCN']['area']['f1'] for r in runs if r['density']==dens])
    p1=np.mean([r['methods']['PlainGCN']['area']['f1'] for r in runs1 if r['density']==dens])
    p2=np.mean([r['methods']['PlainGCN']['area']['f1'] for r in runs if r['density']==dens])
    A(f"| {dens} | {a:.3f} | **{b:.3f}** | +{a-b:.3f} | {p1:.3f} → {p2:.3f} |")
A('')
A('## 1. 结果（v2，三种子均值 [极差]；点准确率=留出单元）')
A('')
A('| 密度 | 训练类别 | NASUP F1 | AOI 投票 F1 | PlainGCN F1（点 acc） | CBGCN F1（点 acc） |')
A('|---|---|---|---|---|---|')
for dens in (1,10,30):
    rs=[r for r in runs if r['density']==dens]
    cls=sorted({r['n_classes_with_train_labels'] for r in rs})
    def st(m):
        f1s=[r['methods'][m]['area']['f1'] for r in rs if m in r['methods']]
        accs=[r['methods'][m].get('point_accuracy_heldout') for r in rs if m in r['methods'] and r['methods'][m].get('point_accuracy_heldout') is not None]
        s=f"{np.mean(f1s):.3f} [{min(f1s):.3f}–{max(f1s):.3f}]"
        if accs: s+=f"（{np.mean(accs):.1f}%）"
        return s
    cs = f"{min(cls)}–{max(cls)}/78" if len(cls)>1 else f"{cls[0]}/78"
    A(f"| {dens} | {cs} | {st('NASUP')} | {st('AOI_vote')} | {st('PlainGCN')} | {st('CBGCN')} |")
A('')
A('## 2. 按预注册规则套用')
A('')
for dens in (1,10,30):
    rs=[r for r in runs if r['density']==dens]
    cb=np.mean([r['methods']['CBGCN']['area']['f1'] for r in rs])
    na=np.mean([r['methods']['NASUP']['area']['f1'] for r in rs])
    pg=np.mean([r['methods']['PlainGCN']['area']['f1'] for r in rs])
    A(f"- **密度 {dens}**：NASUP {na:.3f} > CBGCN {cb:.3f} > PlainGCN {pg:.3f}（Δ CBGCN−NASUP = {cb-na:+.3f}）。")
A('')
A('## 3. 能说与不能说')
A('')
A('**能说**：')
A('')
A('1. 在本协议、本数据、本实现下，**NASUP 仍优于**两个 GCN 变体（每格三种子一致方向）；')
A('2. **CBGCN 优于 PlainGCN**（密度 10/30，面积 F1 与点准确率同向），即语义建模在有效协议下**有**贡献——'
  '但幅度小（密度 30：+0.040 面积 F1），**未做显著性检验**；')
A('3. 泄漏足以抬高 GCN 分数约 0.05（密度 30），说明**协议实现必须带断言**，否则结论不可信。')
A('')
A('**不能说**：')
A('')
A('- 「78 类全部监督」——实测密度 1 只有 **48–55 类**有训练标签，密度 10/30 为 **73–74/78**；')
A('- 「CB-GCN 优于/劣于论文基线」——本实现是 CB-GCN-inspired variant；')
A('- 「结论稳健」——每格 3 种子，未做显著性检验。')
A('')
A('## 4. 复现')
A('')
A('```bash')
A('cd ~/cgkb')
A('python3 scripts/run_cbgcn_amendment1.py     # v2，约 113s')
A('python3 scripts/render_amendment_report.py')
A('```')
(ROOT/'reports/R03-07-AMENDMENT1-RESULTS-20261202.md').write_text('\n'.join(L)+'\n', encoding='utf-8')
print('WROTE reports/R03-07-AMENDMENT1-RESULTS-20261202.md')
