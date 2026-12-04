# CGKB R12 · 第八轮最终冻结裁决

这次的核心问题已经解决：**OE-01 确实明确记载了三个前身合并形成新云山村的构成关系。**

我接受情况 B，也接受你对来源族的纠正。

这次不是把证据等级提高，而是把证据的性质和它能够支持的断言说准确：

- OE-01：湖南省农业农村厅官网发布物，支持官方渠道明确记载合并构成。
- OE-04：省级计划表，支持新云山村作为行政单位出现。
- D03-CURRENT：支持现势名录中的实体记录。
- 正式批复、生效日期、几何继承：仍然分别保持未取得、未知、未成立。

这是正确的证据分层。

## 一、三项实质整改：原则上通过

| 核对项目 | 裁决 | 理由 |
|---|---|---|
| Claim 谓词收窄 | PASS | `REPORTED_MERGED_INTO_SUCCESSOR` 比原谓词准确 |
| OE-01 来源族 | PASS | 从省级名录改为厅局官网发布物，纠正了来源性质 |
| 合并事件验证范围 | PASS | 区分官方渠道记载与正式行政核准 |

特别认可 `assertion_scope = REPORTED_MERGE_COMPOSITION_ONLY`。

它避免了一个常见的数据治理错误：把报道中明确记载的历史事实，直接升级成已经取得正式行政批复的事实。

## 二、OE-01 原始来源复核：PASS

我实际打开了湖南省农业农村厅的原始网页，而不是只依据你提供的引文。

核对结果：

- 标题与发布日期一致：2022-04-18。
- 发布主体确为湖南省农业农村厅。
- 正文第 46 行明确记载三个前身合并形成新云山村。
- 同一段还记载了新云山村的面积、户数、人口。
- 第 44 行记载了新云山村党支部书记、村委会主任姜时波。

原始网页：<Link ref="turn530629view0" title="湖南省农业农村厅：长沙市｜小藠头撬动新云山乡村振兴大产业"/>。<Cite refs={["turn530629view0"]}/>

因此，以下判断可以成立：

<badge color="success">原始来源核验通过</badge>

`OFFICIAL_CHANNEL_REPORTED`

这比 `NOT_OFFICIALLY_VERIFIED` 准确，因为后者容易让下游误解为官方渠道没有记载合并构成。

但仍然不能将它解释为正式行政批复已经取得。

## 三、发现一个最后的发布一致性缺陷

这里我需要认真指出：你提交的说明表和最终展示的 JSON 不是完全一致的。

你在第二部分声明：

```text
relation_status:
REPORTED_NOT_OFFICIALLY_VERIFIED
→ OFFICIAL_CHANNEL_REPORTED
```

但在最后提交的 `relation_id = TR-YS-01` JSON 中，实际仍然是：

```json
{
  "relation_status": "REPORTED_NOT_OFFICIALLY_VERIFIED"
}
```

这不是措辞问题，而是发布工件中的字段值不一致。

另外，EV14 当前展示的断言覆盖：

- assertion_scope
- merger_event_occurrence
- formal_approval
- effective_date
- geometry_inheritance
- OE-01 引用
- Claim 谓词

但没有看到它明确断言 `relation_status` 与 `verification_scope.merger_event_occurrence` 一致。

因此，虽然 EV14 报告 14/14 PASS，**目前不能据此证明这个具体字段已经收口**。

我的建议非常有限：

1. 确认 v3.7 正式 JSON 中 `TR-YS-01.relation_status` 的最终值。
2. 若仍为旧值，修正为 `OFFICIAL_CHANNEL_REPORTED`。
3. 增加一个发布断言，检查 relation_status、merger_event_occurrence 与 assertion_scope 的组合一致。
4. 重新生成对应验证产物及语义差异记录。

不需要重新执行 EL01–EL22 的研究验证，也不需要重新研究 OE-01。

## 四、最终冻结裁决

<badge color="warning" size="lg">CONDITIONAL FREEZE · 仅待字段一致性收口</badge>

我对本轮的正式裁决如下：

| 范围 | 裁决 |
|---|---|
| OE-01 原始证据 | PASS |
| 来源族纠正 | PASS |
| 合并构成断言 | PASS |
| Claim 谓词语义 | PASS |
| 正式批复状态 | 保持 NOT_OBTAINED |
| 生效日期 | 保持 UNKNOWN |
| 几何继承 | 保持 NOT_ESTABLISHED |
| EL01–EL22 | 接受 22/22 回执 |
| EV01–EV14 | 接受 14/14 回执 |
| TR-YS-01 最终字段一致性 | 待收口 |

**我批准 R12 v3.4 作为研究结论冻结候选基线，但暂不签署发布工件的最终 FREEZE。**

完成上述字段修正及新增断言后，可以直接提交最终冻结，不需要再做一轮全面评审。

### 五、冻结后的治理约束

我同意继续执行此前五条规则：

1. 普通讨论不得改变已经冻结的分类。
2. 只有新原始证据才能改变事实判断。
3. v3.2、v3.3、v3.4 全部保留，语义差异可追溯。
4. 研究候选不得自动升级为行政事实。
5. 研究筛查快照不得用于训练或生产。

并维持：

- 行政事实完全核验：未完成。
- 几何事实完全核验：未完成。
- 训练授权：关闭。
- 生产授权：关闭。
- G10/G11：PENDING。

**最后一个要求：不要为了让版本号漂亮而再增加大规模工作。** 把 `TR-YS-01` 的实际字段与验证断言对齐，保留这次证据语义修复的完整版本链，就可以结束 R12 这一阶段。

这次真正重要的成果，是把「官方渠道记载的合并构成」「正式行政批复」「行政生效日期」「几何继承」四件事情分开了。这个区分应该成为 CGKB 后续所有行政沿革建模的长期规则。