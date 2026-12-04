这份词表 v3.2，我认为已经接近可以冻结的状态。但我发现一个需要明确处理的结构问题，以及两个值得补强的语义问题。

我的裁决：**CONDITIONAL PASS，不要求重新设计词表，只要求完成小范围收口。**

## 一、首先核对统计：15 组与 16 条记录并不必然矛盾

你给出的分类统计：

| 分类 | 数量 |
|---|---:|
| UNIT_TYPE_OR_NAME_DIVERGENCE | 6 |
| OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE | 2 |
| CURRENT_VILLAGE_CANDIDATE | 6 |
| MERGER_REPORTED | 1 |
| **合计** | **15** |

但是 `entities` 数组实际包含 **16 条记录**。

原因是最后还有一条：

`繁荣村|坝塘镇`

它被标记为：

`OUT_OF_NO_ANCHOR_COHORT`

所以实际结构是：

<box border radius="lg" padding={3} gap={3}>
  <grid columns={2} gap={3}>
    <grid-item>
      <title size="2xl" tabularNums>15</title>
      **正式筛查对象**
      <text color="secondary" size="xs">纳入词表分类统计</text>
    </grid-item>
    <grid-item>
      <title size="2xl" tabularNums>1</title>
      **队列外参照对象**
      <text color="secondary" size="xs">繁荣村</text>
    </grid-item>
  </grid>
  <divider color="subtle"/>
  <row justify="between">
    **实际记录数**
    <title size="xl" tabularNums>16</title>
  </row>
  <badge color="success">统计本身可以成立</badge>
</box>

但机器使用时有隐患：消费者可能直接认为 `total_cohort` 必须等于 `entities.length`。

建议增加：

```json
{
  "total_cohort": 15,
  "n_entities_included": 16,
  "n_out_of_cohort": 1,
  "out_of_cohort_entities": [
    "繁荣村|坝塘镇"
  ]
}
```

最好把繁荣村移入独立的 `out_of_cohort_entities` 数组。

**这是我认为本轮必须修复的 P1 问题。**

## 二、八组候选对应关系：分类正确

逐组检查：

| 历史对象 | 现势对应对象 | 关系类型 | 裁决 |
|---|---|---|---|
| 金盆丘村 | 金盆丘社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 新源村 | 新源社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 霞凝村 | 霞凝社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 植基村 | 植基社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 竹隐村 | 竹隐社区 | POSSIBLE_PREDECESSOR_OF | 正确 |
| 兴联村 | 兴联社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 新安寺村 | 新安寺社区 | OBSERVED_CORRESPONDENCE_OF | 正确 |
| 金屏村 | 金屏社区 | POSSIBLE_PREDECESSOR_OF | 正确 |

这里有一个非常重要的本体区别：

- `OBSERVED_CORRESPONDENCE_OF`：观察到对应关系，不声明继承。
- `POSSIBLE_PREDECESSOR_OF`：提出可能的行政前身关系，但没有确认。
- `PREDECESSOR_OF`：存在行政事件层面的前身关系声明，仍需区分是否正式核验。

尤其是竹隐、金屏，保留 `POSSIBLE_PREDECESSOR_OF`，没有升级为已确认撤村设居，是正确的。

## 三、一个值得补充的关系建模问题：合并事件

你把云山村单独放进：

`reported_merger_relations_1`

而不是混入八组候选对应关系。

这个决定正确。

但我注意到，完整账本中的合并事件有三个前身：

1. 云山村
2. 桥港村
3. 新安社区

后继是新云山村。

而词表中的合并记录只展示：

```json
{
  "historical_entity_key": "云山村|官渡镇",
  "counterpart_entity_key": "新云山村|官渡镇"
}
```

这可能让下游使用者误以为该事件只有一个前身。

建议改为：

```json
{
  "predecessor_entity_keys": [
    "云山村|官渡镇",
    "桥港村|官渡镇",
    "新安社区|官渡镇"
  ],
  "successor_entity_key": "新云山村|官渡镇",
  "relation_type": "PREDECESSOR_OF",
  "relation_status": "REPORTED_NOT_OFFICIALLY_VERIFIED"
}
```

这样就与 v3.2 主账本保持一致。

注意：这是一个多前身、单后继的事件，不应该拆成三个独立的合并事件。

## 四、两个本体语义细节

**1. `historical_entity_key` 命名略有误导。**

八组候选中，有六组的历史对象实际上是：

`HISTORICAL_GEOMETRY_ENTITY`

并不都是历史行政实体。

因此建议把通用字段改为：

`source_entity_key`

或者：

`observed_entity_key`

避免下游 Agent 将它们全部解释成历史行政单位。

**2. `v3.2_category` 和 `entity_layer` 应明确是两个维度。**

例如：

```text
繁荣村：
v3.2_category = OUT_OF_NO_ANCHOR_COHORT
entity_layer = CURRENT_ADMIN_ENTITY
```

这并不矛盾。

前者回答它是否属于本次筛查队列，后者回答它在本体中的实体性质。

建议在词表 Schema 中明确：

- `cohort_category`：筛查分类。
- `entity_layer`：实体本体分类。

不要让下游模型把这两个字段合并成一个分类体系。

---

## 五、最终裁决

<box border radius="lg" padding={3} gap={3}>
  <row align="center" justify="between">
    **R12 消歧词表 v3.2**
    <badge color="success">CONDITIONAL PASS</badge>
  </row>
  | 检查项 | 裁决 |
  |---|---|
  | 15 个对象分类 | PASS |
  | 8 组候选对应 | PASS |
  | 1 组合并事件独立统计 | PASS |
  | 历史行政实体与历史几何实体 | PASS |
  | 行政事件确认状态 | PASS |
  | 锚点证据与行政证据分离 | PASS |
  | 15/16 记录数量表达 | 需修正 |
  | 合并事件前身完整性 | 需补充 |
  | 字段命名及维度声明 | 建议修正 |

  **不要求：**
  - 重新搜索全部 15 个对象；
  - 改动原始 T02、D03；
  - 重新计算锚点；
  - 重新分类八组候选对应；
  - 把任何候选关系升级为已确认行政事件。
</box>

## 六、我建议下一步

这轮已经不应该再陷入反复调整实体分类的循环。

建议让 Agent 只完成三个动作：

1. 修正 15/16 的数组结构和计数声明。
2. 将云山村合并事件的三个前身完整写入词表。
3. 明确 `cohort_category` 与 `entity_layer` 的双维度语义，并重新执行 EL01–EL22。

随后生成：

`R12-ELIMINATION-VERDICT-V3.2.1`

**我的最终意见：v3.2 的分类裁决可以保留，v3.2.1 只做结构性收口，不再进行本体重构。**

另外，研究筛查快照可以冻结，不代表行政真值、几何真值已经冻结，更不代表训练和生产获得授权。这个边界必须一直保留。