这一轮我认为有实质性进展。尤其是你没有停留在修正文案，而是追溯到距离函数、重跑依赖链、重新生成产物，再同步下游文档。这符合我们一直要求的证据闭环。

但是，我对账本 v3 的审查结论是：

<badge color="warning">CONDITIONAL PASS / 暂不批准冻结</badge>

**整体本体设计方向正确，但目前仍存在几处实体身份与观察状态之间的语义泄漏。** 其中有两处会直接影响账本最核心的可信度，不能因为 EL01–EL12 显示 PASS 就放行。

下面逐项裁定。

# 一、先回答此前指出的两处问题

## 1. 繁荣村队列迁移解释

<badge color="success">方向正确，接受</badge>

你现在的表述修正了原来的逻辑错误：

> P0-A 修正后，繁荣村由旧记录级无锚点队列移出实体级无锚点队列；集合迁移回执显示共同 14、移出 1、新增 1、并集 16。除繁荣村的统计单位纠正及永福村的实体级补入外，无其他成员变化。

这次修正有三个优点：

- 明确了旧记录级与新实体级的统计单位差异。
- 明确了繁荣村是移出成员，而不是始终在队列外。
- 使用生成式文本关联集合迁移结果，减少人工维护造成的陈述漂移。

集合数字也符合：

\[
14+1+1=16
\]

旧集合和新集合各有 15 个成员，共同成员 14 个。

**裁定：这一项关闭。**

## 2. 906.94 m 距离错误

<badge color="success">修复方向正确，数值暂予接受</badge>

原来的 `deg2m()` 将整个度数距离乘以纬度余弦，确实会错误压缩纬度方向的距离。

正确的局部近似应该分别处理：

\[
\Delta x \approx R\cos(\varphi_0)\Delta\lambda
\]

\[
\Delta y \approx R\Delta\varphi
\]

你现在给出的结果：

| 指标 | 新结果 |
|---|---:|
| 两部件最近间距 | 976.8 m |
| Haversine 交叉验证 | 979.95 m |
| 差异 | 3.15 m |
| 锚点至 FID 1209 | 2921.8 m |
| 质心距离 | 4404.45 m |

方向和数量级合理。

不过有一个尚未完全关闭的技术细节：

**976.8 m 与 979.95 m 的差异不能仅凭两个结果就认定为投影误差。**

需要在审计产物中明确：

1. 等距圆柱投影使用的标准纬线或参考纬度。
2. 两个最近点的经纬度坐标。
3. 976.8 m 的具体计算过程。
4. 979.95 m 是对同一对最近点进行 Haversine 计算，还是重新求解球面最近点。
5. 两种方法采用的地球半径是否一致。

尤其是 Haversine 是球面距离，而不是严格的椭球测地距离。

建议把这一项作为距离算法的复核记录，而不是再重新修改现有数字。

**裁定：原 906.94 m 错误已关闭；新距离的独立数值复核仍为 CONDITIONAL。**

---

# 二、账本 v3 的核心设计评价

先说设计上值得保留的地方。

这次最重要的进步不是增加了多少字段，而是你开始真正区分六类不同的问题：

| 维度 | 回答的问题 | 评价 |
|---|---|---|
| entity_identity_status | 这个行政实体是什么身份？ | 正确 |
| observation_status | 在哪个名录中观察到了它？ | 正确 |
| temporal_validity | 它在哪个时间区间有效？ | 正确 |
| verification_status | 证据核验到了什么程度？ | 正确 |
| entity_relation | 与其他实体存在什么生命周期关系？ | 正确 |
| anchor_block | 锚点身份、空间关系、质量、几何完整性如何？ | 正确 |

尤其是：

- 行政事件与观测标签变化分表。
- 实体身份与名录观察状态分离。
- 锚点身份匹配与空间关系分离。
- 明确禁止隐式维度传播。

这些设计都应该保留，不建议推倒重做。

但是，设计原则正确，不等于当前数据已经遵守了这些原则。

# 三、发现的实质性问题

## P0-1：历史实体与现势实体仍然发生了身份混淆

