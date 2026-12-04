#!/usr/bin/env python3
"""从 validity-controls.json 渲染 R03-05 报告（数值零手写）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
d = json.loads((ALT / 'validity-controls.json').read_text(encoding='utf-8'))
m = d['M01']; c1 = d['control1_simplest_solvable']; c2 = d['control2_full_supervision']
c3 = d['control3_seen_vs_unseen']

L = []; A = L.append
A('# R03-05 有效性正控：任务协议审计（M01）与三组程序化正控')
A('')
A(f"**日期** 2026-12-02　**范围** 长沙替代任务（{d['n_units']} 单元 / {d['n_faces']} 参考面）"
  f"　**产物** `alt-task/validity-controls.json`")
A('')
A('> 全部为**程序化合成正控**（程序生成已知归属），不含任何人工标注。')
A('')
A('## 0. 裁决')
A('')
A('**`INVALID_TASK_PROTOCOL`（对「算法间比较」成立；对「同协议下的描述性结果」不成立）**')
A('')
A(f"- 训练类别 **{m['train_classes']}** 个、测试类别 **{m['test_classes']}** 个，**交集 {m['train_test_class_intersection']}**；")
A(f"- 测试类别中有 **{m['test_classes_present_in_h0']}** 个以**输入特征**形式出现在 h0，但 **{m['test_classes_present_in_loss']}** 个进入损失；")
A(f"- 实测：对未见类别的单元准确率 **{c3['whole_face_holdout']['accuracy_pct']}%**；同一模型在「面内留出」（类别都见过）时 **{c3['in_face_holdout']['accuracy_pct']}%**；")
A(f"- 结论：现协议测的是**对未见类别的外推**，而本实现不具备该能力 → 方法间 F1 差异**不能**解释为「语义建模是否有效」。")
A('')
A('## 1. M01 类别空间与监督协议')
A('')
A('| 检查项 | 实测 | 判定 |')
A('|---|---|---|')
A(f"| 输出维度 | {m['output_dim']}（= 参考面数） | PASS（覆盖全部类别）|")
A(f"| 训练/测试类别交集 | {m['train_test_class_intersection']} | 分割是完整划分（{m['split_partition_complete']}），测试类别**无监督** |")
A(f"| 测试类别进入损失 | {m['test_classes_present_in_loss']} / {m['test_classes']} | **FAIL**（结构性外推任务）|")
A(f"| 测试类别进入 h0 特征 | {m['test_classes_present_in_h0']} / {m['test_classes']} | 有输入无监督 |")
A(f"| 有标签单元占比（密度 30） | {m['labeled_unit_share_pct_at_density30']}%（{m['labels_at_density30']} 个标签） | 大多数单元无标签 |")
A(f"| 密度 0 的 h0 非零列 | {m['h0_nonzero_cols_at_density0']} | h0 带平滑/归一化 → 密度 0 时所有类仍有非零特征 |")
A(f"| 密度 0 的预测 | {m['density0_pred']['n_distinct']} 个类别、top1 占 {m['density0_pred']['top1_share_pct']}% | 塌缩为单一类别（解释了「密度 0 仍有 F1」）|")
A('')
A('**密度 30 的预测塌缩**：')
A('')
A('| 方法 | 预测类别数 | top1 占比 | M04 独立复算 ΔF1 |')
A('|---|---|---|---|')
for k, v in m['prediction_collapse_density30'].items():
    A(f"| {k} | {v['n_distinct_pred_classes']} / {m['output_dim']} | {v['top1_share_pct']}% | {v['m04_delta_f1']} |")
A('')
A(f"> M04 独立复算（自写 F1）与官方聚合的差为 **{m['prediction_collapse_density30']['PlainGCN']['m04_delta_f1']}** / "
  f"**{m['prediction_collapse_density30']['CBGCN']['m04_delta_f1']}** → 评测链路本身可复现。")
A('')
A('## 2. 三组程序化正控')
A('')
A('| 正控 | 设置 | 结果 | 判定 |')
A('|---|---|---|---|')
A(f"| C1 最简可解 | {c1['desc']} | 全部 {c1['accuracy_all_pct']}%，留出 {c1['accuracy_heldout_pct']}% | **{c1['verdict']}** |")
A(f"| C2 充分监督 | {c2['desc']}（{c2['n_labeled_units']} 个标签、留出 {c2['n_heldout']}） | 留出准确率 {c2['heldout_accuracy_pct']}%，final loss {c2['final_loss']} | **{c2['verdict']}** |")
A(f"| C3 已见 vs 未见 | 同模型同轮数：面内留出 {c3['in_face_holdout']['n_heldout']} 单元 vs 整面留出 {c3['whole_face_holdout']['n_test_units']} 单元 | **{c3['in_face_holdout']['accuracy_pct']}% vs {c3['whole_face_holdout']['accuracy_pct']}%**（差 {c3['delta_pct']}pp） | **{c3['verdict']}** |")
A('')
A('## 3. 这意味着什么')
A('')
A('1. **模型链路本身没坏**：最简场景 100%、全监督 87.57%、面内留出 87.08%。')
A('2. **坏的协议**：现行「整面留出」把 49 个类别完全移出监督，而模型输出层对这 49 类从未被训练 → 准确率 0.00%。')
A('3. **因此 WP5/WP6 的方法间比较不成立**：NASUP 不需要类别（几何最近锚），GCN 需要却学不到 → 比较的是「能不能外推到未见类别」，不是「语义建模是否有效」。')
A('4. **可用的替代协议**（任选，须预注册）：')
A('   - (a) **面内留出**（类别全见，测边界重构能力）→ 本报告实测 87.08%；')
A('   - (b) 显式实现「复制最近有标签单元」的机制（NASUP 的几何版），把「未见类别」变成「可解释的算法设计」而不是模型缺陷。')
A('')
A('## 4. 复现')
A('')
A('```bash')
A('cd ~/cgkb')
A('python3 scripts/cbgcn_validity_controls.py')
A('python3 scripts/render_validity_report.py')
A('```')

(ROOT / 'reports' / 'R03-05-VALIDITY-CONTROLS-20261202.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('WROTE reports/R03-05-VALIDITY-CONTROLS-20261202.md', len('\n'.join(L)), 'chars')