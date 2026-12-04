# R12 · GPT 复审裁决与最小收口报告

**日期**：2026-12-04
**复审原文**：`kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md`（13,581 字，裁决 **CONDITIONAL PASS**）
**投送包**：`kb/jd/reviews/20261204-sent-package-p0-closure.md`
**勘误块**：第 21 块（`reports/L-a-DECISIONS-LOG.md`）
**性质**：研究筛查快照的整改记录，**不构成执行授权**；G10/G11 未放行。

---

## 一、复审裁决

| 项 | 裁决 |
|---|---|
| P0-1 集合迁移回执 | PARTIAL（实体级锚点定义文字与计算矛盾） |
| P0-2 四维正交 / claim 级证据 | PARTIAL（temporal_state 混合多种语义） |
| P0-3 分类词表 | PARTIAL（竹隐/金屏「社区化」过强；6 条分歧对象不应进事件表） |
| P0-4 百度抽取溯源 | PARTIAL（方向接受，独立复核未完成） |
| P0-5 双总体与差集 | **CLOSED\***（\*未做原始数据机器复算） |
| P0-6 口径矩阵 | PARTIAL（646 与 651 记录级定义冲突） |
| 15 对象最终分类冻结 | **HOLD** |
| Training / Production | NOT_AUTHORIZED / HOLD |

GPT 的最小收口清单（§10）与其验收条件已逐条执行，见 §二。

---

## 二、三个 P0 的收口

### P0-A 实体级锚点定义（队列回执重生成）

原文字「任一面内无锚点即无锚点」与实际计算矛盾（繁荣村 FID 1209 确实无锚点）。修正为：

> A(e) = Σ_{g∈G(e)} A(g)；实体级无锚点 ⟺ A(e)=0（全部部件均无锚点）。实体有锚点 ≠ 每个部件都有锚点。

并补齐 GPT 点名的部件级审计字段（`entity_anchor_count` / `component_anchor_count` / `component_geometry_fingerprint` / `component_pairwise_intersection` / `component_pairwise_distance` / `entity_anchor_status` / `component_coverage_status` / `geometry_integrity_status`），5 个同码多部件实体逐一重算，与 v3 供给报告的实体级锚点数**逐个一致**。

| 代码 | 名称 | 部件(FID) | 实体锚点 | 部件锚点 | 覆盖度 | 几何完整性 |
|---|---|---|---|---|---|---|
| 4301811070020000000 | 沿溪桥村·沿溪镇 | 821 / 1070 | 3 | 0 / 3 | PARTIAL | DISJOINT_MULTI_PART |
| 4301811231040000000 | 仙湖村·柏加镇 | 976 / 1071 | 1 | 0 / 1 | PARTIAL | BBOX_OVERLAP_DISJOINT |
| 4301821062010000000 | 双龙村·煤炭坝镇 | 1195 / 1196 | 3 | 0 / 3 | PARTIAL | DISJOINT_MULTI_PART |
| 4301821072130000000 | 繁荣村·坝塘镇 | 1209 / 1210 | 3 | 0 / 3 | PARTIAL | BBOX_OVERLAP_DISJOINT |
| 4301822182120000000 | 沩峰村·沩山乡 | 1319 / 1320 | 2 | 2 / 0 | PARTIAL | BBOX_OVERLAP_DISJOINT |

**顺带更正两处我自己的数字**：
1. 「两碎片相距 906.94 m」来自旧口径（度数距离整体乘 cos(lat)，把纬度分量也缩了）。现以等距圆柱逐轴缩放算得 **976.8 m**，最近点对 haversine 大圆距离交叉验证 **979.95 m** → 旧值低估约 7.5%。IoU=0、互不重叠、覆盖 PARTIAL 的结论不变。
2. T02 属性 `DCMJ` 是**实体总面积**（同码两行取值相同 10,550,469 m²），不能当部件面积；部件面积一律由几何 shoelace 计算（3.3946 / 7.1245 km²，与旧产物同口径一致）。

