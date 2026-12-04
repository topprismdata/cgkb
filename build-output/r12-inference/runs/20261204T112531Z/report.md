# CGKB 证据约束推理层 — 能报 / 不能报 报告（v2 两轴口径）

- **run_id**: `20261204T112531Z`
- **规则**: RB-001（INFERABILITY_GRADE, 可推断性分级）+ RC-001（NAME_FORM_TIMELINE, 名称形式时间线）
- **数据来源**: `r12-entity-status-ledger-v3.4.json`（冻结层, 只读加载）
- **确定性**: P6 纯确定性基线, 无 LLM 调用
- **报告口径**: 分级为确定性可推断性等级; 排序用确定性词典序

## 一、概述

本报告采用**两轴**口径：轴一 RB-001 给出每个实体的确定性可推断性分级；轴二 RC-001 给出每个实体的名称形式时间线（仅部分实体可报）。两轴正交，互不推导。

### 1.1 两轴结果总览

| 轴 | 规则 | 口径 | 结果 |
|---|---|---|---|
| 轴一 · 可推断性 | RB-001 | 每个实体均有确定的 INFERABILITY_GRADE 结论，附完整推导链 | INFERABLE=4、PARTIALLY_INFERABLE=15、MUST_REMAIN_UNRESOLVED=10（共 29 链）|
| 轴二 · 名称时间线 | RC-001 | 仅身份可锚定的 CURRENT_COUNTERPART_ENTITY 社区有名称时间线；其余因账本缺 name_forms_by_snapshot 弃权 | 8 个实体有名称时间线、21 个实体弃权 MISSING_FEATURE |

### 1.2 P6-Core / P6-Extended 范围划分

按实体层（entity_layer）把 29 个正式对象划分为两个范围：

| 范围 | 层构成 | 实体数 | RB-001 可推断性分级 | RC-001 名称时间线 |
|---|---|---|---|---|
| **P6-Core**（正式队列对象） | CURRENT_ADMIN_ENTITY + HISTORICAL_ADMIN_ENTITY | 15 | INFERABLE=4、PARTIALLY_INFERABLE=9、MUST_REMAIN_UNRESOLVED=2 | 15 个全部弃权 MISSING_FEATURE |
| P6-Extended（扩展对象） | CURRENT_COUNTERPART_ENTITY + HISTORICAL_GEOMETRY_ENTITY | 14 | INFERABLE=0、PARTIALLY_INFERABLE=6、MUST_REMAIN_UNRESOLVED=8 | 8 个有名称时间线 + 6 个弃权 |

口径约定：P6-Core 的 15 个正式对象必须给出明确结论或清晰的弃权理由；P6-Extended 的 14 个对象允许运行并标记 `scope=P6_EXTENDED`，**不计入** 15 对象的 DoD 完成率。首匹配语义下，每个实体仅产出一条 RB-001 链（唯一性由首匹配保证；去重由 IN14 门禁在链级清理重复工件）。

## 二、能报（19 实体 — RB-001 INFERABLE + PARTIALLY_INFERABLE 带完整推导链）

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

**P6_EXTENDED · 结论签名: PARTIALLY_INFERABLE**

- 兴联村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 新安寺村|新港镇（HISTORICAL_GEOMETRY_ENTITY）
- 新源村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 植基村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）
- 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）

### 2.2 逐实体完整推导链

#### 云山村|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `云山村/官渡镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `云山村/横市镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `兴联村/新港镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 华鑫市村|道林镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `华鑫市村/道林镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `合金村/横市镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `新云山村/官渡镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

- INFERABILITY_GRADE（结论类型）: INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `新安寺村/新港镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 新安社区|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `新安社区/官渡镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `新源村/青竹湖镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 桥港村|官渡镇（HISTORICAL_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `桥港村/官渡镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `植基村/青竹湖镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 永福村|永和镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `永福村/永和镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

- INFERABILITY_GRADE（结论类型）: INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 清江村|社港镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `清江村/社港镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

- INFERABILITY_GRADE（结论类型）: INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `福胜村/雨敞坪镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-5

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `竹隐村/新港镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 蓝塘寺村|乔口镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `蓝塘寺村/乔口镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-3

- INFERABILITY_GRADE（结论类型）: INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**1链** — 规则 `RB-001` · 实体 `金屏村/跳马镇` · 判定 `CANDIDATE` · scope=P6_CORE · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 金盆丘村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `金盆丘村/青竹湖镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

#### 霞凝村|青竹湖镇（HISTORICAL_GEOMETRY_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `霞凝村/青竹湖镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-4