这是本轮最重要的问题。

你在账本中明确声明：

> OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 不得推出已发生的正式撤村设居事件。

同时：

> UNIT_TYPE_OR_NAME_DIVERGENCE 不得推出「撤村设居」或「始终为社区」。

这两个原则正确。

但实际实体记录仍然存在矛盾。

例如：

**金盆丘村｜青竹湖镇**

实体记录：

```json
{
  "entity_key": "金盆丘村|青竹湖镇",
  "entity_identity_status": "CURRENT_CANDIDATE",
  "observation_status": "OBSERVED_IN_LATEST_SNAPSHOT"
}
```

对应的 claim 却是：

> D03 现势名录青竹湖街道含「金盆丘社区」（社区类型），无同名行政村。

问题在于：

- 当前名录观察到的是金盆丘社区。
- 账本中的实体键是金盆丘村。
- T02 同期存在金盆丘村面。
- 你已经承认无法判断这是同一实体、历史遗留面，还是跨来源分类差异。

因此，不能直接把社区的现势观察归到村实体上。

同类问题还出现在：

| 实体键 | 当前记录中的现势对应对象 |
|---|---|
| 金盆丘村｜青竹湖镇 | 金盆丘社区 |
| 新源村｜青竹湖镇 | 新源社区 |
| 植基村｜青竹湖镇 | 植基社区 |
| 兴联村｜新港镇 | 兴联社区 |
| 新安寺村｜新港镇 | 新安寺社区 |
| 霞凝村｜青竹湖镇 | 霞凝社区 |
| 金屏村｜跳马镇 | 金屏社区 |
| 竹隐村｜新港镇 | 竹隐社区 |

这些对象的共同问题是：

**当前名录确实出现了一个对应名称，但并没有充分证明它就是历史村级实体本身。**

### 我的裁决

建议将实体拆成两个层次：

- `PREDECESSOR_ENTITY`：历史村级实体。
- `CURRENT_COUNTERPART_ENTITY`：当前名录中实际出现的社区或其他实体。

然后用关系连接：

- `POSSIBLE_SUCCESSOR_OF`
- `OBSERVED_COUNTERPART_OF`
- `SAME_ENTITY_UNVERIFIED`
- `SUCCESSION_UNVERIFIED`

注意，这些关系也不应该自动认定为行政沿革。

如果无法证明继承关系，就只建立候选对应关系。

这样才能真正实现你提出的 no implicit propagation。

**整改要求：历史村实体的 observation_status 不得因为一个未经证明的现势对应对象而自动变成 OBSERVED_IN_LATEST_SNAPSHOT。**

## P0-2：云山村（官渡镇）的观察状态错误

这个问题比一般的字段不一致更直接。

当前记录：

```json
{
  "entity_key": "云山村|官渡镇",
  "entity_identity_status": "HISTORICAL_MERGED_PREDECESSOR",
  "observation_status": "OBSERVED_IN_LATEST_SNAPSHOT"
}
```

但是 claim C-YS-03 实际说的是：

> D03 官渡镇含新云山村行政村，无云山村。

这条证据恰恰说明：

- 旧云山村不在最新名录。
- 新云山村在最新名录。
- 两者存在合并关系的证据。

因此，旧云山村不能因为新云山村出现，就被标记为最新名录观察到。

建议：

```json
{
  "entity_key": "云山村|官渡镇",
  "entity_identity_status": "HISTORICAL_MERGED_PREDECESSOR",
  "observation_status": "OBSERVED_HISTORICALLY_ONLY"
}
```

同时，将新云山村作为独立实体记录。

这里必须强调：

**实体的继承关系不等于实体身份的延续。**

这是整个账本最需要严格执行的原则之一。

## P1-1：清江村（中和镇）的观察状态与 claim 不一致

你写的是：

```json
{
  "entity_key": "清江村|中和镇",
  "observation_status": "OBSERVED_HISTORICALLY_ONLY"
}
```

但是 C-QJ-03 明确写：

> D03 中清江村出现两次：社港镇与中和镇。

