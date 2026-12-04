# R12 GPT 评审整改回执（P0 收口报告）

**日期**：2026-12-04
**评审原文**：`kb/jd/reviews/20261203-gpt-review-errata19.md`（GPT 独立评审，裁决 **CONDITIONAL_PASS**，6 项 P0 未闭）
**被评审对象**：勘误第 17–19 块的 R12 无锚点村排除法结论 + `r12-entity-status-ledger-v1.json`
**本报告性质**：整改回执（研究筛查账本），**不构成执行授权**；G10/G11 仍不放行。

---

## 一、结论摘要

| GPT P0 | 状态 | 关键证据 |
|---|---|---|
| P0-1 集合迁移回执缺失 | **CLOSED** | common 14 / removed 1 / added 1 / union 16；同锚点全集、同空间判据，**仅统计单位变更** |
| P0-2 时态被压成布尔、证据等级未落到 claim、事件链未建模 | **CLOSED** | 账本 v2：18 实体 / 45 claim / 9 transition，四维度正交分列 |
| P0-3 三种分类维度混用 | **CLOSED** | 词表按转制类别分列：合并 1 / 社区化 2 / 类型-命名分歧 6 / 现行村候选 6 |
| P0-4 「百度清单不可靠」需溯源 | **CLOSED（含我方实质性自我更正）** | 该清单属**白沙洲街道**，非乔口镇；乔口镇条目本身正确 |
| P0-5 研究总体未定义 | **CLOSED** | T02 长沙域 1,229 vs D03 长沙域 1,651（行政 810 + 社区 841），双向差集给出 |
| P0-6 口径对账矩阵 + 1,229 构成 | **CLOSED** | 646/646/646/646 四口径；1,229 = 村 864 + 社区 263 + 居委会 5 + 其他 97 |

**残留**：无 A 级证据；9 条 transition 的生效日期与形式批准文件全部未取得；来源族独立性全部 `UNKNOWN`；4 个现行村候选的锚点**不落面**；繁荣村同码双行几何冲突未关闭。

---

## 二、P0-1 集合迁移回执

产物：`build-output/changsha-rural-preflight-r01/r12-cohort-transition-ledger-v1.json`
sha256 `bd985abd8ccf2bea583199c3ea82c6ec36b0b7dd46728e7b0ddb11ca6d2d6981`
脚本：`scripts/r12_cohort_transition_ledger.py`

### 2.1 队列变化

| 项 | 值 |
|---|---|
| 共同成员 | 14 |
| 移出 | 1（繁荣村·坝塘镇） |
| 新增 | 1（永福村·永和镇） |
| 并集 | 16 |
| 名单规模 | 15 → 15（总数不变，成员换了一个） |

### 2.2 移出：繁荣村

| 机器可核字段 | 值 |
|---|---|
| T02 记录数 / FID | 2 / [1209, 1210] |
| 唯一行政代码 / 唯一名称 | 1 / 1 |
| 唯一几何指纹 | 2（两碎片 IoU = **0.0**，互不重叠，最近间距 **976.8 m**，haversine 交叉验证 979.95 m；旧记 906.94 m 已作废，见勘误第 22 块） |
| 几何锚点（实体级） | **3**（`B0FFJ49OYI` / `B0FFLA1DI0` / `B0IU27NQIV`） |
| 锚点落点 | 3 个全部落在 FID 1210；FID 1209 上 0 个 |
| 锚点是否重复 | 否（3 个不同 POI ID、3 个不同坐标、最大互距 13.97 m → 同址多机构） |
| 实体级锚点状态 | `VALID_ANCHOR` |
| 几何冲突 | **仍开放**（两碎片不相交，实体几何完整性未关闭） |

移出理由不是「实体不存在」，而是上一轮按**记录/fragment** 口径把无锚点的 FID 1209 当成了实体 → 口径混用导致分母错误。

### 2.3 新增：永福村

| 机器可核字段 | 值 |
|---|---|
| 村级代码 | `4301811091040000000` |
| 实体级几何锚点 | 0 |
| 实体级名称唯一命中 | 1（`B0HRKOUHYS` 永福村村民委员会，GCJ-02 `113.846126,28.288071`） |
| 到目标面最小距离 | **86.0 m（不落面）** |
| 定义是否变更 | **否**。变更的是统计单位（fragment/union → entity） |

### 2.4 「无第二处成员变动」的穷举证明

646 个实体中同码多部件（同码异形）实体共 **5** 个，全部列名核验：

