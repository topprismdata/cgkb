# 东城区 leave-anchor-out 稳定性评估（2026-11-28，自动化，无手工裁定）

**口径**：nearest-anchor 启发式对**自身**的鲁棒性。**非**对 D03 社区几何的精度；**不是**对真值的核验。D10 口径——任何候选标注 UNVERIFIED。

## 数据（2026-11-28 核实）

- 168 place=quarter 锚点（东城区，全部名含 社区；167 distinct names；1 duplicate = 安德路社区 ×2）
- 838 城市子单位（T02 街坊 + 86 编码名，fence-filtered 东城区）
  - **基线变更说明**：可行性 note（2026-11-28 初版）记 840 单位；2026-11-28 容差修复（buffer(1e-4) → buffer(0)/contains/1e-4）后 东城→西城 移动 2 单位 → 当前 **838**。L3 同名空间未变化。
- Baseline：每单位 nearest-anchor（欧氏距离，近似平面）

## Anchor-to-D03 匹配

168 anchors，对称包容（core ⊂ D03 或 D03 ⊂ core）+ qualifier-strip 恢复 → **167/168** 匹配 D03 社区；唯一未匹配 = 望坛新苑社区（substantive core 望坛 无 D03）。
Note 原文记 166/168（symmetric 164 + qualifier-strip 2）；本次 167 是因为 qualifier-strip 的 strip 变体更广（东/西/南/北/金/寒/冒），揭示 1 个额外命中——**本次 167 不取代 note 的 166，两者都保留**。
D03 社区方向：西园子社区、西河沿社区 无锚点（与 note 一致）。

## 非平凡指标

| 指标 | 值 |
|---|---|
| **n_i（cell(i) 大小）** | mean 4.99 / median 3.0 / max 26（南池子社区）/ **20 空邻域锚** |
| **碎片数（cell(i) 被几个邻居各吸收）** | mean 2.37 / max 6 / **1-碎片占 55/148 (37%)** / 2-碎片 28 / 3-碎片 33 / 4-碎片 20 / 5-碎片 11 / 6-碎片 1 |
| **单位重吸附位移**（cell(i) 单位移动到 j*） | mean 0.0036° ≈ 398 m（per-cell median）/ max 0.0081° ≈ 901 m（per-cell median）/ 最大单单位 0.0109° ≈ 1212 m |
| 邻域 anchor 间距（已知非单位位移，按注明为相邻锚距离） | 约 0.004 deg ≈ 0.5 km（与 unit displacement 同量级但含义不同） |
| Ripple（移除一锚 i 外 cell(i) 0 变化；i 邻域 n_i 增变化） | = n_i（由构造保证） |
| **Outside-neighborhood ripple** | **0 — sanity check（由构造保证，NOT 经验发现，不计入结论）** |

## 诚实结论

**n_i 分布**（mean 4.99 / max 26 / 20 空邻域）：与 note 的统计一致（mean 5.7 / max 26 / 20 空邻域），是该启发式对东城区当前锚设置的真实形状。

**碎片数**：37% 的 cell 单一邻居完整吸收（1 碎片）；41%（28/148 + 33/148 = 61/148）被 2-3 个邻居稀释；22%（20+11+1 = 32/148）被 ≥4 个吸收。**这是本评估中真实信息量的结构性质——锚密度高（167 锚点全社区名）使 cell 偏小，移除一站点后 cell(i) 被 2-3 个近邻分摊是 Voronoi 重分的预期形态，描述的是锚密度相对于 cell 大小，不是对该启发式可靠性的判断**。

**重吸附位移**：per-cell median ~0.4 km / 单单位 max ~1.2 km——邻域单位移动到近邻（~0.4 km），不致远。

**Ripple ≡ n_i / outside = 0**：由 Voronoi 构造保证（移除站点只影响其自身 cell），**不是对数据的经验发现**——不计入 WP7 第 7 节结论。

**20 空邻域锚**（note 记 20/168 零子单位）：与 feasibility note 一致；对 WP7 对标表处理为"不可用种子"。

## WP7 含义（第 7 节）

- 对标表列 "stability diagnostic" 字段：n_i 分布 + 碎片数分布 + 重吸附位移（非 ripple/outside 数字）
- 不宣称「复现京东」、不宣称社区几何推断；本项不作为真值 accuracy
- cell(i) 被多个邻居吸收是该启发式的结构性质（锚密度高 → cell 小 → 重分均值 2-3 碎片），不是精度分数、不作精度裁定

## 附带 sanity check（构造保证，不计入结论）

- Ripple（移除一锚 i）= n_i：移除后恰 n_i 个 cell(i) 单位改投（无论其他单位是否变化，i cell 内的都必然变）
- Outside-neighborhood ripple = 0：cell(i) 外单位不动（Voronoi 局部性的代数性质）

---

## 更正块（append-only，2026-12-02，GPT 独立方法论裁决后）

> 不删除上文任何历史主张，只标注失效状态。依据
> `kb/jd/reviews/20261201-gpt-review-cbgcn-methodology.md`。

1. **实验改名**：「leave-anchor-out 稳定性实验」→ **锚点缺失扰动实验**
   （Anchor Dropout Sensitivity Test）。它测的是**启发式自身对锚点缺失的敏感性**，
   **不是社区范围的正确性**，也不是"算法稳定"这种泛化说法。
2. **「Ripple ≡ n_i / outside = 0」保持"构造保证、不计入结论"的定位**——
   GPT 裁决明确认可该定位（"outside ripple 恒为 0，是算法的结构性性质，不是实验证明了算法稳定"）。
3. **新增必报指标：归属变动面积占比**（GPT 指定的新增项）。旧报告未测该项。
4. **口径更正（影响重吸附位移等距离量）**：旧实现直接在经纬度上算欧氏距离，
   并以「度×111」换算 km —— 在北京纬度（≈39.9°N）x 方向高估约 23%。
   现统一走局部等距投影（km）。因此**上文的位移量（398 m / 901 m / 1.2 km）
   属旧口径数值，需按修正口径重算**；重算结果见
   `reports/WP1-DATA-AUDIT-20261201.md`（长沙）与
   `reports/WP6-CBGCN-ALTERNATIVE-DATA-20261202.md`（替代任务实验）。
5. **结论不变的部分**：该实验**不构成 CB-GCN 独立实现**，不宣称社区几何推断，
   不作真值 accuracy —— 与 GPT 裁决一致。
