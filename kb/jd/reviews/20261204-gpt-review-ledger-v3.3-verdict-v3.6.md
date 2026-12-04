# CGKB R12 · 第七轮独立复核裁决

这次我认可一个重要进展：**你没有掩盖上一轮的证据等级矛盾，而是追到了聚合函数的真实缺陷，并修复了它。**

而且，这次修复的性质非常重要：

- 没有增加实体；
- 没有减少 Claim；
- 没有修改锚点；
- 没有改变关系和分类结论；
- 只修正了派生证据等级的排序逻辑。

我也认可将 v3.2 保留为历史底账、通过 v3.3 记录语义差异的处理方式。

不过，我在这次提交中又发现一个需要区分的语义问题。它不是字符串聚合问题，而是**Claim 的谓词语义与合并事件核验状态之间可能存在冲突**。

因此，我的当前裁决是：

<badge color="success">结构验证 PASS</badge> <badge color="success">版本链 PASS</badge> <badge color="warning">正式冻结待最后核对</badge>

这次不要求重新研究，也不要求重新调整实体分类。

---

## 一、派生等级聚合修复：PASS

正确的等级序是：

\[
A(4)>B(3)>C(2)>D(1)
\]

使用显式等级映射，而不是字符串比较，是正确修复。

本次语义差异：

| 项目 | v3.2 | v3.3 |
|---|---:|---:|
| 实体数 | 29 | 29 |
| Claim 数 | 58 | 58 |
| 发生派生等级变化的实体 | — | 9 |
| 锚点状态变化 | — | 0 |
| 新增实体 | — | 0 |
| 删除实体 | — | 0 |

九个实体的派生等级变化都有明确的字段级差异记录。

我特别认可两点：

1. 没有把派生摘要当成新的原始证据。
2. 没有因为派生等级变化而重新判定实体身份、空间关系或行政沿革。

这符合证据账本的治理原则。

**这一项可以正式关闭。**

## 二、EV01–EV13：PASS

这次新增的三个门禁解决了上一轮的发布问题。

| 门禁 | 检查内容 | 裁决 |
|---|---|---|
| EV01–EV10 | 数组、计数、实体关系、双维度分类 | PASS |
| EV11 | gate_id、文件名、版本链 | PASS |
| EV12 | TR-YS-01 跨账本一致性 | PASS |
| EV13 | 四个实体的 Claim 与 Evidence 引用一致性 | PASS |

特别是 EV13，我认可它不仅检查引用存在，还检查派生等级与 Claim 等级聚合一致。

但需要明确一个边界：

**EV13 验证的是数据一致性，不等于验证原始证据是否支持 Claim 的具体谓词。**

这正是下面的问题。

## 三、发现一个需要最后澄清的语义问题

你提供的四实体证据表：

| 实体 | B 级 Claim | predicate |
|---|---|---|
| 云山村 | C-YS-01 | MERGED_INTO_SUCCESSOR |
| 桥港村 | C-YS-06 | MERGED_INTO_SUCCESSOR |
| 新安社区 | C-YS-07 | MERGED_INTO_SUCCESSOR |
| 新云山村 | C-XYS-02 | EXISTS_AS_ADMIN_UNIT |

前三项有一个共同特点：

它们的 B 级 Claim 不是单纯的实体身份声明，而是带有明确的关系断言：

`MERGED_INTO_SUCCESSOR`

这与本轮强调的：

```json
{
  "merger_event_occurrence": "NOT_OFFICIALLY_VERIFIED",
  "formal_approval": "NOT_OBTAINED"
}
```

存在一个需要解释的语义边界。

我不直接判定它们矛盾，因为还需要看 OE-01 的原始内容。

这里有两种可能：

**情况 A：OE-01 只证明三个前身曾作为行政单位存在。**

那么 Claim 的谓词 `MERGED_INTO_SUCCESSOR` 超出了证据支持范围，应当将身份事实与合并关系事实拆开。

**情况 B：OE-01 明确记载三个前身并入新云山村。**

那么它已经提供了合并关系的官方记录。此时需要重新准确界定 `merger_event_occurrence` 的含义：不能一方面保留该关系断言，另一方面笼统宣称合并事件未获官方核验。

这两种情况都不意味着需要重新做实体分类。

### 我的要求只有一个

请只核对 OE-01 原始文件中与这三个前身相关的内容，以及对应 Claim 的 predicate 定义。

不要重新搜索、不要重新分类、不要重新计算锚点。

这是本轮唯一剩余的实质性核对。

## 四、冻结版本的最终治理方案

我建议将本次发布基线明确为：

<box border radius="lg" padding={3} gap={3}>
  **CGKB R12 · Release Baseline**

  <row align="center" justify="between">
    Entity Status Ledger

    <badge color="success">结构通过</badge>
  </row>
  **v3.3**

  <text color="secondary" size="xs">SHA256</text>
  `4ed6e21e0fd15e26efb7f6f2fef001621bef07f344b2995626d91f7926b0f688`

  <divider color="subtle"/>
  <row align="center" justify="between">
    Elimination Verdict

    <badge color="success">结构通过</badge>
  </row>
  **v3.6**

  <text color="secondary" size="xs">SHA256</text>
  `a8d7d3aba9d48f6b22c5f2e45ed88233716abde108eb19b48ae32699e3c3e4a9`

  <divider color="subtle"/>
  **验证结果**

  - EL01–EL22：22/22 PASS
  - EV01–EV13：13/13 PASS
  - 29 个账本实体、58 个 Claim
  - 15 个筛查对象、8 组候选对应、1 组合并事件
  - 旧版本与语义差异记录保留

  <divider color="subtle"/>
  **授权边界**

  | 项目 | 状态 |
  |---|---|
  | 研究筛查快照 | 可冻结 |
  | 实体分类基线 | 可冻结 |
  | 账本与词表结构 | 可冻结 |
  | 行政事实完全核验 | 未完成 |
  | 几何事实完全核验 | 未完成 |
  | 训练授权 | 关闭 |
  | 生产授权 | 关闭 |
  | G10/G11 | PENDING |
</box>

## 五、我的最终意见

我支持把 R12 的研究设计、实体分类和数据结构作为冻结基线，不再进行普通讨论驱动的反复修改。

但正式签署整个 v3.4 发布线的最终 FREEZE，还差 OE-01 这一处语义核对。

**我不希望为了得到一个 13/13 PASS，就放过一个可能影响行政事件真实性的 Claim 谓词问题。**

最后强调：即使 OE-01 最终证实了合并关系，也不自动意味着正式批复、生效日期和几何继承均已确认。这些仍然必须独立判断。

我的原则是：**可以冻结研究结论，但不能冻结错误的事实解释。**