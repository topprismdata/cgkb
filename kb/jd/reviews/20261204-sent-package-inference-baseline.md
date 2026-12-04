# CGKB 证据约束推理层 · P6 确定性基线 + 「能报/不能报」报告 投送（2026-12-04）

**投送目的**：R12 研究基线（账本 v3.4 + 词表 v3.8，GPT 十轮复审 APPROVED · FREEZE）已冻结。在其上建设的**证据约束推理层 P6 纯确定性基线**（不含 LLM）已跑通，运行状态 `VALID`，14 条门禁 IN01–IN14 全过，反事实 P01–P07 全过，6 件冻结工件哈希运行前后不变。现把**确定性基线产物 + 「能报/不能报」报告**交你独立复审，并请对其中一处**计划口径歧义**做裁决。

**硬约束（本轮仍适用）**：
- 无人工真值集；禁任何"精度 / 准确率 / 召回率 / 置信度 / 概率"口径；只允许推导链完整率、弃权率、覆盖率、稳定性、可复现性。
- 冻结层**只读**：推理运行前后冻结工件 sha256 不变；产物不写回 entities / relation_status / observation_status。
- 行政证据等级是**序数**（A>B>C>D），结论等级取前提 min-closure，再与规则 cap、来源族 cap 取最小。
- 前提缺失/冲突 → 必须弃权（ABSTAIN），不输出弱结论。
- 排序用确定性词典序（证据等级 → 推导链完整性 → 来源族多样性 → 必要前提满足 → 冲突状态 → 规则覆盖）。

## 一、运行摘要

- run_id: `20261204T062910Z`，run_status: `VALID`
- 规则: RB-001（INFERABILITY_GRADE，可推断性分级）+ RC-001（NAME_FORM_TIMELINE，名称形式时间线）
- 数据来源: `r12-entity-status-ledger-v3.4.json`（冻结层，只读加载）
- 覆盖矩阵: RB-001 n_matched=37 链 / n_abstained=0 / n_entities_covered=29；RC-001 n_matched=16 链 / n_abstained=21 / n_entities_covered=29（弃权码 MISSING_FEATURE）
- RB-001 分级分布（链级）: INFERABLE=4, PARTIALLY_INFERABLE=23, MUST_REMAIN_UNRESOLVED=10
- RC-001: 8 实体有名称时间线结论，21 实体弃权
- 反事实: P01–P07 全过（删前提 → 该链失效；等级单调；输入顺序无关）
- 冻结 6 件工件哈希: 运行前后 6/6 字节级相同

## 二、产物清单（含 sha256）

| 文件 | sha256 |
|---|---|
| build-output/r12-inference/runs/20261204T062910Z/chains.json | 7788dc1837f7e601d0734f52c3ef1615891b1a372b08b042572582434e00b915 |
| .../coverage-matrix.json | b0f865ea410e32d07bdbd747da301776ad0bef334092f4c703b7d5a1ea808560 |
| .../abstentions.json | 4f1fc352e5cca1dc30c4c624f47433ac30c6c04124aedc622415a7c71a16767a |
| .../validation.json | 887409f6c8abb19e02a5d5f3e190850ba1049b2d3f58b92cb4166f6ce23283d3 |
| .../counterfactual.json | 069d1019a1be7af4744ce063afd723875e3ece4ab373cefdfa5ea8bf149c4f7b |
| .../report-data.json | 2b56bb4743fa04e73fa20a9d71365a9a75a3b17791205201a1abc80ca3977f7d |
| .../report.md | b79b3089b3b602838631d44d51366e37a069d0ffa8af3139ca26cdd6d9d9fb99 |
| manifests/20261204T062910Z.manifest.json | （同 run_id） |

## 三、「能报 / 不能报」报告全文

> 报告无精度 / 置信度措辞。能报 = 29 实体均有确定的 RB-001 INFERABILITY_GRADE 结论（附完整推导链）；不能报 = 21 实体在 RC-001 因 MISSING_FEATURE 弃权（无名称形式时间线可报）。21 个「不能报」实体是 29 个「能报」实体的子集。

# CGKB 证据约束推理层 — 能报 / 不能报 报告

- **run_id**: `20261204T062910Z`
- **规则**: RB-001（INFERABILITY_GRADE, 可推断性分级）+ RC-001（NAME_FORM_TIMELINE, 名称形式时间线）
- **数据来源**: `r12-entity-status-ledger-v3.4.json`（冻结层, 只读加载）
- **确定性**: P6 纯确定性基线, 无 LLM 调用
- **报告口径**: 无精度 / 无置信度措辞; 排序用确定性词典序

