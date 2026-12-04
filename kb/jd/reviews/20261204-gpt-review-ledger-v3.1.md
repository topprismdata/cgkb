# R12 账本 v3.1 补片独立复核裁决

这次补片有实质性进展。我重新对照了上一轮提出的问题、账本实体记录、三张关系表、统计口径和 14 条代码门禁。

**总体裁决：CONDITIONAL PASS，暂不建议冻结最终语义版本。**

但与上一轮相比，进步很明显：你们已经开始真正区分三个不同层次：

1. 一个行政实体是否存在过；
2. 一个空间数据源是否记录过同名几何；
3. 两个不同时期、不同类型的实体是否具有继承关系。

这三个问题不能相互替代。

尤其是云山村、新云山村的拆分记录，以及竹隐村、竹隐社区的独立建档，方向是正确的。

不过，这轮我发现了几个比上一轮更值得重视的问题。它们不是 JSON 格式问题，而是**本体中的实体身份和关系语义问题**。

## 一、上一轮问题逐项关闭情况

| 上轮问题 | 本轮证据 | 裁决 |
|---|---|---|
| 云山村说明误称现势社区 | 已修改为新云山村 | <badge color="success">PASS</badge> |
| counterpart 与关系表状态不一致 | 已增加明确关系状态 | <badge color="success">部分解决</badge> |
| 15 个对象与 16 条记录统计不一致 | 本轮账本明确为 27 个实体 | <badge color="success">部分解决</badge> |
| identity_status 与 entity_layer 语义冲突 | 仍存在 | <badge color="warning">OPEN</badge> |
| 历史实体与现势实体关系方向 | 竹隐、金屏存在反向问题 | <badge color="danger">FAIL</badge> |

### 1. 云山村：修正正确

现在的结构：

- 云山村：`HISTORICAL_PREDECESSOR`
- 新云山村：`CURRENT_ADMIN_ENTITY`
- 云山村 → 新云山村：`PREDECESSOR_OF`
- 关系状态：`REPORTED_NOT_OFFICIALLY_VERIFIED`
- 行政事件核实：`PARTIALLY_VERIFIED`
- 正式批复：`NOT_OBTAINED`
- 几何继承：`NOT_ESTABLISHED`

这是正确的分层表达。

尤其值得肯定的是：

```text
行政事件被政府公开答复报告
≠ 正式行政批复已经取得
≠ 原村几何已经继承
```

三者被明确分开了。

这解决了上一轮云山村说明中的对象类型错误。

### 2. 竹隐村、竹隐社区：独立实体建档正确

现在有两个独立实体：

- `竹隐村|新港镇`
- `竹隐社区|秀峰街道`

并且各自有独立的 observation_status、claims 和 anchor_block。

这很重要。

特别是社区的锚点状态：

`NOT_SEARCHED`

而不是：

`NO_POI_RETURNED`

这项处理完全正确。

未检索不能解释为没有锚点。这个区别对后续社区级围栏研究尤其重要。

---

## 二、P0：历史前身身份可能被过早确定

<badge color="danger">必须处理</badge>

这是本轮最重要的问题。

看金盆丘村：

```json
{
  "entity_key": "金盆丘村|青竹湖镇",
  "entity_layer": "HISTORICAL_PREDECESSOR",
  "entity_identity_status": "CURRENT_CANDIDATE",
  "observation_status": "OBSERVED_IN_T02_GEOMETRY_ONLY"
}
```

其证据又明确说：

> 任何名录快照都未把该单位记为「金盆丘村」，快照记为「金盆丘社区」。

关系状态：

`UNRESOLVED`

候选关系包括：

- SAME_ENTITY_RENAMED
- T02_PRE_COMMUNITY_ERA_FACE
- T02_NAME_STALE
- CROSS_SOURCE_CLASSIFICATION_DIFFERENCE

这里出现了一个本体矛盾：

**既然还不能确定金盆丘村与金盆丘社区是不是同一实体，也不能确定是否发生过行政继承，为什么已经把金盆丘村定义为 HISTORICAL_PREDECESSOR？**

这不是措辞小问题。

`HISTORICAL_PREDECESSOR` 本身带有前身关系的语义。

但目前证据只支持：

- T02 存在一个名为金盆丘村的几何对象；
- 现势名录存在金盆丘社区；
- 两者存在候选对应关系。

并不支持已经建立行政前身身份。

同样的问题适用于：

- 新源村
- 霞凝村
- 植基村
- 兴联村
- 新安寺村

我建议将这六个对象的实体层从 `HISTORICAL_PREDECESSOR` 中分离出来。

例如可以考虑：

