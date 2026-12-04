# CGKB 证据约束推理层 · P6 确定性基线 v2 投送（2026-12-04，round 2）

**投送目的**：针对 2026-12-04 独立复审（`20261204-gpt-review-inference-baseline.md`）四项裁决，逐项收口后**重跑 + 重写报告**，请你对修正结果做 round-2 复审并给出 APPROVED 或剩余问题清单。

**修正方式**：不推翻 P6、不新增复杂模块；按裁决修改规则执行语义与报告口径，重跑确定性基线（新 run `20261204T085853Z`），重写「能报 / 不能报」报告为两轴口径。

**硬约束（本轮仍适用）**：
- 无人工真值集；禁任何"精度 / 准确率 / 召回率 / 置信度 / 概率"口径；只允许推导链完整率、弃权率、覆盖率、稳定性、可复现性。
- 冻结层**只读**：推理运行前后冻结工件 sha256 不变；产物不写回 entities / relation_status / observation_status。
- 行政证据等级是**序数**（A>B>C>D），结论等级取前提 min-closure，再与规则 cap、来源族 cap 取最小。
- 前提缺失/冲突 → 必须弃权（ABSTAIN），不输出弱结论。
- 排序用确定性词典序（证据等级 → 推导链完整性 → 来源族多样性 → 必要前提满足 → 冲突状态 → 规则覆盖）。

## 一、对四项裁决的修正对照

| 裁决 # | 复审意见 | 修正落点 | 修正后状态 |
|---|---|---|---|
| #1 报告口径 | 两轴：RB-001 可推断性 × RC-001 名称时间线；MUST_REMAIN_UNRESOLVED 归入「可报告弃权结论、不得作实体判断」一侧 | 报告重写为两轴（报告 §一 / §二 / §三 / §四）；移除「29 覆盖 15 上界」表述 | 已修正：报告分两章，8 社区轴一 MUST_REMAIN_UNRESOLVED、轴二有名称时间线 |
| #2 首匹配生效 | RB-001 条件顺序求值，第一个匹配立即终止；8 社区各仅一条 MUST_REMAIN_UNRESOLVED（cond-2） | `rules.py` apply_rule step4 仅 `matched[0]` 产出链并终止；§1.1 表 TRUE 行改为「产出结论链并立即终止」 | 已修正：8 社区各 1 链（cond-2 MUST_REMAIN_UNRESOLVED），无双结论 |
| #3 15 正式对象 | P6-Core（15 行政对象，计入 DoD）+ P6-Extended（14，标记 EXTENDED_SCOPE，不计入） | `_scope_of(entity)` 按实体层划分；每条链带 `scope` 字段 | 已修正：P6-Core(15)=4/9/2，P6-Extended(14)=8 MUST_REMAIN_UNRESOLVED+6 PARTIALLY_INFERABLE |
| #4 链身份 | 推导链身份 = `rule_id + matched_condition_id + conclusion` | `to_proof_chain` 输出增加 `matched_condition_id`（`cond-{索引}`，1 基） | 已修正：每条链带 matched_condition_id，37 链各一 |
| #1 附加 | IN14 去重键 `(predicate, grade, frozenset(premise_ids))` 与首匹配是否矛盾 | 首匹配保证每实体一链（唯一性）；IN14 在链级清理重复工件；两不同层 | 已澄清：两机制并存，不矛盾 |

## 二、修正后运行摘要

- run_id: `20261204T085853Z`，run_status: `VALID`（14 门禁 IN01–IN14 全过，反事实 P01–P07 全过，6 件冻结工件哈希运行前后不变）
- 规则: RB-001（INFERABILITY_GRADE）+ RC-001（NAME_FORM_TIMELINE）
- 数据来源: `r12-entity-status-ledger-v3.4.json`（冻结层，只读加载）
- 覆盖矩阵: RB-001 n_chains=37（29 实体首匹配各 1 链 + 8 社区 RC-001 链）；RC-001 n_matched=8 / n_abstained=21 / n_entities_covered=29
- **RB-001 实体级分布**（首匹配后）: INFERABLE=4、PARTIALLY_INFERABLE=15、MUST_REMAIN_UNRESOLVED=10（共 29 实体）
- **RB-001 P6 划分**: P6-Core(15) = INFERABLE=4 / PARTIALLY_INFERABLE=9 / MUST_REMAIN_UNRESOLVED=2；P6-Extended(14) = INFERABLE=0 / PARTIALLY_INFERABLE=6 / MUST_REMAIN_UNRESOLVED=8
- **RC-001**: 8 个 CURRENT_COUNTERPART_ENTITY 社区有名称时间线结论，21 实体 MISSING_FEATURE 弃权
- 反事实: P01–P07 全过（删前提 → 该链失效；等级单调；输入顺序无关）
- 冻结 6 件工件哈希: 运行前后 6/6 字节级相同
- IN08: chains.json 等 5 件产物 + report.md 两次运行字节哈希一致
- IN10: 冻结 6 件工件哈希运行前后不变