| 村级代码 | 名称 | 部件数 | 实体级几何锚点 | 是否在无锚点队列 |
|---|---|---|---|---|
| 4301811070020000000 | 沿溪桥村·沿溪镇 | 2 | 3 | 否 |
| 4301811231040000000 | 仙湖村·柏加镇 | 2 | 1 | 否 |
| 4301821062010000000 | 双龙村·煤炭坝镇 | 2 | 3 | 否 |
| 4301821072130000000 | 繁荣村·坝塘镇 | 2 | 3 | **是 → 本轮移出** |
| 4301822182120000000 | 沩峰村·沩山乡 | 2 | 2 | 否 |

→ 集合变动只发生在繁荣村这一处。

### 2.5 口径不变性

| 项 | 上一轮 | 本轮 |
|---|---|---|
| 锚点全集 | v3：原始 POI 1,909 / 域内 1,887 / 域外剔除 22 | **同一全集，未变** |
| 空间判据 | GCJ-02 → WGS84 后点-面判定 | **同一判据，未变** |
| 统计单位 | fragment/union 混用 | entity（19 位村级代码） |

---

## 三、P0-2 / P0-3 语义分列与 claim 级证据

产物：`r12-entity-status-ledger-v2.json`（sha256 `172842790269431116c19df9455f56f5dba71a15ce657089bf65d46d578b94cf`）
脚本：`scripts/r12_entity_status_ledger_v2.py`；结论词表：`r12-elimination-verdict-v2.json`（sha256 `0c4f67af…`）

### 3.1 账本 v2 的四个正交维度

| 维度 | 字段 | 本轮取值 |
|---|---|---|
| 身份 | `entity_identity_status` | CURRENT_CANDIDATE 17 / HISTORICAL_MERGED_PREDECESSOR 1 |
| 时态 | `temporal_state` | HISTORICALLY_ATTESTED 16 / LATEST_SNAPSHOT_PRESENT 2 |
| 转制机制 | `transition_mechanism` | NONE 8 / UNKNOWN 7 / VILLAGE_TO_COMMUNITY_TRANSITION 2 / MERGER 1 |
| 锚点 | `anchor_status` | 沿用 R12 实体级口径，未因重构改变 |

时态语义 6 值：`HISTORICALLY_ATTESTED` / `LATEST_SNAPSHOT_PRESENT` / `CURRENT_CANDIDATE` / `CURRENT_OFFICIALLY_VERIFIED`（**本轮无对象达到**）/ `HISTORICAL_MERGED_PREDECESSOR` / `NOT_ESTABLISHED`。

### 3.2 claim 级证据

45 条 claim，证据等级分布 **B 11 / C 33 / D 1 / A 0**。每条 claim 带 `evidence_ids`、`evidence_grade`、`independence_status`、`claim_directness`、`temporal_scope`、`temporal_state`、`source_family`。

来源族 6 个，独立性全部 `UNKNOWN`：

| 来源族 | 等级上限 | 独立性 | 说明 |
|---|---|---|---|
| PROVINCIAL_LIST_2021_2022 | B | UNKNOWN | 省级名单与厅局文件，同发布链 |
| GAZETTEER_SNAPSHOTS | C | UNKNOWN | 2009/2014/2015/2017/2019/2020-2021 |
| D03_CURRENT_GAZETTEER | C | UNKNOWN | 2025 版现势名录 |
| AMap_POI | B | UNKNOWN | 业务身份来源 |
| BAIKE_SECONDARY_CITATION | C | UNKNOWN | 二手引用，抽取污染已登记 |
| T02_VILLAGE_SURFACES | C | UNKNOWN | 2014–2015 测绘成果 |
| GPT_REPORTED_EXTERNAL_PENDING | **NOT_EVIDENCE** | NOT_VERIFIED | 只入待核验队列，**不得引用** |

### 3.3 转制事件（9 条）

| transition_id | 类型 | 前驱 → 后继 | 生效日期 | 正式批准 | 几何继承 |
|---|---|---|---|---|---|
| TR-YS-01 | MERGER | 云山村/桥港村/新安社区（官渡） → 新云山村 | UNKNOWN（不晚于 2022-04-18） | NOT_OBTAINED | NOT_ESTABLISHED |
| TR-JP-01 | VILLAGE_TO_COMMUNITY | 金屏村（跳马） → 金屏社区 | UNKNOWN（2012–2019 之间） | NOT_OBTAINED | NOT_ESTABLISHED |
| TR-ZY-01 | VILLAGE_TO_COMMUNITY | 竹隐村（新港） → 竹隐社区（秀峰街道） | UNKNOWN（2010–2019 之间） | NOT_OBTAINED | NOT_ESTABLISHED |
| TR-JPQ/XY/XN/ZJ/XL/XAS-01 | UNIT_TYPE_OR_NAME_DIVERGENCE | 6 个「村」面 → 同名社区 | UNKNOWN（不晚于 2009） | NOT_OBTAINED | NOT_ESTABLISHED |