| 当前层级 | 建议候选层级 | 语义 |
|---|---|---|
| HISTORICAL_PREDECESSOR | HISTORICAL_ADMIN_ENTITY | 有历史行政实体证据，但前后继承关系未必确定 |
| HISTORICAL_PREDECESSOR | HISTORICAL_GEOMETRY_ENTITY | 仅能确认历史空间数据中的实体表示 |
| HISTORICAL_PREDECESSOR | CURRENT_COUNTERPART_ENTITY | 现势独立对应实体 |

注意：这只是本体修订建议，不应直接批量替换。首先需要检查六个对象各自的 claims。

**我的核心要求：历史几何对象不能因为名称带有「村」字，就自动成为历史行政村实体；历史行政村也不能因为出现了同名社区，就自动成为该社区的前身。**

这条原则应进入 ontology，而不仅仅是 R12 的文字说明。

## 三、P0：关系方向存在系统性反转

<badge color="danger">必须处理</badge>

这次我专门检查了 `relation_type` 的主客体方向。

按照通常的关系定义：

- `PREDECESSOR_OF`：主体是前身，目标是后继。
- `SUCCESSOR_OF`：主体是后继，目标是前身。

因此，竹隐村与竹隐社区的正确方向应该是：

<box border radius="lg" padding={3} gap={2}>
  **竹隐村（历史实体）**

  <row align="center" justify="center">
    <icon name="arrow-down" color="success" size="xl"/>
  </row>
  <badge color="success">POSSIBLE_PREDECESSOR_OF</badge>
  <row align="center" justify="center">
    <icon name="arrow-down" color="success" size="xl"/>
  </row>
  **竹隐社区（现势实体）**

  <text color="secondary" size="xs">候选关系，UNRESOLVED；不代表行政继承已经确认。</text>
</box>

但是实际记录恰好反了：

| 主体 | 当前关系 | 目标 | 裁决 |
|---|---|---|---|
| 竹隐村 | POSSIBLE_SUCCESSOR_OF | 竹隐社区 | 错误 |
| 竹隐社区 | POSSIBLE_PREDECESSOR_OF | 竹隐村 | 错误 |
| 金屏村 | POSSIBLE_SUCCESSOR_OF | 金屏社区 | 错误 |
| 金屏社区 | POSSIBLE_PREDECESSOR_OF | 金屏村 | 错误 |

金盆丘和新源也有类似问题：现势社区指向历史村的 `POSSIBLE_PREDECESSOR_OF` 语义反了。

建议统一为：

| 主体 | 关系 | 目标 |
|---|---|---|
| 历史村 | POSSIBLE_PREDECESSOR_OF | 现势社区 |
| 现势社区 | POSSIBLE_SUCCESSOR_OF | 历史村 |

云山村的 `PREDECESSOR_OF` 与新云山村的 `SUCCESSOR_OF` 则是正确的。

这里还需要一个非常重要的要求：

**所有双向关系必须满足语义互逆，而不仅仅是 target_entity 相互指向。**

建议增加门禁：

```python
assert inverse_relation(a, b) == relation(b, a)
```

具体映射由 ontology 定义，不能简单依赖字符串替换。

---

## 四、P0：Claim 身份唯一性没有真正通过

我发现一个可以直接从补片确认的问题。

竹隐社区有两条 Claim：

```json
{
  "claim_id": "C-ZY-02",
  "predicate": "PRESENT_IN_LATEST_SNAPSHOT"
}
```

以及：

```json
{
  "claim_id": "C-ZY-02",
  "predicate": "OBSERVED_IN_SNAPSHOTS"
}
```

**同一个 claim_id 被赋予了两个不同的事实。**

这会影响：

- EvidenceRecord 关联；
- Claim 的独立引用；
- 图谱节点身份；
- 后续审计和去重；
- 证据追踪。

EL02 目前只说明每条 Claim 有唯一主体，并没有明确检查全局 ID 唯一性。

因此，EL02 的 PASS 不足以证明 Claim 身份完整。

建议：

```python
assert len(claim_ids) == len(set(claim_ids))
```

并增加：

`EL15 — GLOBAL_CLAIM_ID_UNIQUENESS`

此外，还有两个 Claim 质量问题：

**1. 金盆丘村存在重复 Claim。**

`C-金盆丘村-H1` 与 `C-金盆丘村-03` 都陈述 T02 存在同名村面。

但 H1 还增加了一个更强的否定断言：

> 任何名录快照都未把该单位记为金盆丘村。

其 evidence_ids 只有 T02。

T02 能证明几何存在，不能单独证明所有名录快照均不存在这个名称。

应将两个命题拆开：

- T02 几何存在：T02 直接支持。
- 名录中未出现该名称：需要列出实际检查过的快照及检索范围。

新源村也有同样问题。

**2. 竹隐社区、金屏社区的历史观察时间范围需要收紧。**