### P0-B 观测差异不再冒充正式转制（三表分离）

| 表 | 条数 | 类型 | 已确认行政事件？ |
|---|---|---|---|
| `administrative_events` | 1 | MERGER_REPORTED（云山村·官渡镇） | 是（B 级省政府公开答复） |
| `observed_label_changes` | 2 | OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE（竹隐、金屏） | **否** |
| `entity_representation_conflicts` | 6 | UNIT_TYPE_OR_NAME_DIVERGENCE（6 个） | **否**（UNRESOLVED） |

升级条件已写死：竹隐/金屏需调整批复/正式沿革/继承关系证明，方可升级 `VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED`；6 条分歧对象不得计入"已确认撤村设居事件数"。

### P0-C 651/646 口径 + crosswalk 层

| 口径 | 计数 |
|---|---|
| 原始几何记录 | **651** |
| 唯一村级代码 | 646 |
| 唯一(县,镇,名)组合 | 646 |
| 唯一实体 | 646 |

多部件记录统一称 `MULTI_PART_GEOMETRY_RECORD`。新增 `crosswalk_layer`：relation 枚举 7 项 + `adjudication_status=UNRESOLVED`，登记 99 条候选映射；差集写明是**两个数据集之间的差异**，须区分撤销/合并/更名/父级变更/数据集覆盖差异 5 种解释。

---

## 三、两个 P1 的落地

**P1-A 百度原始字节级复核**：保存原始页面字节（乔口镇 lemma **2535644**，446,545 B，`b41f36d3…`；白沙洲街道(望城区) lemma **14584840**，324,827 B，`e63137d6…`），`scripts/r12_baike_qiaokou_recheck.py` 不联网、只解析保存的 HTML，用 HTMLParser 重建祖先链并按**最近**结构标记分类容器：

- **A PASS**：乔口镇句子「乔口镇下辖1个社区、7个行政村」在正文容器 `span.text_BKUQQ.J-lemma-content-lemma-text`；
- **B PASS**：「腾飞村、马桥河村、黄田村」**只**在星图面板容器 `div.starMapMultiItemInfoDesc_BZFZG`；
- **C PASS**：面板卡片主体是「白沙洲街道，隶属于湖南省长沙市望城区」。

→ `EXTRACTION_ERROR_NOT_CONTENT_ERROR`。**独立性仍 UNKNOWN**：只是"与省级名单形成跨文档一致性佐证"，不是独立来源认证。

**P1-B 时态语义拆分**：`entity_identity_status` / `observation_status`（OBSERVED_IN_LATEST_SNAPSHOT 17 / OBSERVED_HISTORICALLY_ONLY 1）/ `temporal_validity`（valid_from、valid_to 均 UNKNOWN）/ `verification_status`（current_officially_verified=false、max_claim_grade、independent_source_verification=UNKNOWN）/ `entity_relation`（合并前身用 PREDECESSOR_OF）。

**§8 锚点四维**：`entity_match` / `geometry_relation` / `anchor_quality` / `geometry_integrity`；清江村·社港镇改判 `AMBIGUOUS_ENTITY_MATCH`（geometry_relation=NOT_EVALUATED）。分布：VERIFIED 1（繁荣村）/ CANDIDATE 3（合金、永福、福胜）/ AMBIGUOUS_ENTITY_MATCH 2 / CANDIDATE_WITH_NAME_AMBIGUITY 2 / UNVERIFIED 10。

**EL11（GPT §10 验收条件）**：7 条「无隐式维度传播」约束入产物并逐条声明。

---

## 四、产物与哈希（依赖序重跑后）