## 三、产物清单（含 sha256）

| 文件 | sha256 |
|---|---|
| build-output/r12-inference/runs/20261204T085853Z/chains.json | 0416615fdc5363d3f2085d0bc710bb8920811386b64bb2153d40b3ac8750e13f |
| .../coverage-matrix.json | e27fe4755c35964df1f01ffe65acf017830da57170f9d067682f044f9d536c37 |
| .../abstentions.json | 02e475b1efd4bf83abcc5e416da05df557a23e6b53b9ad3c0e7ddbb8e12c218f |
| .../validation.json | 4b741a2d2135b41ca35cc1cdedbb8e2ac70cd4a348f4a280c2f53ce5073c61db |
| .../counterfactual.json | f6e2470296fc3b6f70615694a63ec1c634df1dff4009690156954d882c8e6452 |
| .../report.md | ff3d292940a3e772b198de2621e2dddfeb1f32a1951f6094d0aa052e7da2c4b6 |
| manifests/20261204T085853Z.manifest.json | （同 run_id） |

## 四、修正后「能报 / 不能报」报告全文

> 报告无精度 / 置信度措辞。两轴口径：轴一 RB-001 覆盖全部 29 实体；轴二 RC-001 仅 8 个社区有名称时间线、21 个弃权。

```
# CGKB 证据约束推理层 — 能报 / 不能报 报告（v2 两轴口径）

- **run_id**: `20261204T085853Z`
- **规则**: RB-001（INFERABILITY_GRADE, 可推断性分级）+ RC-001（NAME_FORM_TIMELINE, 名称形式时间线）
- **数据来源**: `r12-entity-status-ledger-v3.4.json`（冻结层, 只读加载）
- **确定性**: P6 纯确定性基线, 无 LLM 调用
- **报告口径**: 无精度 / 无置信度措辞; 排序用确定性词典序

## 一、概述

本报告采用**两轴**口径：轴一 RB-001 给出每个实体的确定性可推断性分级；轴二 RC-001 给出每个实体的名称形式时间线（仅部分实体可报）。两轴正交，互不推导。

### 1.1 两轴结果总览

| 轴 | 规则 | 口径 | 结果 |
|---|---|---|---|
| 轴一 · 可推断性 | RB-001 | 每个实体均有确定的 INFERABILITY_GRADE 结论，附完整推导链 | INFERABLE=4、PARTIALLY_INFERABLE=15、MUST_REMAIN_UNRESOLVED=10（共 29 链）|
| 轴二 · 名称时间线 | RC-001 | 仅身份可锚定的 CURRENT_COUNTERPART_ENTITY 社区有名称时间线；其余因账本缺 name_forms_by_snapshot 弃权 | 8 个实体有名称时间线、21 个实体弃权 MISSING_FEATURE |

### 1.2 P6-Core / P6-Extended 范围划分

按实体层（entity_layer）把 29 个正式对象划分为两个范围：

| **P6-Core**（正式队列对象） | CURRENT_ADMIN_ENTITY + HISTORICAL_ADMIN_ENTITY | 15 | INFERABLE=4、PARTIALLY_INFERABLE=9、MUST_REMAIN_UNRESOLVED=2 | 15 个全部弃权 MISSING_FEATURE |
| P6-Extended（扩展对象） | CURRENT_COUNTERPART_ENTITY + HISTORICAL_GEOMETRY_ENTITY | 14 | INFERABLE=0、PARTIALLY_INFERABLE=6、MUST_REMAIN_UNRESOLVED=8 | 8 个有名称时间线 + 6 个弃权 |

口径约定：P6-Core 的 15 个正式对象必须给出明确结论或清晰的弃权理由；P6-Extended 的 14 个对象允许运行并标记 `scope=P6_EXTENDED`，**不计入** 15 对象的 DoD 完成率。首匹配语义下，每个实体仅产出一条 RB-001 链（唯一性由首匹配保证；去重由 IN14 门禁在链级清理重复工件）。

## 二、能报（29 实体 — RB-001 INFERABILITY_GRADE 带完整推导链）

### 2.1 按结论签名 + P6 范围分组

**P6_CORE · 结论签名: INFERABLE**

- 新云山村|官渡镇（CURRENT_ADMIN_ENTITY）
- 永福村|永和镇（CURRENT_ADMIN_ENTITY）
- 清江村|社港镇（CURRENT_ADMIN_ENTITY）
- 蓝塘寺村|乔口镇（CURRENT_ADMIN_ENTITY）

**P6_CORE · 结论签名: PARTIALLY_INFERABLE**

- 云山村|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 云山村|横市镇（CURRENT_ADMIN_ENTITY）
- 华鑫市村|道林镇（CURRENT_ADMIN_ENTITY）
- 合金村|横市镇（CURRENT_ADMIN_ENTITY）
- 新安社区|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 桥港村|官渡镇（HISTORICAL_ADMIN_ENTITY）
- 福胜村|雨敞坪镇（CURRENT_ADMIN_ENTITY）
- 竹隐村|新港镇（HISTORICAL_ADMIN_ENTITY）
- 金屏村|跳马镇（HISTORICAL_ADMIN_ENTITY）

**P6_CORE · 结论签名: MUST_REMAIN_UNRESOLVED**

- 清江村|中和镇（CURRENT_ADMIN_ENTITY）
- 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）

**P6_EXTENDED · 结论签名: PARTIALLY_INFERABLE**

- 兴联村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 新安寺村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 新源村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 植基村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

**P6_EXTENDED · 结论签名: MUST_REMAIN_UNRESOLVED**

- 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）
- 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

### 2.2 逐实体完整推导链

#### 云山村|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

> 云山村/官渡镇 的 INFERABILITY_GRADE：云山村|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-01, C-YS-05
- 前提等级 (premise_grades): C-YS-01=B, C-YS-05=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-01, C-YS-05
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-01 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-05 经 T02 推出 INFERABILITY_GRADE

#### 云山村|横市镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

> 云山村/横市镇 的 INFERABILITY_GRADE：云山村|横市镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-YS2-01
- 前提等级 (premise_grades): C-YS2-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-YS2-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS2-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 兴联村|新港镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 兴联村/新港镇 的 INFERABILITY_GRADE：兴联村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 兴联社区/秀峰街道 的 INFERABILITY_GRADE：兴联社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 华鑫市村|道林镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

> 华鑫市村/道林镇 的 INFERABILITY_GRADE：华鑫市村|道林镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-HX-01
- 前提等级 (premise_grades): C-HX-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-HX-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-HX-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 合金村|横市镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

> 合金村/横市镇 的 INFERABILITY_GRADE：合金村|横市镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-HJ-02
- 前提等级 (premise_grades): C-HJ-02=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-HJ-02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-HJ-02 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 新云山村|官渡镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

> 新云山村/官渡镇 的 INFERABILITY_GRADE：新云山村|官渡镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

- 前提 (premise_ids): C-YS-03, C-XYS-02
- 前提等级 (premise_grades): C-YS-03=C, C-XYS-02=B
- 证据 (evidence_ids): D03-CURRENT, OE-04
- 最小支持集 (minimal_support_set): C-YS-03, C-XYS-02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, PROVINCIAL_LIST_2021_2022=B
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-03 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-XYS-02 经 OE-04 推出 INFERABILITY_GRADE

#### 新安寺村|新港镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 新安寺村/新港镇 的 INFERABILITY_GRADE：新安寺村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 新安寺社区/青竹湖街道 的 INFERABILITY_GRADE：新安寺社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 新安社区|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

> 新安社区/官渡镇 的 INFERABILITY_GRADE：新安社区|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-07, C-YS-07-T02
- 前提等级 (premise_grades): C-YS-07=B, C-YS-07-T02=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-07, C-YS-07-T02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-07 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-07-T02 经 T02 推出 INFERABILITY_GRADE

#### 新源村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 新源村/青竹湖镇 的 INFERABILITY_GRADE：新源村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 新源社区/青竹湖街道 的 INFERABILITY_GRADE：新源社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 桥港村|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

> 桥港村/官渡镇 的 INFERABILITY_GRADE：桥港村|官渡镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=B）

- 前提 (premise_ids): C-YS-06, C-YS-06-T02
- 前提等级 (premise_grades): C-YS-06=B, C-YS-06-T02=C
- 证据 (evidence_ids): OE-01, T02
- 最小支持集 (minimal_support_set): C-YS-06, C-YS-06-T02
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): PROVINCIAL_AGENCY_PUBLICATION=B, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-YS-06 经 OE-01 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-YS-06-T02 经 T02 推出 INFERABILITY_GRADE

#### 植基村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 植基村/青竹湖镇 的 INFERABILITY_GRADE：植基村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 植基社区/青竹湖街道 的 INFERABILITY_GRADE：植基社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 永福村|永和镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

> 永福村/永和镇 的 INFERABILITY_GRADE：永福村|永和镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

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

#### 清江村|中和镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-1

> 清江村/中和镇 的 INFERABILITY_GRADE：清江村|中和镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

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

#### 清江村|社港镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

> 清江村/社港镇 的 INFERABILITY_GRADE：清江村|社港镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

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

#### 福胜村|雨敞坪镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

> 福胜村/雨敞坪镇 的 INFERABILITY_GRADE：福胜村|雨敞坪镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-FS-01
- 前提等级 (premise_grades): C-FS-01=C
- 证据 (evidence_ids): D03-CURRENT
- 最小支持集 (minimal_support_set): C-FS-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-FS-01 经 D03-CURRENT 推出 INFERABILITY_GRADE

#### 竹隐村|新港镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

> 竹隐村/新港镇 的 INFERABILITY_GRADE：竹隐村|新港镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-ZY-01, C-ZY-03
- 前提等级 (premise_grades): C-ZY-01=C, C-ZY-03=C
- 证据 (evidence_ids): SNAPSHOT-2009, T02
- 最小支持集 (minimal_support_set): C-ZY-01, C-ZY-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-ZY-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-03 经 T02 推出 INFERABILITY_GRADE

#### 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 竹隐社区/秀峰街道 的 INFERABILITY_GRADE：竹隐社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-1

> 繁荣村/坝塘镇 的 INFERABILITY_GRADE：繁荣村|坝塘镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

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

#### 蓝塘寺村|乔口镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

> 蓝塘寺村/乔口镇 的 INFERABILITY_GRADE：蓝塘寺村|乔口镇 的可推断性分级为 INFERABLE（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=B）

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

#### 金屏村|跳马镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

> 金屏村/跳马镇 的 INFERABILITY_GRADE：金屏村|跳马镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=是，观察状态=OBSERVED_HISTORICALLY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

- 前提 (premise_ids): C-JP-H1, C-JP-03
- 前提等级 (premise_grades): C-JP-H1=C, C-JP-03=C
- 证据 (evidence_ids): BAIKE-JP, T02
- 最小支持集 (minimal_support_set): C-JP-H1, C-JP-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): BAIKE_SECONDARY_CITATION=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-JP-H1 经 BAIKE-JP 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-03 经 T02 推出 INFERABILITY_GRADE

#### 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 金屏社区/跳马镇 的 INFERABILITY_GRADE：金屏社区|跳马镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 金盆丘村/青竹湖镇 的 INFERABILITY_GRADE：金盆丘村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 金盆丘社区/青竹湖街道 的 INFERABILITY_GRADE：金盆丘社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

#### 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `PARTIALLY_INFERABLE` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

> 霞凝村/青竹湖镇 的 INFERABILITY_GRADE：霞凝村|青竹湖镇 的可推断性分级为 PARTIALLY_INFERABLE（身份佐证=否，观察状态=OBSERVED_IN_T02_GEOMETRY_ONLY，几何状态=T02_SURFACE_ONLY，最高前提等级=C）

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

#### 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 结论 `MUST_REMAIN_UNRESOLVED` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-2

> 霞凝社区/青竹湖街道 的 INFERABILITY_GRADE：霞凝社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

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

## 三、名称时间线可报（RC-001，8 个 CURRENT_COUNTERPART_ENTITY 社区）

以下实体账本含 `name_forms_by_snapshot`，RC-001 给出名称形式时间线结论（`NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT`）。注意：这些实体在轴一 RB-001 上均为 MUST_REMAIN_UNRESOLVED（身份无法锚定），两轴结论正交。

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 兴联社区/秀峰街道 的 ADMIN_UNIT_NAME_PRESENT_AT：兴联社区|秀峰街道：名称形式「兴联社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：兴联社区）

- 前提 (premise_ids): C-兴联村-01
- 前提等级 (premise_grades): C-兴联村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-兴联村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-兴联村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-兴联村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-兴联村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-兴联村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 新安寺社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：新安寺社区|青竹湖街道：名称形式「新安寺社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：新安寺社区）

- 前提 (premise_ids): C-新安寺村-01
- 前提等级 (premise_grades): C-新安寺村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新安寺村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-新安寺村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新安寺村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新安寺村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新安寺村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 新源社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：新源社区|青竹湖街道：名称形式「新源社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：新源社区）

- 前提 (premise_ids): C-新源村-01
- 前提等级 (premise_grades): C-新源村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新源村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-新源村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新源村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新源村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-新源村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 植基社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：植基社区|青竹湖街道：名称形式「植基社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：植基社区）

- 前提 (premise_ids): C-植基村-01
- 前提等级 (premise_grades): C-植基村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-植基村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-植基村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-植基村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-植基村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-植基村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 竹隐社区/秀峰街道 的 ADMIN_UNIT_NAME_PRESENT_AT：竹隐社区|秀峰街道：名称形式「竹隐社区」在快照年份 2019、2020、2021 出现（该快照观察到的名称形式：竹隐社区）

- 前提 (premise_ids): C-ZY-04
- 前提等级 (premise_grades): C-ZY-04=C
- 证据 (evidence_ids): SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-ZY-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-ZY-04 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-ZY-04 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-ZY-04 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 金屏社区/跳马镇 的 ADMIN_UNIT_NAME_PRESENT_AT：金屏社区|跳马镇：名称形式「金屏社区」在快照年份 2019、2020、2021 出现（该快照观察到的名称形式：金屏社区）

- 前提 (premise_ids): C-JP-01
- 前提等级 (premise_grades): C-JP-01=C
- 证据 (evidence_ids): SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-JP-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-JP-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-JP-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-JP-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 金盆丘社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：金盆丘社区|青竹湖街道：名称形式「金盆丘社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：金盆丘社区）

- 前提 (premise_ids): C-金盆丘村-01
- 前提等级 (premise_grades): C-金盆丘村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-金盆丘村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-金盆丘村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-金盆丘村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-金盆丘村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-金盆丘村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

**链** — 规则 `RC-001` · 结论 `NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