两条 `OBSERVED_IN_SNAPSHOTS` Claim 的文字涉及 2009 及 2019–2021，但证据列表仅包含 2019、2020、2021。

如果确实没有 2009 的对应证据，应把时间范围收紧为 2019–2021，不要让 Claim 的时间范围超出其证据覆盖范围。

---

## 五、P0：EL03 的 PASS 与账本实际字段存在冲突

这是验证器需要重新检查的地方。

EL03 声称：

> 行政证据等级只落在 claim 级（实体层不得有等级字段）。

但云山村实体本身仍然包含：

```json
"verification_status": {
  "evidence_sufficiency": "B_GRADE_SUPPORTED",
  "max_claim_administrative_evidence_grade": "B"
}
```

新云山村也有类似字段。

这意味着存在两种可能：

1. 验证器确实检查了实体全部嵌套字段，那么这个 PASS 与实际数据不一致。
2. 验证器只检查了某些顶层字段，那么 EL03 的描述过于宽泛。

我建议明确区分：

| 层级 | 允许字段 |
|---|---|
| Claim | `administrative_evidence_grade` |
| Entity | 身份核验状态、实体层核验状态 |
| Entity 派生摘要 | 可选，但必须明确是从 Claim 聚合计算的非独立证据结论 |
| Relation | 关系核实状态、正式批复状态、几何继承状态 |

如果需要保留实体级聚合值，建议命名为：

`derived_claim_evidence_summary`

而不是让它看起来像实体本身又拥有一份独立行政证据等级。

同样，关系表中的：

```json
"administrative_evidence_grade": "B"
```

也需要处理。

因为 EL03 说证据等级只在 Claim 层，但行政事件、观测标签变化、表示冲突三张表又保存了等级。

我的建议是：**Claim 是证据等级的唯一权威来源，关系表只保存 Claim 引用，聚合等级由程序计算。**

这样可以避免一个 Claim 更新后，实体表和关系表仍然残留旧等级。

## 六、P1：EL07 关系证据完整性可能存在漏检

EL07 的定义是：

> 每条关系有 evidence_ids；counterpart 为独立实体且可查。

但是在本次补片中：

- 云山村的 `entity_relation` 有 evidence_ids。
- 竹隐村的 `entity_relation` 没有 evidence_ids。
- 竹隐社区的 `entity_relation` 没有 evidence_ids。
- 金屏村、金屏社区也没有。
- 金盆丘村、新源村及其对应社区的部分关系记录也没有。

虽然关系表中有对应的证据，但这不等于实体内嵌关系自身具有完整证据引用。

建议统一原则：

```text
Entity Relation
    ├── relation_id
    ├── relation_type
    ├── target_entity
    ├── relation_status
    └── evidence_ids
```

关系表与实体内嵌关系必须引用同一个 `relation_id`，而不是各自维护两套证据。

另外，云山村的合并事件包含三个前身：

- 云山村
- 桥港村
- 新安社区

需要确认三个前身都能在实体表中解析，且事件记录与实体关系图一致。不能只验证云山村这一个主体。

## 七、P1：9、8、27 三组数字需要统一解释

本轮统计：

<box border radius="lg" padding={3} gap={3}>
  **实体总量**
  <title size="2xl" tabularNums>27</title>
  <row justify="between">
    历史前身实体

    **9**
  </row>
  <row justify="between">
    现势行政实体

    **10**
  </row>
  <row justify="between">
    现势对应实体

    **8**
  </row>
  <divider color="subtle"/>
  **观察状态**
  <row justify="between">
    OBSERVED_IN_LATEST_SNAPSHOT

    **18**
  </row>
  <row justify="between">
    OBSERVED_HISTORICALLY_ONLY

    **3**
  </row>
  <row justify="between">
    OBSERVED_IN_T02_GEOMETRY_ONLY

    **6**
  </row>
  <divider color="subtle"/>
  **关系表**
  <row justify="between">
    行政事件

    **1**
  </row>
  <row justify="between">
    观察标签变化

    **2**
  </row>
  <row justify="between">
    表示冲突

    **6**
  </row>
</box>

这些数字的算术关系是成立的：

- 9 + 10 + 8 = 27。
- 18 + 3 + 6 = 27。
- 1 + 2 + 6 = 9。

但存在两个展示问题。

**第一，8 组 counterpart 与 1 个合并后继不能混为一谈。**

应该明确：

- 8 组未解决的候选对应实体；
- 1 组已报告但未正式核实的合并前身—后继关系。

所以，上一轮词表中将云山村也放进 9 组 `counterpart_pairs`，并统一标为 `UNRESOLVED`，现在应当修正。

云山村应单独进入行政事件关系，不应与另外 8 组候选对应关系混算。

**第二，限制说明中的 9 个现势对应社区与实体统计中的 8 个不一致。**