- INFERABILITY_GRADE（结论类型）: PARTIALLY_INFERABLE
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

## 三、不能报（10 实体 — RB-001 MUST_REMAIN_UNRESOLVED，decision=ABSTAIN）

以下实体因 RB-001 触发 MUST_REMAIN_UNRESOLVED 条件，`decision=ABSTAIN`（abstain_code=MUST_REMAIN_UNRESOLVED），不进入能报结论。分两类：几何冲突（身份与任一 T02 村名面重叠）与对应体无独立身份证据（仅现势名录中的社区化后继名，无独立来源族证据）。

### 3.1 分组

**P6_CORE · MUST_REMAIN_UNRESOLVED (['清江村|中和镇', '繁荣村|坝塘镇'])**

- 清江村|中和镇（CURRENT_ADMIN_ENTITY）
- 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）

**P6_EXTENDED · MUST_REMAIN_UNRESOLVED (['兴联社区|秀峰街道', '新安寺社区|青竹湖街道', '新源社区|青竹湖街道', '植基社区|青竹湖街道', '竹隐社区|秀峰街道', '金屏社区|跳马镇', '金盆丘社区|青竹湖街道', '霞凝社区|青竹湖街道'])**

- 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）
- 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）
- 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）
- 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）

### 3.2 逐实体完整推导链

#### 兴联社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `兴联社区/秀峰街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 兴联社区/秀峰街道 的 INFERABILITY_GRADE：兴联社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-兴联村-02, C-兴联村-01
- 前提等级 (premise_grades): C-兴联村-02=C, C-兴联村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-兴联村-02, C-兴联村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-兴联村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-兴联村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 新安寺社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `新安寺社区/青竹湖街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 新安寺社区/青竹湖街道 的 INFERABILITY_GRADE：新安寺社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新安寺村-02, C-新安寺村-01
- 前提等级 (premise_grades): C-新安寺村-02=C, C-新安寺村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新安寺村-02, C-新安寺村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新安寺村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新安寺村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 新源社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `新源社区/青竹湖街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 新源社区/青竹湖街道 的 INFERABILITY_GRADE：新源社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-新源村-02, C-新源村-01
- 前提等级 (premise_grades): C-新源村-02=C, C-新源村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-新源村-02, C-新源村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-新源村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-新源村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 植基社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `植基社区/青竹湖街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 植基社区/青竹湖街道 的 INFERABILITY_GRADE：植基社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-植基村-02, C-植基村-01
- 前提等级 (premise_grades): C-植基村-02=C, C-植基村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-植基村-02, C-植基村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-植基村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-植基村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 清江村|中和镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `清江村/中和镇` · 判定 `ABSTAIN` · scope=P6_CORE · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 几何冲突（名称与几何不一致，明确排除于可推断之外）
> 清江村/中和镇 的 INFERABILITY_GRADE：清江村|中和镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

- 前提 (premise_ids): C-QJ-02, C-QJ-05, C-QJ-04
- 前提等级 (premise_grades): C-QJ-02=B, C-QJ-05=C, C-QJ-04=C
- 证据 (evidence_ids): OE-03, OE-05, D03-CURRENT, AMAP-POI, T02
- 最小支持集 (minimal_support_set): C-QJ-02, C-QJ-05, C-QJ-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C, AMAP_POI=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-QJ-02 经 OE-03 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-02 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-05 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-04 经 AMAP-POI 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-QJ-04 经 T02 推出 INFERABILITY_GRADE

#### 竹隐社区|秀峰街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `竹隐社区/秀峰街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 竹隐社区/秀峰街道 的 INFERABILITY_GRADE：竹隐社区|秀峰街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-ZY-02, C-ZY-04
- 前提等级 (premise_grades): C-ZY-02=C, C-ZY-04=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-ZY-02, C-ZY-04
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-ZY-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-ZY-04 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 繁荣村|坝塘镇（CURRENT_ADMIN_ENTITY）· scope=P6_CORE

**1链** — 规则 `RB-001` · 实体 `繁荣村/坝塘镇` · 判定 `ABSTAIN` · scope=P6_CORE · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 几何冲突（名称与几何不一致，明确排除于可推断之外）
> 繁荣村/坝塘镇 的 INFERABILITY_GRADE：繁荣村|坝塘镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=是，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=GEOMETRY_CONFLICT，最高前提等级=B）