> 霞凝社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：霞凝社区|青竹湖街道：名称形式「霞凝社区」在快照年份 2009、2010、2011、2012、2013、2014、2015、2016、2017、2018、2019、2020、2021 出现（该快照观察到的名称形式：霞凝社区）

- 前提 (premise_ids): C-霞凝村-01
- 前提等级 (premise_grades): C-霞凝村-01=C
- 证据 (evidence_ids): SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-霞凝村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): C
- 来源族封顶 (source_family_caps): GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RC-001 由 C-霞凝村-01 经 SNAPSHOT-2009 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-霞凝村-01 经 SNAPSHOT-2019 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-霞凝村-01 经 SNAPSHOT-2020 推出 ADMIN_UNIT_NAME_PRESENT_AT
  - 规则 RC-001 由 C-霞凝村-01 经 SNAPSHOT-2021 推出 ADMIN_UNIT_NAME_PRESENT_AT

---

## 四、名称时间线不能报（RC-001，21 实体 MISSING_FEATURE）

以下实体账本不含 `name_forms_by_snapshot`，RC-001 因 `MISSING_FEATURE` 弃权，无名称时间线可报。这些实体在轴一 RB-001 上均有确定的可推断性分级（见第二节）。

- **云山村|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **云山村|横市镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **兴联村|新港镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED
- **华鑫市村|道林镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **合金村|横市镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **新云山村|官渡镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **新安寺村|新港镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED
- **新安社区|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **新源村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED
- **桥港村|官渡镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **植基村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED
- **永福村|永和镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **清江村|中和镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **清江村|社港镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **福胜村|雨敞坪镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **竹隐村|新港镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **繁荣村|坝塘镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **蓝塘寺村|乔口镇**（CURRENT_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **金屏村|跳马镇**（HISTORICAL_ADMIN_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_CORE
- **金盆丘村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED
- **霞凝村|青竹湖镇**（HISTORICAL_GEOMETRY_ENTITY）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=P6_EXTENDED