### 3.4 按转制类别分列的 15 个对象

| 转制类别 | 数量 | 对象 | 最高 claim 等级 |
|---|---|---|---|
| 合并 | 1 | 云山村·官渡镇 | B |
| 社区化（村→社区） | 2 | 竹隐村·新港镇、金屏村·跳马镇 | C / B |
| 类型/命名分歧（撤村设居**未证**） | 6 | 金盆丘、新源、霞凝、植基（青竹湖镇）、兴联、新安寺（新港镇） | C |
| 现行行政村候选 | 6 | 蓝塘寺、永福（B）；合金、福胜、华鑫市、清江·社港（C 双数据集） | B / C |

「拆分」**无可证实例**。

---

## 四、P0-4 抽取溯源：我在勘误第 18/19 块的证伪是错的

产物：`r12-baike-qiaokou-extraction-provenance-v1.json`（sha256 `39833cc1eccb8bd2212084faade165d54610f5cc6816ab4b564b5533e3629111`）

| 项 | 内容 |
|---|---|
| 出处 | `r12-gap-baike-town-sections-v1.json :: $.['乔口镇'].admin`（sha256 `9cc89ec2…`），字段长度 6,823 |
| 我当时的结论 | 「腾飞/马桥河/黄田 在三通道中均无对应单位 → 百度清单本身不可靠」 |
| 实际归属 | 该清单属于望城区**白沙洲街道**（同一页面相邻词条的「相关词条」面板），抽取时与本词条正文拼接 |
| 乔口镇条目原文 | 「截至2020年6月，**乔口镇下辖1个社区、7个行政村**，镇人民政府驻乔口社区新建路27号」 |
| 与省级名单对照 | 乔口镇第 42–49 项 = 8 个单位（湛水/田心坪/盘龙岭/蓝塘寺/大垅围/团头湖/乔口社区/柳林江）→ **与百科计数一致** |
| 结论 | **EXTRACTION_ERROR_NOT_CONTENT_ERROR**。蓝塘寺案的证据链比勘误第 18 块更强：百度从「被证伪对象」变为「独立佐证之一」 |

教训（写入本报告与 provenance 产物）：百科抽取必须剔除相关词条面板，并保存 lemma URL + 抽取路径 + 命中字段长度；「同源缺席」在未溯源前不得升级为「来源不可靠」。

---

## 五、P0-5 / P0-6 研究总体与口径对账

产物：`r12-population-scope-matrix-v1.json`（sha256 `a30a00ecdae5792d805b3bd8844ed13f1bfe539ee292c2425e7f178286080631`）
脚本：`scripts/r12_population_scope_matrix.py`

### 5.1 两个分母

| 数据集 | 长沙域记录 | 构成 |
|---|---|---|
| T02 湖南省村庄面（2014–2015） | **1,229** | 村 864 + 社区 263 + 居委会 5 + 其他 97 |
| D03 现势名录（2025） | **1,651** | 行政村 810 + 社区 841 |

两者是**不同总体**：T02 是历史村面集合，D03 是现势村级单位集合。差集只作行政体制变更信号，不作撤销判据。

### 5.2 T02 ↔ D03 差集

- T02 有、D03 同镇无（43 个）：含 `官渡-云山村`、`跳马-金屏村`、`捞刀河-双塘/捞刀河/檀木岭/汉回/沙坪/竹安/钟山` 等。
- D03 有、T02 同镇无（56 个，29 镇）：含 `官渡-新云山村/南岳村/竹山村`、`中和-苍坊村/雅山村` 等。
- 判定：差集是行政体制变更信号，必须逐个查调整公告，不得单凭缺席判撤销。

### 5.3 1,229 的构成（更正勘误第 19 块的「961 村名」）

| 类别 | 数量 | 说明 |
|---|---|---|
| 村 | 864 | 名称以「村」结尾 |
| 社区 | 263 | 含「社区」（扣除先判为居委会者） |
| 居委会 | 5 | 含「居委会」优先判定（长丰/长庆/延农/东塘 + 霞凝港社区居委会） |
| 其他 | 97 | 城区街道直属单位 33 + 国有农场/林场/水库/分场/渔场/院校/部队等 64 |

勘误第 19 块的「961」实为「村 864 + 其他 97」，不是村名数。

### 5.4 供给 646 的四口径矩阵