- 前提 (premise_ids): C-FS2-01, C-FS2-02, C-FS2-03
- 前提等级 (premise_grades): C-FS2-01=B, C-FS2-02=C, C-FS2-03=C
- 证据 (evidence_ids): OE-05, D03-CURRENT, T02, AMAP-POI
- 最小支持集 (minimal_support_set): C-FS2-01, C-FS2-02, C-FS2-03
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): PROVINCIAL_LIST_2021_2022=B, D03_CURRENT_GAZETTEER=C, T02_VILLAGE_SURFACES=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-FS2-01 经 OE-05 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-03 经 T02 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-FS2-03 经 AMAP-POI 推出 INFERABILITY_GRADE

#### 金屏社区|跳马镇（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `金屏社区/跳马镇` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 金屏社区/跳马镇 的 INFERABILITY_GRADE：金屏社区|跳马镇 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-JP-02, C-JP-01
- 前提等级 (premise_grades): C-JP-02=C, C-JP-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-JP-02, C-JP-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-JP-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-JP-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 金盆丘社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `金盆丘社区/青竹湖街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 金盆丘社区/青竹湖街道 的 INFERABILITY_GRADE：金盆丘社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-金盆丘村-02, C-金盆丘村-01
- 前提等级 (premise_grades): C-金盆丘村-02=C, C-金盆丘村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-金盆丘村-02, C-金盆丘村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-金盆丘村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-金盆丘村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

#### 霞凝社区|青竹湖街道（CURRENT_COUNTERPART_ENTITY）· scope=P6_EXTENDED

**1链** — 规则 `RB-001` · 实体 `霞凝社区/青竹湖街道` · 判定 `ABSTAIN` · scope=P6_EXTENDED · 条件 cond-2

- INFERABILITY_GRADE（结论类型）: MUST_REMAIN_UNRESOLVED
- EVIDENCE_GRADE（证据等级）: NOT_EVIDENCE（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: ABSTAIN
- 弃权原因（abstain_reason）: 对应体无独立身份证据，无法确定现势对应实体
> 霞凝社区/青竹湖街道 的 INFERABILITY_GRADE：霞凝社区|青竹湖街道 的可推断性分级为 MUST_REMAIN_UNRESOLVED（身份佐证=否，观察状态=OBSERVED_IN_LATEST_SNAPSHOT，几何状态=NONE，最高前提等级=C）

- 前提 (premise_ids): C-霞凝村-02, C-霞凝村-01
- 前提等级 (premise_grades): C-霞凝村-02=C, C-霞凝村-01=C
- 证据 (evidence_ids): D03-CURRENT, SNAPSHOT-2009, SNAPSHOT-2019, SNAPSHOT-2020, SNAPSHOT-2021
- 最小支持集 (minimal_support_set): C-霞凝村-02, C-霞凝村-01
- 规则等级封顶 (rule_cap): C · 结果等级 (result_grade): NOT_EVIDENCE
- 来源族封顶 (source_family_caps): D03_CURRENT_GAZETTEER=C, GAZETTEER_SNAPSHOTS=C
- 推导路径 (derivation_path):
  - 规则 RB-001 由 C-霞凝村-02 经 D03-CURRENT 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2009 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2019 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2020 推出 INFERABILITY_GRADE
  - 规则 RB-001 由 C-霞凝村-01 经 SNAPSHOT-2021 推出 INFERABILITY_GRADE

## 四、名称时间线可报（RC-001，8 个 CURRENT_COUNTERPART_ENTITY 社区）

以下实体账本含 `name_forms_by_snapshot`，RC-001 给出名称形式时间线结论（`NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT`）。注意：这些实体在轴一 RB-001 上均为 MUST_REMAIN_UNRESOLVED（身份无法锚定），两轴结论正交。

**1链** — 规则 `RC-001` · 实体 `兴联社区/秀峰街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 兴联社区/秀峰街道 的 ADMIN_UNIT_NAME_PRESENT_AT：兴联社区|秀峰街道：名称形式「兴联社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：兴联社区）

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

**2链** — 规则 `RC-001` · 实体 `新安寺社区/青竹湖街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 新安寺社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：新安寺社区|青竹湖街道：名称形式「新安寺社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：新安寺社区）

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

**3链** — 规则 `RC-001` · 实体 `新源社区/青竹湖街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 新源社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：新源社区|青竹湖街道：名称形式「新源社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：新源社区）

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

**4链** — 规则 `RC-001` · 实体 `植基社区/青竹湖街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 植基社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：植基社区|青竹湖街道：名称形式「植基社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：植基社区）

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

**5链** — 规则 `RC-001` · 实体 `竹隐社区/秀峰街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**6链** — 规则 `RC-001` · 实体 `金屏社区/跳马镇` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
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

