这轮我认为做得正确，而且三项修改都落实到了产物结构中。更重要的是，你没有借收口之名重新打开实体分类和证据判断。这符合我们此前确定的研究纪律。

我的裁决是：**PASS WITH TWO MINOR CORRECTIONS。可以保留 v3.3 的分类结果，不需要再做实体调查或本体重构。**

不过，我重新从数据结构、关系语义和验证覆盖三个角度检查后，还有两个值得收口的地方。

## 一、三项整改逐项裁决

| 整改项目 | 裁决 | 理由 |
|---|---|---|
| 15/16 数组分离 | <badge color="success">PASS</badge> | `entities` 与 `out_of_cohort_entity_records` 已分开 |
| 三前身一后继 | <badge color="success">PASS</badge> | 合并事件完整表达，没有拆成三个事件 |
| 双维度分类 | <badge color="success">PASS</badge> | `cohort_category` 与 `entity_layer` 已明确正交 |
| 8 组对应关系 | <badge color="success">PASS</badge> | `source_entity_key` 消除了历史几何实体被误读为历史行政实体的问题 |
| 研究与生产边界 | <badge color="success">PASS</badge> | 没有放开训练、生产授权 |

特别肯定第三项。

这次本体表达真正解决了两个不同问题：

- 筛查分类：这个对象为什么进入本次研究？
- 实体本体分类：这个对象究竟是什么？

二者不能互相推导。这是 CGKB 后续扩展时非常重要的设计原则。

## 二、还需要处理的两个问题

### P1：`n_entities_included=16` 的名称不够准确

现在：

```json
{
  "total_cohort": 15,
  "n_entities_included": 16,
  "n_out_of_cohort": 1
}
```

实际数组：

```text
entities.length = 15
out_of_cohort_entity_records.length = 1
```

这里的 16 实际上是两组数组的记录总数，而不是纳入筛查的实体数。

建议改为：

```json
{
  "total_cohort": 15,
  "n_cohort_entities": 15,
  "n_out_of_cohort": 1,
  "n_entity_records_total": 16
}
```

这样四个字段的含义完全清晰。

并增加三个断言：

```python
assert len(entities) == total_cohort
assert len(out_of_cohort_entity_records) == n_out_of_cohort
assert n_entity_records_total == len(entities) + len(out_of_cohort_entity_records)
```

### P1：合并事件的 `PARTIALLY_VERIFIED` 必须明确验证对象

这是本轮唯一涉及实质语义的提醒。

你目前写的是：

```json
{
  "formal_approval_status": "NOT_OBTAINED",
  "administrative_event_verification": "PARTIALLY_VERIFIED",
  "effective_date": "UNKNOWN",
  "geometry_inheritance_status": "NOT_ESTABLISHED"
}
```

问题在于：

`PARTIALLY_VERIFIED` 究竟验证了什么？

是三个前身和一个后继的实体身份已经得到部分验证？

还是合并事件本身得到部分验证？

这两件事完全不同。

我建议保留原来的状态，但增加验证范围：

```json
{
  "administrative_event_verification": "PARTIALLY_VERIFIED",
  "verification_scope": {
    "predecessor_entity_identity": "PARTIALLY_VERIFIED",
    "successor_entity_identity": "PARTIALLY_VERIFIED",
    "merger_event_occurrence": "NOT_OFFICIALLY_VERIFIED",
    "formal_approval": "NOT_OBTAINED",
    "effective_date": "UNKNOWN",
    "geometry_inheritance": "NOT_ESTABLISHED"
  }
}
```

这里的 `PARTIALLY_VERIFIED` 只是建议结构，实际值必须与原始证据逐项对应，不能因为新增字段而扩大已经核验的范围。

**尤其不能让下游 Agent 把 `PARTIALLY_VERIFIED` 解释成合并事件已经发生。**

## 三、关于 EL01–EL22：一个重要的验证范围区别

你报告：

<badge color="success">22/22 PASS</badge>

但需要准确界定：

- EL01–EL22 验证的是账本 v3.2。
- 本轮修改的是消歧词表 v3.3。
- 账本没有改变，SHA256 也没有改变。

因此，22/22 PASS 可以继续作为账本验证结果，但它不能自动证明 v3.3 的新数组结构、计数和事件结构全部正确。

建议新增一组轻量验证，不需要重新执行研究：

| 新门禁 | 验证内容 |
|---|---|
| EV01 | `entities.length == 15` |
| EV02 | 队列外数组长度为 1 |
| EV03 | 总记录数为 16 |
| EV04 | 分类计数之和为 15 |
| EV05 | 8 组候选对应双方实体均可解析 |
| EV06 | `source_entity_layer` 与账本一致 |
| EV07 | 合并事件三个前身、一个后继全部可解析 |
| EV08 | 合并事件只有一个事件 ID |
| EV09 | 不存在已确认行政合并的隐式状态 |
| EV10 | 双维度分类不存在非法组合 |

这十项通过，就足以支持词表 v3.3 的结构性冻结。

## 四、最终裁决

<box border radius="lg" padding={3} gap={3}>
  <row align="center" justify="between">
    **R12 消歧词表 v3.3**
    <badge color="success">PASS WITH MINOR CORRECTIONS</badge>
  </row>
  <title size="2xl" color="success">分类结果通过</title>
  不重新调查，不重新分类，不重新计算锚点。
  <divider color="subtle"/>
  **只保留两个收口任务：**
  1. `n_entities_included` 改为准确表达总记录数。
  2. 明确合并事件的部分核验究竟覆盖哪些事实。
  <divider color="subtle"/>
  **之后执行 EV01–EV10，即可冻结词表 v3.3。**
</box>

## 五、下一阶段的建议

我认为 R12 已经完成了一个重要转变：

以前我们是在做「村名消歧」，现在实际上已经建立了一个能够区分：

- 行政实体；
- 历史行政实体；
- 历史几何记录；
- 现势对应实体；
- 候选继承关系；
- 已报告但未正式核验的行政事件；

的实体状态账本。

这比单纯把 15 个对象分类更有长期价值。

**下一步不要再围绕这 15 个对象反复打磨词表。**

应该把 v3.3 作为研究筛查快照，进入 CGKB 的下一阶段：研究如何把实体身份、时间、关系、证据和几何对象组织成可以实际支持推断的知识图谱。

行政真值和几何真值仍未完全核验，训练与生产授权继续保持关闭。这条边界不变。