## 五、P6-Core / P6-Extended 判定明细

| 实体 | 层 | scope | RB-001 结论 | 条件 | RC-001 结论 |
|---|---|---|---|---|---|
| 云山村|官渡镇 | HISTORICAL_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 云山村|横市镇 | CURRENT_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-5 | ABSTAIN |
| 兴联村|新港镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 兴联社区|秀峰街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 华鑫市村|道林镇 | CURRENT_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-5 | ABSTAIN |
| 合金村|横市镇 | CURRENT_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-5 | ABSTAIN |
| 新云山村|官渡镇 | CURRENT_ADMIN_ENTITY | P6_CORE | INFERABLE | cond-3 | ABSTAIN |
| 新安寺村|新港镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 新安寺社区|青竹湖街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 新安社区|官渡镇 | HISTORICAL_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 新源村|青竹湖镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 新源社区|青竹湖街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 桥港村|官渡镇 | HISTORICAL_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 植基村|青竹湖镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 植基社区|青竹湖街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 永福村|永和镇 | CURRENT_ADMIN_ENTITY | P6_CORE | INFERABLE | cond-3 | ABSTAIN |
| 清江村|中和镇 | CURRENT_ADMIN_ENTITY | P6_CORE | MUST_REMAIN_UNRESOLVED | cond-1 | ABSTAIN |
| 清江村|社港镇 | CURRENT_ADMIN_ENTITY | P6_CORE | INFERABLE | cond-3 | ABSTAIN |
| 福胜村|雨敞坪镇 | CURRENT_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-5 | ABSTAIN |
| 竹隐村|新港镇 | HISTORICAL_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 竹隐社区|秀峰街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 繁荣村|坝塘镇 | CURRENT_ADMIN_ENTITY | P6_CORE | MUST_REMAIN_UNRESOLVED | cond-1 | ABSTAIN |
| 蓝塘寺村|乔口镇 | CURRENT_ADMIN_ENTITY | P6_CORE | INFERABLE | cond-3 | ABSTAIN |
| 金屏村|跳马镇 | HISTORICAL_ADMIN_ENTITY | P6_CORE | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 金屏社区|跳马镇 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 金盆丘村|青竹湖镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 金盆丘社区|青竹湖街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 霞凝村|青竹湖镇 | HISTORICAL_GEOMETRY_ENTITY | P6_EXTENDED | PARTIALLY_INFERABLE | cond-4 | ABSTAIN |
| 霞凝社区|青竹湖街道 | CURRENT_COUNTERPART_ENTITY | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |

## 六、注释（送 GPT 复审）

1. **首匹配语义（GPT ruling #2）**: 每个实体按条件顺序求值，第一个成立条件产出结论链并立即终止，故 8 个 CURRENT_COUNTERPART_ENTITY 社区各仅一条 RB-001 链（`MUST_REMAIN_UNRESOLVED`，条件 `cond-2`），不再同时产出 `PARTIALLY_INFERABLE` 链。计划 §1.1 表「TRUE → 继续」已订正为首匹配生效。
2. **链身份（GPT ruling #4）**: 推导链身份 = `rule_id + matched_condition_id + conclusion`；`matched_condition_id` 取 `cond-{条件索引}`（1 基），出现在每条链的 `matched_condition_id` 字段。
3. **P6 范围标记（GPT ruling #3）**: 每条链带 `scope` 字段（`P6_CORE` / `P6_EXTENDED`），由实体层决定；P6-Core 的 15 个正式对象计入 DoD，P6-Extended 的 14 个对象不计入。
4. **两轴正交**: 轴一 RB-001 覆盖全部 29 实体；轴二 RC-001 仅 8 个社区有名称时间线、21 个弃权。两轴结论不互相推导（如 8 社区：轴一 MUST_REMAIN_UNRESOLVED、轴二有名称时间线）。
5. **无精度 / 置信度措辞**: 本报告不含任何概率 / 置信度 / `confidence=0.x` 措辞；分级为确定性可推断性等级，非概率估计。

```

## 五、请复审的问题

1. 首匹配生效后，8 个 CURRENT_COUNTERPART_ENTITY 社区是否各仅一条 MUST_REMAIN_UNRESOLVED 链（无双结论）？
2. 两轴报告口径 + P6-Core/P6-Extended 划分是否满足裁决 #1 / #3？
3. 每条链带 matched_condition_id 是否满足裁决 #4？
4. 「29 覆盖 15 上界」表述是否已完全移除？
5. 是否还有其他语义问题需要收口？否则请给出 APPROVED。