**7链** — 规则 `RC-001` · 实体 `金盆丘社区/青竹湖街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 金盆丘社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：金盆丘社区|青竹湖街道：名称形式「金盆丘社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：金盆丘社区）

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

**8链** — 规则 `RC-001` · 实体 `霞凝社区/青竹湖街道` · 判定 `CANDIDATE` · scope=P6_EXTENDED · 条件 cond-1

- INFERABILITY_GRADE（结论类型）: NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT
- EVIDENCE_GRADE（证据等级）: C（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）
- DECISION_STATUS（判定状态）: CANDIDATE
> 霞凝社区/青竹湖街道 的 ADMIN_UNIT_NAME_PRESENT_AT：霞凝社区|青竹湖街道：名称形式「霞凝社区」在快照年份 2009、2019、2020、2021 出现（该快照观察到的名称形式：霞凝社区）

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

## 五、名称时间线不能报（RC-001，21 实体 MISSING_FEATURE）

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

## 六、P6-Core / P6-Extended 判定明细

| 实体 | scope | INFERABILITY_GRADE | EVIDENCE_GRADE | DECISION_STATUS | RB-001 条件 | RC-001 结论 |
|---|---|---|---|---|---|---|
| 云山村|官渡镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 云山村|横市镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-5 | ABSTAIN |
| 兴联村|新港镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 兴联社区|秀峰街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 华鑫市村|道林镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-5 | ABSTAIN |
| 合金村|横市镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-5 | ABSTAIN |
| 新云山村|官渡镇 | P6_CORE | INFERABLE | C | CANDIDATE | cond-3 | ABSTAIN |
| 新安寺村|新港镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 新安寺社区|青竹湖街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 新安社区|官渡镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 新源村|青竹湖镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 新源社区|青竹湖街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 桥港村|官渡镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 植基村|青竹湖镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 植基社区|青竹湖街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 永福村|永和镇 | P6_CORE | INFERABLE | C | CANDIDATE | cond-3 | ABSTAIN |
| 清江村|中和镇 | P6_CORE | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-1 | ABSTAIN |
| 清江村|社港镇 | P6_CORE | INFERABLE | C | CANDIDATE | cond-3 | ABSTAIN |
| 福胜村|雨敞坪镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-5 | ABSTAIN |
| 竹隐村|新港镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 竹隐社区|秀峰街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 繁荣村|坝塘镇 | P6_CORE | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-1 | ABSTAIN |
| 蓝塘寺村|乔口镇 | P6_CORE | INFERABLE | C | CANDIDATE | cond-3 | ABSTAIN |
| 金屏村|跳马镇 | P6_CORE | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 金屏社区|跳马镇 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 金盆丘村|青竹湖镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 金盆丘社区|青竹湖街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |
| 霞凝村|青竹湖镇 | P6_EXTENDED | PARTIALLY_INFERABLE | C | CANDIDATE | cond-4 | ABSTAIN |
| 霞凝社区|青竹湖街道 | P6_EXTENDED | MUST_REMAIN_UNRESOLVED | NOT_EVIDENCE | ABSTAIN | cond-2 | NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT |

## 七、注释（送 GPT 复审）

1. **首匹配语义（GPT ruling #2）**: 每个实体按条件顺序求值，第一个成立条件产出结论链并立即终止，故 8 个 CURRENT_COUNTERPART_ENTITY 社区各仅一条 RB-001 链（`MUST_REMAIN_UNRESOLVED`，条件 `cond-2`），不再同时产出 `PARTIALLY_INFERABLE` 链。计划 §1.1 表「TRUE → 继续」已订正为首匹配生效。
2. **链身份（GPT ruling #4）**: 推导链身份 = `rule_id + matched_condition_id + conclusion`；`matched_condition_id` 取 `cond-{条件索引}`（1 基），出现在每条链的 `matched_condition_id` 字段。
3. **P6 范围标记（GPT ruling #3）**: 每条链带 `scope` 字段（`P6_CORE` / `P6_EXTENDED`），由实体层决定；P6-Core 的 15 个正式对象计入 DoD，P6-Extended 的 14 个对象不计入。
4. **两轴正交**: 轴一 RB-001 覆盖全部 29 实体；轴二 RC-001 仅 8 个社区有名称时间线、21 个弃权。两轴结论不互相推导（如 8 社区：轴一 MUST_REMAIN_UNRESOLVED、轴二有名称时间线）。
5. **分级性质**: 每条分级为确定性可推断性等级（推导链可复核），非估计量。