那么，如果这条 D03 数据属实，中和镇清江村也出现在最新名录。

这里有两种可能：

1. C-QJ-03 的 subject_entity_key 不正确，应当拆分成两条 claim。
2. D03 的实际记录并非你描述的情况，需要回查原始记录。

不能同时保留当前状态和当前 claim。

另外，建议不要让一条 claim 的 subject 指向社港镇，却把中和镇的观察事实也混在里面。

**一条 claim 应当尽量只陈述一个主体实体的事实。**

## P1-2：AMap POI 的证据等级定义不一致

你定义：

```json
{
  "family_id": "AMAP_POI",
  "evidence_grade_cap": "B"
}
```

而证据等级定义是：

- A：官方调整公告或现行名录直接证明。
- B：政府正式公开文件明确支持。
- C：可追溯二手资料、现势名录、地名志快照。
- D：缺席、邻接、名称或间接关系推断。

但 AMap POI 是地图平台收录数据，不是政府正式公开文件。

因此：

- AMap POI 不应仅因为名称和空间匹配就获得 B 级行政证据。
- C-QJ-04 的 B 级证据需要重新检查。
- 繁荣村 C-FS2-03 同样需要检查。

我建议区分两种证据：

1. **行政身份证据等级**：A/B/C/D。
2. **空间观测质量**：定位精度、几何一致性、匹配唯一性等。

不要用行政证据等级替代空间数据质量等级。

这也能避免以后将一个定位准确的 POI 错当成行政身份的强证据。

## P1-3：云山村合并事件的确认状态矛盾

目前有三个表述：

实体关系：

```json
"relation_status": "REPORTED_NOT_OFFICIALLY_VERIFIED"
```

行政事件：

```json
"relation_type": "MERGER_REPORTED",
"is_confirmed_administrative_event": true,
"formal_approval_status": "NOT_OBTAINED"
```

这三者没有统一的语义。

省政府公开答复确实可以支持合并事实的报告，但没有取得正式调整批复。

我建议把两个概念拆开：

| 字段 | 建议值 |
|---|---|
| reported_event_status | REPORTED_IN_GOVERNMENT_RESPONSE |
| formal_approval_status | NOT_OBTAINED |
| administrative_event_verification | PARTIALLY_VERIFIED |
| effective_date | UNKNOWN |
| geometry_inheritance_status | NOT_ESTABLISHED |

是否保留 `is_confirmed_administrative_event`，取决于你对 confirmed 的严格定义。

如果 confirmed 指正式行政调整已经取得原始批准文件，那么当前不能为 true。

如果指政府正式答复明确确认发生过合并，则必须把它命名为另一种确认，不能与正式批复确认混用。

---

# 四、EL01–EL12 门禁重新裁定

你现在的门禁全部 PASS，我不接受原样通过。

根据提交的 v3 全文，我的独立复核如下：

| 门禁 | 原状态 | 我的裁定 | 原因 |
|---|---|---|---|
| EL01 身份与观察状态 | PASS | <badge color="danger">HOLD</badge> | 历史实体与现势对应对象混淆 |
| EL02 Claim 覆盖 | PASS | PASS | 18 个实体均有 claim |
| EL03 证据等级落在 claim 级 | PASS | PASS | 结构设计正确 |
| EL04 来源族独立性 | PASS | PASS | UNKNOWN 标注诚实 |
| EL05 枚举合法性 | PASS | PARTIAL | 缺少完整 verification_status 枚举定义 |
| EL06 三类关系分表 | PASS | PASS | 设计正确 |
| EL07 关系证据及 counterpart | PASS | PARTIAL | 关系主体与 counterpart 的语义仍有问题 |
| EL08 旧锚点状态继承 | PASS | HOLD | 声称存在的 legacy_five_class_anchor_status 未出现在提交的全文中 |
| EL09 队列迁移 | PASS | PASS* | 迁移回执数字一致，未独立读取底层文件 |
| EL10 发布资格分离 | PASS | PASS | research/training/production 区分合理 |
| EL11 无隐式维度传播 | PASS | <badge color="danger">HOLD</badge> | 实际记录存在跨维度传播 |
| EL12 身份匹配与空间关系分离 | PASS | PASS | 结构设计正确 |