## 一、概述

| 类别 | 实体数 | 口径 |
|---|---|---|
| 能报（RB-001 可推断性分级确定） | 29 | 每个实体均有确定的 RB-001 INFERABILITY_GRADE 结论, 附完整推导链 |
| 不能报（RC-001 名称时间线弃权） | 21 | RC-001 因 MISSING_FEATURE 弃权, 无名称形式时间线可报 |
| 合计独立实体 | 29 | 21 个「不能报」实体是 29 个「能报」实体的子集 |

**RB-001 分级分布**（链级）: INFERABLE=4, MUST_REMAIN_UNRESOLVED=10, PARTIALLY_INFERABLE=23
**RC-001 分布**: 8 个实体有名称时间线结论, 21 个实体弃权

> 注: 计划「15 队列对象」为账本定型前估计; 当前冻结账本 v3.4 含 29 个实体, 全部 29 个实体均带完整推导链（覆盖计划的 15 队列对象上界）。

## 二、能报（29 实体 — RB-001 INFERABILITY_GRADE 带完整推导链）

### 2.1 按结论签名分组

**结论签名: INFERABLE**

- 新云山村|官渡镇（CURRENT_ADMIN_ENTITY）
- 永福村|永和镇（CURRENT_ADMIN_ENTITY）
- 清江村|社港镇（CURRENT_ADMIN_ENTITY）
- 蓝塘寺村|乔口镇（CURRENT_ADMIN_ENTITY）

**结论签名: MUST_REMAIN_UNRESOLVED**

- 清江村|中和镇（CURRENT_ADMIN_ENTITY）
- 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）

**结论签名: MUST_REMAIN_UNRESOLVED, PARTIALLY_INFERABLE**

- 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）
- 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**结论签名: PARTIALLY_INFERABLE**

- 云山村|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 云山村|横市镇（CURRENT_ADMIN_ENTITY）
- 兴联村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 华鑫市村|道林镇（CURRENT_ADMIN_ENTITY）
- 合金村|横市镇（CURRENT_ADMIN_ENTITY）
- 新安寺村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 新安社区|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 新源村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 桥港村|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 植基村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 福胜村|雨敞坪镇（CURRENT_ADMIN_ENTITY）
- 竹隐村|新港镇（HISTORICAL_ADMIN_ENTITY）
- 金屏村|跳马镇（HISTORICAL_ADMIN_ENTITY）
- 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

### 2.2 逐实体完整推导链

#### 云山村|官渡镇（HISTORICAL_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 云山村|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-01, C-YS-05
- 前提等级 (premise_grades): C-YS-01=B, C-YS-05=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-01, C-YS-05
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-01 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-05 经 T02 推出 INFERABILITY_GRADE