| 口径 | 计数 | 说明 |
|---|---|---|
| 记录级 | 646 | T02 几何记录 |
| 村级代码级 | 646 | 唯一 `village_code` |
| (县,镇,名)组合级 | 646 | 无重名歧义 |
| 实体级（D03 entity） | 646 | 记录级 646 + 5 条多部件几何记录 = 651 |

R12 队列一律用实体级口径。

---

## 六、依 D03 现势名录取得的实质更正（勘误第 19 块之后的补强）

| 对象 | 2009 快照 | 2019–2021 快照 | D03 2025 | 结论 |
|---|---|---|---|---|
| 金盆丘/新源/植基（青竹湖镇） | **社区** | 社区 | 同名社区 | 类型/命名分歧，**撤村设居未证** |
| 兴联/新安寺（新港镇） | **社区** | 社区（秀峰/青竹湖街道） | 同名社区 | 同上 |
| 霞凝（青竹湖镇） | 社区 + 霞凝港社区 | 社区 | 同名社区 | 同上，另存在同名歧义 |
| 竹隐（新港镇） | **村** | 竹隐社区 | 竹隐社区 | 村→社区转换成立 |
| 金屏（跳马镇） | —（2011 百科为村） | 金屏社区 | 金屏社区 | 村→社区转换成立 |
| 云山（官渡镇） | 村 | — | 无（后继为新云山村） | 合并，前驱为历史实体 |
| 永福/清江/福胜/华鑫市/合金/繁荣/蓝塘寺/云山·横市 | 村 | 村 | 行政村 | 现行村候选 |

---

## 七、仍开放项与禁令

**仍开放**

1. 无 A 级证据（无官方调整批复原文、无现行官方村级名录原文）。
2. 9 条 transition 的生效日期与形式批准文件全部未取得；`geometry_inheritance_status` 全部 `NOT_ESTABLISHED`。
3. 来源族独立性全部 `UNKNOWN` —— 未做独立来源交叉核验。
4. 4 个现行村候选的锚点**不落面**（合金 30.7 m / 永福 86.0 m / 福胜 281.7–285.3 m / 清江·社港歧义）→ 不得标 `VALID_ANCHOR`。
5. 繁荣村同码双行几何冲突未关闭；6 个「类型/命名分歧」实体的 T02 面是否等于现行社区面未核实。
6. 永福村「系本级新设」机制 = `NOT_ESTABLISHED`。
7. AMap 关键词扩展仍受 `USER_DAILY_QUERY_OVER_LIMIT` 限制 → 不得以扩词结果作证。

**禁令**

- 不修改 T02 / D03 / 冻结基线 / 10 个被覆盖锚点 / λ 默认值。
- 不得以本账本作为训练数据或生产围栏输入（training = NOT_AUTHORIZED，production = HOLD）。
- 不得把 B 级历史证据表述为「官方确认现行」。
- 不得把 D03 现势名录缺失单独写成「已撤销」。
- 不得引入未经核验的外部报道作为证据。
- **G10 / G11 不放行。**

---

## 八、产物与脚本清单

| 产物 | sha256 | 生成脚本 |
|---|---|---|
| `r12-cohort-transition-ledger-v1.json` | `bd985abd8ccf2bea583199c3ea82c6ec36b0b7dd46728e7b0ddb11ca6d2d6981` | `scripts/r12_cohort_transition_ledger.py` |
| `r12-entity-status-ledger-v2.json` | `172842790269431116c19df9455f56f5dba71a15ce657089bf65d46d578b94cf` | `scripts/r12_entity_status_ledger_v2.py` |
| `r12-elimination-verdict-v2.json` | `0c4f67af368747d39178f5e720c415703d3169d0a06918d127823d024a320d3f` | `scripts/r12_elimination_verdict_v2.py` |
| `r12-population-scope-matrix-v1.json` | `a30a00ecdae5792d805b3bd8844ed13f1bfe539ee292c2425e7f178286080631` | `scripts/r12_population_scope_matrix.py` |
| `r12-baike-qiaokou-extraction-provenance-v1.json` | `39833cc1eccb8bd2212084faade165d54610f5cc6816ab4b564b5533e3629111` | 人工撰写（溯源记录） |
| `r12-gap-village-elimination-v1.json`（新增 v2 指针块） | `3ab4081ba455848f9ec13189691a50ef23b829cd52fd0f0ea1310f8cb20519c2` | 追加 `entity_status_ledger.v2_semantic_authority` |

账本 v1（`r12-entity-status-ledger-v1.json`，sha256 `064a20f7…`）保留为事实底账，未删改。