另外，EL08 有一个很具体的问题：

你在门禁描述中说：

`anchor_block.legacy_five_class_anchor_status` 直接取自对账产物。

但提交的所有实体 `anchor_block` 中都没有这个字段。

如果这是完整 JSON，那么 EL08 不能通过。

如果只是门禁引用了一个实际上没有输出的字段，也必须修正。

---

# 五、繁荣村：我认为仍然应该单独保留为重点案例

<AsyncImage query="rural village landscape Hunan China countryside aerial view" aspectRatio="16:5" width="100%"/>

繁荣村现在的状态值得特别注意。

它具有：

- D03 现势行政村记录。
- 省级历史名单支持。
- T02 同码双行。
- 两个几何部件 IoU=0。
- 两个部件相距约 977 m。
- 3 个锚点全部落在 FID 1210。

这说明它至少有三种不同的事实：

1. 行政实体身份有较强支持。
2. 锚点空间关系有明确观测。
3. 几何完整性存在重大冲突。

这三件事不应该互相抵消。

我特别赞成你将其保留为：

`CURRENT_CANDIDATE + VERIFIED anchor quality + BBOX_OVERLAP_DISJOINT_GEOMETRY`

但这里的 VERIFIED 只代表当前锚点身份及空间观测质量达到你定义的标准，不能解释成几何完整性已经验证。

你已经正确地把几何完整性单独标记为冲突。

这一点不要为了让账本看起来整齐而修改。

---

# 六、下一轮整改建议：只做语义收口，不重构本体

我不建议你再做一轮大规模架构设计。

v3 的整体结构已经足够好。下一轮只需要处理下面六件事。

<box border radius="lg" gap={3} padding={3}>
  **R12 v3.1 收口清单**

  <badge color="danger">必须修复</badge>
  <list marker="number" gap={2}>
    <list-item>修正历史实体与现势对应实体的 observation_status，特别是 8 个村→社区或疑似对应案例。</list-item>
    <list-item>修正官渡镇云山村：旧实体应与新云山村分离。</list-item>
    <list-item>修正清江村（中和镇）的 D03 观察状态及 C-QJ-03 的主体归属。</list-item>
  </list>
  <divider color="subtle"/>
  <badge color="warning">需要收口</badge>
  <list marker="number" gap={2}>
    <list-item>统一 AMAP_POI 的行政证据等级与空间观测质量。</list-item>
    <list-item>统一云山村 MERGER_REPORTED 与 confirmed 的语义。</list-item>
    <list-item>修复 EL05、EL08 的门禁定义和实际字段对应关系。</list-item>
  </list>
</box>

建议最终生成：

- `r12-entity-status-ledger-v3.1.json`
- `r12-entity-status-ledger-validation-v3.1.json`
- `r12-entity-status-ledger-semantic-diff-v3-v3.1.json`

其中 semantic diff 非常重要。

必须证明：

- 哪些实体的状态改变了。
- 哪些 claim 被拆分或修正。
- 哪些关系没有改变。
- 哪些锚点状态完全保持不变。
- 哪些历史结论仍然有效。

不要覆盖 v2 或 v3。

---

# 七、最终裁决

<title size="xl">CONDITIONAL PASS</title>

我认可本轮完成的两项技术纠错，也认可 v3 的本体设计方向。

但我暂时不批准 v3 冻结，原因不是缺少更多数据，而是：

**你已经设计了一个禁止身份、观察、时态、沿革相互推导的账本，但目前部分实体记录仍然在用现势对应对象证明历史实体的现势存在。**

这恰恰是本体设计最需要避免的错误。

我建议本轮不要再扩大研究范围，也不要重新检索一批数据。先把这几个语义问题收口。

完成之后，我愿意重新进行一次只针对 v3.1 的最终冻结审查。届时重点检查实体状态、关系表、证据等级、门禁与历史版本差异，不再重新讨论已经通过的架构设计。