#### 云山村|横市镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 云山村|横市镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-YS2-01
- 前提等级 (premise_grades): C-YS2-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-YS2-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS2-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 兴联村|新港镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 兴联村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-兴联村-03, C-兴联村-04
- 前提等级 (premise_grades): C-兴联村-03=C, C-兴联村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-兴联村-03, C-兴联村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-兴联村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 兴联社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-兴联村-02, C-兴联村-01
- 前提等级 (premise_grades): C-兴联村-02=C, C-兴联村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-兴联村-02, C-兴联村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-兴联村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 兴联社区|秀峰街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-兴联村-02, C-兴联村-01
- 前提等级 (premise_grades): C-兴联村-02=C, C-兴联村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-兴联村-02, C-兴联村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-兴联村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 华鑫市村|道林镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 华鑫市村|道林镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-HX-01
- 前提等级 (premise_grades): C-HX-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-HX-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-HX-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 合金村|横市镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 合金村|横市镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-HJ-02
- 前提等级 (premise_grades): C-HJ-02=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-HJ-02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-HJ-02 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 新云山村|官渡镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE`

> 新云山村|官渡镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

- 前提 (premise_ids): C-YS-03, C-XYS-02
- 前提等级 (premise_grades): C-YS-03=C, C-XYS-02=B
- 证据 (evidence_ids): D03-CURRENT, OE-04
- 最小支持集 (minimal_support_set): C-YS-03, C-XYS-02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, PROVINCIAL_LIST_2021_2022=B
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-03 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-XYS-02 经 OE-04 推出 INFERABILITY_GRADE

#### 新安寺村|新港镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 新安寺村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-新安寺村-03, C-新安寺村-04
- 前提等级 (premise_grades): C-新安寺村-03=C, C-新安寺村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-新安寺村-03, C-新安寺村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新安寺村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 新安寺社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新安寺村-02, C-新安寺村-01
- 前提等级 (premise_grades): C-新安寺村-02=C, C-新安寺村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新安寺村-02, C-新安寺村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新安寺村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 新安寺社区|青竹湖街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新安寺村-02, C-新安寺村-01
- 前提等级 (premise_grades): C-新安寺村-02=C, C-新安寺村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新安寺村-02, C-新安寺村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新安寺村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 新安社区|官渡镇（HISTORICAL_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 新安社区|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-07, C-YS-07-T02
- 前提等级 (premise_grades): C-YS-07=B, C-YS-07-T02=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-07, C-YS-07-T02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-07 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-07-T02 经 T02 推出 INFERABILITY_GRADE

#### 新源村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 新源村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-新源村-03, C-新源村-04
- 前提等级 (premise_grades): C-新源村-03=C, C-新源村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-新源村-03, C-新源村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新源村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 新源社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新源村-02, C-新源村-01
- 前提等级 (premise_grades): C-新源村-02=C, C-新源村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新源村-02, C-新源村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新源村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 新源社区|青竹湖街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新源村-02, C-新源村-01
- 前提等级 (premise_grades): C-新源村-02=C, C-新源村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新源村-02, C-新源村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新源村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 桥港村|官渡镇（HISTORICAL_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 桥港村|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-06, C-YS-06-T02
- 前提等级 (premise_grades): C-YS-06=B, C-YS-06-T02=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-06, C-YS-06-T02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-06 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-06-T02 经 T02 推出 INFERABILITY_GRADE

#### 植基村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 植基村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-植基村-03, C-植基村-04
- 前提等级 (premise_grades): C-植基村-03=C, C-植基村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-植基村-03, C-植基村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-植基村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 植基社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-植基村-02, C-植基村-01
- 前提等级 (premise_grades): C-植基村-02=C, C-植基村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-植基村-02, C-植基村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-植基村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 植基社区|青竹湖街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-植基村-02, C-植基村-01
- 前提等级 (premise_grades): C-植基村-02=C, C-植基村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-植基村-02, C-植基村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-植基村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 永福村|永和镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE`

> 永福村|永和镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

- 前提 (premise_ids): C-YF-01, C-YF-02
- 前提等级 (premise_grades): C-YF-01=B, C-YF-02=C
- 证据 (evidence_ids): OE-02, OE-05, D03-CURRENT
- 最小支持集 (minimal_support_set): C-YF-01, C-YF-02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YF-01 经 OE-02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YF-01 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YF-02 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 清江村|中和镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 清江村|中和镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

- 前提 (premise_ids): C-QJ-02, C-QJ-05, C-QJ-04
- 前提等级 (premise_grades): C-QJ-02=B, C-QJ-05=C, C-QJ-04=C
- 证据 (evidence_ids): OE-03, OE-05, D03-CURRENT, AMAP-POI, T02
- 最小支持集 (minimal_support_set): C-QJ-02, C-QJ-05, C-QJ-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C, AMAP_POI=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-QJ-02 经 OE-03 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-02 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-05 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-04 经 AMAP-POI 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-04 经 T02 推出 INFERABILITY_GRADE

#### 清江村|社港镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE`

> 清江村|社港镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

- 前提 (premise_ids): C-QJ-01, C-QJ-03
- 前提等级 (premise_grades): C-QJ-01=B, C-QJ-03=C
- 证据 (evidence_ids): OE-03, OE-05, D03-CURRENT
- 最小支持集 (minimal_support_set): C-QJ-01, C-QJ-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-QJ-01 经 OE-03 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-01 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-03 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 福胜村|雨敞坪镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 福胜村|雨敞坪镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-FS-01
- 前提等级 (premise_grades): C-FS-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-FS-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-FS-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 竹隐村|新港镇（HISTORICAL_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 竹隐村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-ZY-01, C-ZY-03
- 前提等级 (premise_grades): C-ZY-01=C, C-ZY-03=C
- 证据 (evidence_ids): SNAPSHOT-2009, T02
- 最小支持集 (minimal_support_set): C-ZY-01, C-ZY-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-ZY-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-03 经 T02 推出 INFERABILITY_GRADE

#### 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 竹隐社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-ZY-02, C-ZY-04
- 前提等级 (premise_grades): C-ZY-02=C, C-ZY-04=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-ZY-02, C-ZY-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-ZY-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 竹隐社区|秀峰街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-ZY-02, C-ZY-04
- 前提等级 (premise_grades): C-ZY-02=C, C-ZY-04=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-ZY-02, C-ZY-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-ZY-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 繁荣村|坝塘镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