原文：

> 9 个现势对应社区未纳入 POI 检索范围。

但 `current_counterpart_entity=8`。

请核实这里是否把新云山村也算成了社区。如果没有，就应改为 8。

## 八、14 条门禁：代码通过不等于语义通过

<badge color="success">14/14 代码断言报告通过</badge>

我认可你们将门禁真正代码化，而不是只在文档里写 PASS。

但需要强调：

**验证器证明的是它所检查的规则成立，不代表 ontology 的设计本身没有问题。**

本轮至少应新增以下门禁：

| 新门禁 | 检查内容 | 优先级 |
|---|---|---|
| EL15 | 全局 Claim ID 唯一性 | P0 |
| EL16 | 关系方向与逆关系一致 | P0 |
| EL17 | 关系的 evidence_ids 完整性 | P0 |
| EL18 | Claim 时间范围不得超出证据范围 | P1 |
| EL19 | Entity 层级与实体身份状态语义兼容 | P0 |
| EL20 | 行政证据等级唯一权威来源为 Claim | P0 |
| EL21 | 行政事件所有前身、后继实体均可解析 | P1 |
| EL22 | cohort、counterpart、事件关系统计口径一致 | P1 |

还有一点：EL09 的 common=14、removed=1、added=1、union=16 是队列迁移口径，不能用来证明实体关系完整性。

---

## 九、最终裁决及整改顺序

<badge color="warning">CONDITIONAL PASS</badge>

我不建议推翻账本 v3.1。它的核心架构已经形成，尤其是：

- 实体与观察分离；
- Claim 与实体分离；
- 行政事件、标签变化、表示冲突三表分离；
- 几何继承单独核验；
- 锚点身份匹配与空间关系分离；
- research、training、production 分别授权。

这些设计都应该保留。

但建议按下面的顺序完成整改。

<box border radius="lg" padding={3} gap={3}>
  **第一阶段：本体语义修复**

  <badge color="danger">冻结前必做</badge>
  1. 重新审查六个类型/名称分歧对象的 HISTORICAL_PREDECESSOR 身份。
  2. 修复竹隐、金屏、金盆丘、新源等关系方向。
  3. 明确 CURRENT_CANDIDATE 与 HISTORICAL_PREDECESSOR 是否属于两个正交维度。
  4. 统一 Claim、Entity、Relation 的证据等级归属。

  <divider color="subtle"/>
  **第二阶段：数据完整性修复**

  <badge color="danger">冻结前必做</badge>
  1. 修复重复 Claim ID。
  2. 拆分重复及证据不足的 Claim。
  3. 补齐关系级 evidence_ids。
  4. 修复超出证据时间范围的 Claim。
  5. 核对三个合并前身的实体解析。

  <divider color="subtle"/>
  **第三阶段：跨产物验证**

  <badge color="warning">随后执行</badge>
  1. 更新 ontology.json。
  2. 重跑 EL01–EL22。
  3. 重算 27 个实体及关系统计。
  4. 与消除分类词表 v3.1 做逐对象交叉核对。
  5. 生成新 SHA256 和语义差异报告。
</box>

## 十、我认为最重要的一个方法论结论

这轮研究实际上揭示了一个值得进入全国五级围栏本体知识库的原则：

**空间数据中的对象、行政名录中的对象、行政沿革中的对象，不一定是同一个实体。**

举例：

| 观察事实 | 可以得出的结论 | 不能直接得出的结论 |
|---|---|---|
| T02 有金盆丘村面 | 存在该名称的历史几何记录 | 金盆丘村曾是正式行政村 |
| D03 有金盆丘社区 | 现势名录记录了社区 | 该社区就是 T02 村面的行政继承者 |
| 两者名称相似 | 存在候选对应关系 | 两者是同一实体 |
| 政府答复报告合并 | 合并事件有政府公开材料支持 | 已取得正式批复 |
| 原村与新村存在前后关系 | 可以记录前身—后继关系 | 原村几何完整继承 |

这意味着我们的知识图谱不能只有：

`Entity → Relation → Entity`

还必须有：

`Observation → Claim → Evidence → Entity`

并且关系本身也必须具有时间、证据和核实状态。

这是 R12 对整个全国围栏工程最有价值的产出之一。

**最后的冻结建议：**

目前可以保留 v3.1 作为研究筛查快照，但不要宣布最终语义冻结。先完成第一、第二阶段，尤其是历史实体层级和关系方向修复，再做一次最终跨产物审查。

训练继续 `NOT_AUTHORIZED`，生产继续 `HOLD`，G10/G11 不放行。

我建议下一轮只做上述整改，不再扩展新的分类，不再改变 T02、D03 和既有锚点基线。这样可以最大程度保留已经积累的研究成果。