| 产物 | sha256 |
|---|---|
| `r12-cohort-transition-ledger-v1.json` | `bd985abd8ccf2bea583199c3ea82c6ec36b0b7dd46728e7b0ddb11ca6d2d6981` |
| `r12-population-scope-matrix-v1.json` | `a30a00ecdae5792d805b3bd8844ed13f1bfe539ee292c2425e7f178286080631` |
| `r12-entity-status-ledger-v3.json` | `924641db0b74db926d521a4031235fbe439a801672b5029809db18191a2be80a` |
| `r12-elimination-verdict-v3.json` | `3b7223a51f5a07c7fb3ae73493b64b6a0805b3824aa9e9476454b7184a0c9f16` |
| `r12-baike-qiaokou-recheck-v1.json` | `82758f1ed3c2671a23b5de9d1c1e661abacaf74177deb551a58727a8a5ec0c2c` |
| `r12-entity-status-ledger-v2.json`（历史底账） | `172842790269431116c19df9455f56f5dba71a15ce657089bf65d46d578b94cf` |
| `r12-elimination-verdict-v2.json`（历史底账） | `0c4f67af368747d39178f5e720c415703d3169d0a06918d127823d024a320d3f` |

复算（仓库根）：

```
/usr/bin/python3 scripts/r12_population_scope_matrix.py
/usr/bin/python3 scripts/r12_cohort_transition_ledger.py
/usr/bin/python3 scripts/r12_entity_status_ledger_v3.py
/usr/bin/python3 scripts/r12_elimination_verdict_v3.py
/usr/bin/python3 scripts/r12_baike_qiaokou_recheck.py
```

EL01–EL12 全部 PASS；旧哈希前缀已 grep 确认为空。

---

## 五、仍开放

无 A 级证据；15 个对象**不得**冻结为最终行政实体状态分类（可作研究筛查快照，须注明不等于正式行政建制分类的最终冻结）；全部关系记录生效日期/正式批准未取得；crosswalk 99 条候选映射未裁决；来源族独立性全部 UNKNOWN；繁荣村两部件关系未解决；清江同名歧义未消解；永福"本级新设"机制 NOT_ESTABLISHED；4 个现行村候选锚点不落面；AMap 扩词受配额限制不可作证。**Training NOT_AUTHORIZED / Production HOLD / G10-G11 不放行。**

---

## 六、最终冻结（第十轮：**APPROVED · FREEZE**）

GPT 独立复审共 **10 轮**，最后一轮签署正式冻结：

> **FREEZE R12 v3.4 发布线** —— Entity Status Ledger **v3.4** + Elimination Verdict **v3.8**
> 训练授权 CLOSED / 生产授权 CLOSED / G10-G11 PENDING

### 冻结工件（哈希即身份）

| 工件 | sha256 | 验证 |
|---|---|---|
| `r12-entity-status-ledger-v3.4.json` | `5fca16643ec767ef0f0da7bb464b88813bbc571b8eb204cce6337dc027f59e7b` | EL01–EL22 = 22/22 PASS |
| `r12-entity-status-ledger-validation-v3.4.json` | `4c9e80d76d036901ec11abb849c0e3fa29404407126bb89adbd194bab13a4b24` | 22/22 |
| `r12-entity-status-ledger-semantic-diff-v3.3-v3.4.json` | `6a6bcf6e178e4801c1898b6928c25b9631f184840da9aaf635ce8c10325869a0` | 4 实体 / 12 字段变化，其余零 |
| `r12-entity-status-ledger-content-digest-v3.4.json` | `6f435c70c4353548bce5bb13dfa81ee7fea034ed54dc19c0a05e9a6d15c231b9` | 内容指纹 `e5ec32a46b195d18…` |
| `r12-elimination-verdict-v3.8.json` | `f47b047e7bebea559a5af03c1bf045b90c74694464c357479a95dfcc24623aaf` | EV01–EV15 = 15/15 PASS |
| `r12-elimination-verdict-v3.8-validation.json` | `deda3c96f8da3469da64cbff6291c8f837330b33bd250b75fce1b61f417546aa` | 15/15 |
| `r12-release-freeze-receipt-v3.4.json` | `f3cc123939254138683ed6aa7ee2d9b8cbbec4c00256d1a1a4e4873293af4373` | 冻结回执（独立文件，不改动已冻结字节） |