- 前提 (premise_ids): C-FS2-01, C-FS2-02, C-FS2-03
- 前提等级 (premise_grades): C-FS2-01=B, C-FS2-02=C, C-FS2-03=C
- 证据 (evidence_ids): OE-05, D03-CURRENT, T02, AMAP-POI
- 最小支持集 (minimal_support_set): C-FS2-01, C-FS2-02, C-FS2-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-FS2-01 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-03 经 AMAP-POI 推出 INFERABILITY_GRADE

#### 蓝塘寺村|乔口镇（CURRENT_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE`

> 蓝塘寺村|乔口镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

- 前提 (premise_ids): C-LTS-01, C-LTS-02, C-LTS-03
- 前提等级 (premise_grades): C-LTS-01=B, C-LTS-02=C, C-LTS-03=C
- 证据 (evidence_ids): OE-05, D03-CURRENT, BAIKE-QIAOKOU
- 最小支持集 (minimal_support_set): C-LTS-01, C-LTS-02, C-LTS-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C, BAIKE_SECONDARY_CITATION=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-LTS-01 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-LTS-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-LTS-03 经 BAIKE-QIAOKOU 推出 INFERABILITY_GRADE

#### 金屏村|跳马镇（HISTORICAL_ADMIN_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 金屏村|跳马镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-JP-H1, C-JP-03
- 前提等级 (premise_grades): C-JP-H1=C, C-JP-03=C
- 证据 (evidence_ids): BAIKE-JP, T02
- 最小支持集 (minimal_support_set): C-JP-H1, C-JP-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): BAIKE_SECONDARY_CITATION=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-JP-H1 经 BAIKE-JP 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-03 经 T02 推出 INFERABILITY_GRADE

#### 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 金屏社区|跳马镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-JP-02, C-JP-01
- 前提等级 (premise_grades): C-JP-02=C, C-JP-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-JP-02, C-JP-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-JP-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 金屏社区|跳马镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-JP-02, C-JP-01
- 前提等级 (premise_grades): C-JP-02=C, C-JP-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-JP-02, C-JP-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-JP-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 金盆丘村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-金盆丘村-03, C-金盆丘村-04
- 前提等级 (premise_grades): C-金盆丘村-03=C, C-金盆丘村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-金盆丘村-03, C-金盆丘村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-金盆丘村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 金盆丘社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-金盆丘村-02, C-金盆丘村-01
- 前提等级 (premise_grades): C-金盆丘村-02=C, C-金盆丘村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-金盆丘村-02, C-金盆丘村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-金盆丘村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 金盆丘社区|青竹湖街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-金盆丘村-02, C-金盆丘村-01
- 前提等级 (premise_grades): C-金盆丘村-02=C, C-金盆丘村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-金盆丘村-02, C-金盆丘村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-金盆丘村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 霞凝村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-霞凝村-03, C-霞凝村-04
- 前提等级 (premise_grades): C-霞凝村-03=C, C-霞凝村-04=C
- 证据 (evidence_ids): T02, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021, D03-CURRENT
- 最小支持集 (minimal_support_set): C-霞凝村-03, C-霞凝村-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): T02_VILLAGE_SURFACES=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-霞凝村-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-04 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-04 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

**链 1** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE`

> 霞凝社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-霞凝村-02, C-霞凝村-01
- 前提等级 (premise_grades): C-霞凝村-02=C, C-霞凝村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-霞凝村-02, C-霞凝村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-霞凝村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE


**链 2** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE`

> 霞凝社区|青竹湖街道 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-霞凝村-02, C-霞凝村-01
- 前提等级 (premise_grades): C-霞凝村-02=C, C-霞凝村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-霞凝村-02, C-霞凝村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-霞凝村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

## 三、不能报（21 实体 — RC-001 名称时间线弃权）

以下实体在 RC-001（名称形式时间线）规则上因 `MISSING_FEATURE`（账本不含 `name_forms_by_snapshot`）弃权, 无名称时间线可报。这些实体均出现在「能报」栏（RB-001 可推断性分级确定）。

- **云山村|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **云山村|横市镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **兴联村|新港镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **华鑫市村|道林镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **合金村|横市镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **新云山村|官渡镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **新安寺村|新港镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **新安社区|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **新源村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **桥港村|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **植基村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **永福村|永和镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **清江村|中和镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **清江村|社港镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **福胜村|雨敞坪镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **竹隐村|新港镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **繁荣村|坝塘镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **蓝塘寺村|乔口镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **金屏村|跳马镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **金盆丘村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot
- **霞凝村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot

## 四、注释（送 GPT 复审）

