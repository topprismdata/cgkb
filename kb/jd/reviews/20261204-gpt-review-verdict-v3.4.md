这次已经非常接近可以正式冻结了。我重新检查了 v3.4 全文、前一轮 v3.3 的整改要求，以及 EV01–EV10 的验证结果。

**我的裁决：结构与分类设计 PASS，但正式发布冻结暂时 HOLD。**

原因不是实体分类、关系分类或研究结论有问题，而是我发现了三个产物一致性问题。其中两个是明确的元数据错误，一个是事件身份与验证记录之间需要补齐的关联。

这次不需要重新研究，也不需要重新分类 15 个对象。

## 一、两项整改：全部通过

| 检查项 | 裁决 | 说明 |
|---|---|---|
| 计数语义 | <badge color="success">PASS</badge> | 15 + 1 = 16，字段定义清楚 |
| 删除歧义字段 | <badge color="success">PASS</badge> | 删除 `n_entities_included` 正确 |
| 合并事件验证范围 | <badge color="success">PASS</badge> | 身份核验与事件核验明确分离 |
| 禁止隐式事件确认 | <badge color="success">PASS</badge> | 明确禁止下游将部分核验解释为合并已发生 |

尤其是第二项，我认为这是一次重要的语义修复。

现在的表达能够区分：

- 前身实体的行政身份；
- 后继实体的行政身份；
- 合并事件是否实际发生；
- 正式批复是否取得；
- 生效日期是否确定；
- 几何是否继承。

这些事实不能被一个 `PARTIALLY_VERIFIED` 混为一谈。

## 二、发现三个需要处理的问题

### P0：文件版本与 gate_id 不一致

你提供的 v3.4 正文：

```json
{
  "gate_id": "R12-ELIMINATION-VERDICT-V3.3",
  "supersedes": "...v3.2.json"
}
```

但实际文件和验证产物都是：

```text
r12-elimination-verdict-v3.4.json

R12-ELIMINATION-VERDICT-V3.4-VALIDATION
```

这意味着：

1. 文件内容声明自己是 v3.3。
2. 文件名声明自己是 v3.4。
3. supersedes 没有指向 v3.3。
4. supersedes_reason 仍然描述上一轮三项整改，没有反映本轮两项修复。

这不是研究错误，但属于正式发布的版本身份错误。

建议：

```json
{
  "gate_id": "R12-ELIMINATION-VERDICT-V3.4",
  "supersedes": "build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.3.json",
  "supersedes_reason": "v3.3 → v3.4：计数字段语义修正、合并事件验证范围明确化，并完成 EV01–EV10 结构验证"
}
```

`correction_block` 也需要核对是否对应本轮实际修订记录，不能仅凭版本递增推断编号。

### P0：合并事件的 relation_id 没有出现在词表正文

EV08：

```json
{
  "check_id": "EV08",
  "status": "PASS",
  "detail": {
    "relation_ids": ["TR-YS-01"]
  }
}
```

但你提供的 `reported_merger_relations_1` 对象没有展示：

```json
"relation_id": "TR-YS-01"
```

这造成一个问题：

验证产物声称事件 ID 为 `TR-YS-01`，但词表正文中没有展示这个 ID。

如果实际文件确实缺少该字段，建议增加：

```json
{
  "relation_id": "TR-YS-01",
  "predecessor_entity_keys": [
    "云山村|官渡镇",
    "桥港村|官渡镇",
    "新安社区|官渡镇"
  ],
  "successor_entity_key": "新云山村|官渡镇"
}
```

同时保证这个 ID 与账本中的关系记录一致。

如果实际文件已经存在该字段，只是本次展示时遗漏，则无需修改数据，只需确认。

**关系 ID 必须是稳定的实体关系标识，而不是验证脚本临时生成的编号。**

### P1：B 级身份支持需要与 Claim 逐条对应

你在本轮明确说明：

> 三个前身与一个后继的行政身份有 B 级文件支持。

但现有词表只在 `verification_scope.note` 中描述这一点，没有展示四个实体分别对应哪些 Claim 和 Evidence。

尤其是前面提供的账本中：

- 云山村对应的派生最高证据等级为 C。
- 本轮又声称三个前身均有 B 级文件支持。

这不一定是矛盾，因为还需要检查 Claim 的实际内容、等级定义及证据归属，但目前不能仅凭摘要确认两者一致。

建议做一个只读核对：

| 对象 | 核对内容 |
|---|---|
| 云山村 | B 级文件是否直接支持其行政身份 |
| 桥港村 | B 级文件是否直接支持其行政身份 |
| 新安社区 | B 级文件是否直接支持其行政身份 |
| 新云山村 | B 级文件是否直接支持其行政身份 |

每项记录对应的 `claim_id`、`evidence_id` 和证据等级。

注意：这只是证据引用核对，不是要求重新研究合并事件。

如果其中某个对象实际只有 C 级支持，就应如实调整对应的 `verification_scope`，不能为了保持四项一致而提高证据等级。

## 三、EV01–EV10 的验证评价

<badge color="success">10/10 PASS</badge>

这组验证的设计是正确的。

尤其值得保留的是你明确区分了两组验证：

| 验证组 | 对象 | 结果 |
|---|---|---|
| EL01–EL22 | Entity Status Ledger v3.2 | 22/22 PASS |
| EV01–EV10 | Elimination Verdict v3.4 | 10/10 PASS |

二者不互相替代，这个声明应进入长期验证规范。

不过，建议再补充三个发布级断言：

- EV11：`gate_id`、文件名、supersedes 版本一致。
- EV12：`relation_id` 在词表与账本中一致，且唯一。
- EV13：合并事件四个实体身份的证据引用与 Claim 记录一致。

这些不是重新执行研究，而是发布完整性验证。

## 四、最终冻结范围

<box border radius="lg" padding={3} gap={3}>
  **CGKB R12 · v3.4 冻结裁决**

  <title size="2xl" color="success">研究内容 PASS</title>
  <divider color="subtle"/>
  | 内容 | 裁决 |
  |---|---|
  | 15 个筛查对象分类 | PASS |
  | 8 组候选对应 | PASS |
  | 1 组合并事件结构 | PASS |
  | 双维度本体表达 | PASS |
  | 计数体系 | PASS |
  | 事件核验范围 | PASS |
  | 文件版本身份 | HOLD |
  | relation_id 完整性 | HOLD |
  | B 级证据引用一致性 | 待核对 |
  <divider color="subtle"/>
  **冻结条件：** 修正版本元数据、确认关系 ID、完成四个实体的 Claim 证据引用核对，并通过 EV11–EV13。
</box>

## 五、我建议从此停止的一件事

这轮完成之后，应该正式关闭 R12 的分类调整循环。

后续规则：

1. v3.4 冻结后，15 个对象的筛查分类不再因普通讨论而改变。
2. 只有出现新的原始证据、正式行政文件或可验证的几何证据，才允许通过新版本变更。
3. 每次变更必须保留旧版本、变更原因、证据引用和语义差异。
4. 不允许把研究候选升级为行政事实。
5. 不允许把研究快照直接用于训练或生产。

**我的最终建议：这次不要再改本体设计。只完成三个发布级核对，然后冻结 R12 v3.4。**

接下来应该把精力转向 CGKB 的推理能力建设：让 Agent 能够利用已经建立的实体、Claim、Evidence、Relation 和 Geometry 进行有证据约束的推断，而不是继续花时间调整词表字段。