### 十轮复审链（全部存档 `kb/jd/reviews/`）

| 轮次 | 裁决 | 文件 |
|---|---|---|
| 1 | CONDITIONAL PASS | `2026-12-04-gpt-review-p0-closure.md` |
| 2 | CONDITIONAL PASS（账本 v3） | `20261204-gpt-review-ledger-v3.md` |
| 3 | CONDITIONAL PASS（账本 v3.1） | `20261204-gpt-review-ledger-v3.1.md` |
| 4 | CONDITIONAL PASS（账本 v3.2） | `20261204-gpt-review-ledger-v3.2.md` |
| 5 | PASS WITH TWO MINOR CORRECTIONS | `20261204-gpt-review-verdict-v3.3.md` |
| 6 | 结构 PASS / 发布 HOLD | `20261204-gpt-review-verdict-v3.4.md` |
| 7 | 派生等级缺陷 + OE-01 语义核对 | `20261204-gpt-review-ledger-v3.3-verdict-v3.6.md` |
| 8 | CONDITIONAL FREEZE（字段一致性） | `20261204-gpt-review-ledger-v3.4-verdict-v3.7.md` |
| 9 | 内容 PASS / 待账本哈希解释 | `20261204-gpt-review-verdict-v3.8.md` |
| 10 | **APPROVED · FREEZE** | `20261204-gpt-review-FREEZE-verdict-v3.8.md` |

### 复审过程中被 GPT 抓出并已修复的**我方**缺陷（4 项）

1. **派生等级聚合用字符串 `max`**：`max(['B','C'])=='C'` → 9 个实体 B 级被压成 C；改显式等级序 A>B>C>D（账本 v3.3）。
2. **发布工件字段值与说明不一致**：正文已改 `relation_status`，词表 JSON 独立手写的那一条仍是旧值（同脚本两处定义只改一处）→ 词表 v3.8 + EV15。
3. **来源族标错**：OE-01 是省厅官网发布物（报道/答复），原被标为省级名录 → 新增 `PROVINCIAL_AGENCY_PUBLICATION`（账本 v3.4）。
4. **语义差异产物比对字段不足**：只比实体级 4 组字段，漏掉 claim 谓词/来源族与关系状态变化 → 扩展为 claim 级 + relation 级比对。

### 冻结后的语义规则（CGKB 行政沿革建模长期规则）

| 事实维度 | 冻结状态 |
|---|---|
| 官方渠道记载合并构成（云山村+桥港村+新安社区 → 新云山村） | `VERIFIED_BY_OFFICIAL_PUBLICATION` |
| 正式行政批复 | `NOT_OBTAINED` |
| 行政生效日期 | `UNKNOWN` |
| 几何继承 | `NOT_ESTABLISHED` |

**四件事必须独立判断，任一项不得由另一项推出。** 合并关系状态 = `OFFICIAL_CHANNEL_REPORTED`，断言范围 = `REPORTED_MERGE_COMPOSITION_ONLY`。

### 冻结后的授权边界

研究筛查快照 **FROZEN**；行政事实完全核验 **INCOMPLETE**；几何事实完全核验 **INCOMPLETE**；训练授权 **CLOSED**；生产授权 **CLOSED**；G10/G11 **PENDING**。

冻结后治理五条：普通讨论不改变冻结分类；只有新原始证据才能改变事实判断；旧版本与语义差异永久保留；研究候选不得升级为行政事实；研究快照不得用于训练或生产。

### 仍开放（不因冻结而消失）

无 A 级证据；合并事件的批复/生效日期/几何继承未核验；15 个对象**仅为研究筛查快照**，不得当作最终行政建制分类；来源族独立性全部 UNKNOWN；crosswalk 99 条候选映射未裁决；几何部件真实性 OPEN；清江同名歧义未消解；AMap 扩词受配额限制不可作证。**Training NOT_AUTHORIZED / Production HOLD / G10-G11 不放行。**