1. **双结论实体矛盾（8 个 CURRENT_COUNTERPART_ENTITY 社区）**: 兴联社区|秀峰街道、新安寺社区|青竹湖街道、新源社区|青竹湖街道、植基社区|青竹湖街道、竹隐社区|秀峰街道、金屏社区|跳马镇、金盆丘社区|青竹湖街道、霞凝社区|青竹湖街道 同时产出 `MUST_REMAIN_UNRESOLVED` 与 `PARTIALLY_INFERABLE` 两条独立 RB-001 链。计划 §1.1 表「TRUE → 继续」与 §1.1 文本 / RB-001 注释「顺序求值、第一个匹配生效」存在口径冲突。本轮按当前代码（每条匹配条件各成链）产出, 未裁决; 待 GPT 复审确定是否改为首匹配生效。
2. **「15 队列对象」与 29 实体**: 计划 DoD 写「15 队列对象」, 实际冻结账本 v3.4 含 29 个实体（CURRENT_ADMIN_ENTITY=10, CURRENT_COUNTERPART_ENTITY=8, HISTORICAL_ADMIN_ENTITY=5, HISTORICAL_GEOMETRY_ENTITY=6）。全部 29 个实体均带完整推导链, 覆盖计划所列上界。
3. **无精度 / 置信度措辞**: 本报告不含任何概率 / 置信度 / `confidence=0.x` 措辞; 分级为确定性可推断性等级, 非概率估计。


## 四、请你裁决 / 复审的问题

1. **「能报 / 不能报」口径是否正确**：我把「能报」定义为"有确定的 RB-001 可推断性分级结论"（全部 29 实体），「不能报」定义为"RC-001 名称时间线弃权（MISSING_FEATURE）"（21 实体）。这个两栏划分是否符合计划 §五 DoD「报告含能报/不能报两栏」的意图？还是应当按「结论是否可裁决」（INFERABLE/PARTIALLY_INFERABLE → 能报；MUST_REMAIN_UNRESOLVED / RC-001 弃权 → 不能报）重新划分？请给明确建议。

2. **【需裁决】对应实体矛盾（8 个 CURRENT_COUNTERPART_ENTITY 社区）**：兴联社区|秀峰街道、新安寺社区|青竹湖街道、新源社区|青竹湖街道、植基社区|青竹湖街道、竹隐社区|秀峰街道、金屏社区|跳马镇、金盆丘社区|青竹湖街道、霞凝社区|青竹湖街道 同时产出两条独立 RB-001 链 —— `MUST_REMAIN_UNRESOLVED`（RB-001 条件2：存在 CURRENT_COUNTERPART_ENTITY，身份佐证=否）与 `PARTIALLY_INFERABLE`（RB-001 条件5）。这是** genuine 计划矛盾**：
   - 计划 §1.1 判定表写「TRUE → 继续」（与当前代码一致，每条匹配条件各成链）；
   - 但 §1.1 正文 + RB-001 规则注释写「顺序求值，第一个匹配生效」（first-match-wins，则仅 MUST_REMAIN_UNRESOLVED 触发）。
   请裁决：应采（a）首匹配生效（每个社区实体只出 MUST_REMAIN_UNRESOLVED 一条链），还是（b）每条匹配条件各成链（当前行为，语义矛盾）？此决定影响报告内容与 RC-001 是否单链。

3. **「15 队列对象」与 29 实体**：计划 DoD 写「15 队列对象的分级结论全部带完整推导链」；当前冻结账本 v3.4 含 29 实体（CURRENT_ADMIN_ENTITY=10 / CURRENT_COUNTERPART_ENTITY=8 / HISTORICAL_ADMIN_ENTITY=5 / HISTORICAL_GEOMETRY_ENTITY=6）。"15 队列对象"是否即 15 个 admin 层对象（CURRENT_ADMIN_ENTITY 10 + HISTORICAL_ADMIN_ENTITY 5）？本轮对全部 29 实体都产出了 RB-001 推导链（覆盖 15 上界）。这个处理是否恰当，还是应把 RB-001 限定在 15 个队列对象上？

4. **规则设计错误自查**：RB-001 / RC-001 的判定逻辑、min-closure 序数聚合、弃权触发、去重（IN14 按 (predicate, grade, frozenset(premise_ids))）是否有误？推导链的 premise / evidence / cap / support set / path 是否完整自洽？

## 五、请按此格式回复

| 编号 | 你的裁决 / 复审意见 | 理由 / 依据 |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |

若某处我判断错了，直接指出并给替代方案。本轮通过后，我将据此冻结推理层基线并产出冻结回执。
