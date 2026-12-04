# CGKB R12 · 六项P0收口独立复审裁决

**评审日期：2026-12-04**

先给结论：本轮明显比勘误第18/19块严谨，特别是P0-4的自我纠错、双总体分母、claim级证据和实体级队列迁移，都是实质性进步。

但我发现了三个不能忽略的问题：

1. **P0-1的实体级无锚点定义与繁荣村移出理由存在文字上的直接矛盾。**
2. **P0-2/P0-3仍然把观测到的名称类型变化与正式行政转制事件混在了一起。**
3. **P0-6的646条记录与651条几何记录存在内部口径冲突。**

因此，我不批准本轮全部六项P0直接宣告关闭，也不批准15个对象的最终分类立即冻结。

<box border radius="lg" padding={3} gap={3}>
  <title size="lg">本轮复审总表</title>
  {#each [{p:"P0-1",s:"PARTIAL",d:"实体级锚点规则存在文字矛盾"},{p:"P0-2",s:"PARTIAL",d:"时态与事件语义仍未完全正交"},{p:"P0-3",s:"PARTIAL",d:"两条村→社区正式转制声明过强"},{p:"P0-4",s:"PARTIAL",d:"自我纠错合理，原始抽取证据尚未独立复核"},{p:"P0-5",s:"CLOSED*",d:"双总体设计及差集用途已明确"},{p:"P0-6",s:"PARTIAL",d:"646与651的记录级定义冲突"}] as r}
    <row align="center">
      **{r.p}**
      <spacer/>
      <badge color={r.s==="CLOSED*"?"success":"warning"}>{r.s}</badge>
    </row>
    <text color="secondary" size="sm">{r.d}</text>
  {/each}
  <divider/>
  <row align="center">
    **15对象最终分类冻结**
    <spacer/>
    <badge color="danger">HOLD</badge>
  </row>
  <row align="center">
    **Training**
    <spacer/>
    <badge color="danger">NOT_AUTHORIZED</badge>
  </row>
  <row align="center">
    **Production**
    <spacer/>
    <badge color="danger">HOLD</badge>
  </row>
  <caption>* P0-5按所提供的结构和口径说明接受；尚未对矩阵原始数据进行机器复算。</caption>
</box>

特别说明：我已经完整阅读本轮投送文本，但没有收到四个JSON产物的实际字节、原始百度抽取文件或脚本。因此，本次是对证据结构、逻辑一致性和声明适格性的独立复审，不是对SHA256、Python执行结果和全部数据的机器复算。不能把报告中写明的PASS当作我已经亲自验证的PASS。

---

## 一、P0-1：集合迁移回执

<badge color="warning">PARTIAL</badge>

这是本轮最需要优先修复的一项。

### 1.1 繁荣村移出逻辑本身是合理的

你提供的事实：

- 同一19位村级代码；
- 两个几何部件；
- FID 1209、1210；
- IoU=0；
- 相距906.94米；
- 三个不同POI均落在FID 1210；
- FID 1209没有锚点。

这意味着繁荣村这个行政实体并非没有锚点。

如果R12的研究问题是：

> 一个行政村实体是否至少存在一个可关联的村级锚点？

那么实体级判断应当是：

\[
A(e)=\sum_{g\in G(e)} A(g)
\]

其中：

- \(G(e)\)：实体包含的几何部件；
- \(A(g)\)：部件内部的有效锚点数量。

实体无锚点的条件是：

\[
A(e)=0
\]

繁荣村：

\[
A(e)=0+3=3
\]

因此移出无锚点队列是正确的。

但是，这并不意味着繁荣村的几何问题已经解决。FID 1209仍然是一个没有锚点的独立几何部件。

### 1.2 你当前的定义写错了

投送包第32行写的是：

> 任一面内无锚点即无锚点。

这与上述实际计算完全矛盾。

因为繁荣村的FID 1209确实没有锚点。如果按照这句话执行，繁荣村应该仍在无锚点队列中。

你真正想表达的应该是：

> 以19位村级代码为实体主键，将同一实体的全部几何部件合并进行锚点判断；仅当全部几何部件均不存在有效锚点时，才将实体判为无锚点。

建议明确分成两个字段：

```yaml
entity_anchor_status: VALID_ANCHOR

component_anchor_coverage:
  total_components: 2
  components_with_anchor: 1
  components_without_anchor: 1

geometry_integrity_status: CONFLICT_OPEN
```

这样就不会把「实体有锚点」误解成「每个几何部件都有锚点」。

### 1.3 五个同码多部件实体的穷举有价值，但还差一个门禁

你已经列出全部五个实体，并且没有只检查繁荣村。

这是正确的审计方法。

不过，应该同时输出：

- entity_anchor_count；
- component_anchor_count；
- component_geometry_fingerprint；
- component_pairwise_intersection；
- component_pairwise_distance；
- entity_anchor_status；
- component_coverage_status。

尤其不能只检查是否有锚点，还要检查同码多部件是否属于真正的多部件行政几何、错误拆分、重复面或跨区域污染。

<badge color="success">繁荣村移出理由：接受</badge>

<badge color="warning">P0-1整体：尚未关闭</badge>

**关闭条件：修正第32行的定义，并用修正后的规则重新生成队列回执及哈希。**

14共同、1移出、1新增、16并集的集合关系，在所提供的报告中算术上成立，但我没有看到完整的成员ID差集，不能替代逐成员复算。

---

## 二、P0-2：四维正交和claim级证据

<badge color="warning">PARTIAL</badge>

我认可你已经完成的结构性改造：

- 不再给实体一个笼统的证据等级；
- 45条claim分别登记证据；
- 9条调整关系独立建模；
- 身份、时态、转制机制、锚点分开保存；
- 外部待核验报道没有混入有效证据。

这些都是正确方向。

但我发现一个更深层的本体问题。

### 2.1 你现在的temporal_state并不是真正的纯时态字段

你列出的六种状态：

| 枚举 | 实际语义 |
|---|---|
| HISTORICALLY_ATTESTED | 历史观测事实 |
| LATEST_SNAPSHOT_PRESENT | 最新数据集观测事实 |
| CURRENT_CANDIDATE | 当前身份判断及置信状态 |
| CURRENT_OFFICIALLY_VERIFIED | 官方核验状态 |
| HISTORICAL_MERGED_PREDECESSOR | 沿革关系中的实体角色 |
| NOT_ESTABLISHED | 认知状态 |

它们实际上属于不同的语义维度。

例如：

`CURRENT_CANDIDATE`不是时态，而是证据充分性与核验状态。

`HISTORICAL_MERGED_PREDECESSOR`不是时态，而是实体生命周期关系。

`LATEST_SNAPSHOT_PRESENT`是观测状态，不代表现实世界中该实体必然仍然存在。

因此，你虽然实现了四个字段，但还没有完全实现四个语义正交的维度。

### 2.2 建议再拆成三个字段

```yaml
entity_identity_status:
  CURRENT_CANDIDATE

observation_status:
  LATEST_SNAPSHOT_PRESENT

temporal_validity:
  valid_from: UNKNOWN
  valid_to: UNKNOWN
  observed_at: 2025-12-31

verification_status:
  CURRENT_OFFICIALLY_VERIFIED: false
```

合并前身则由独立关系表达：

```yaml
entity_relation:
  relation_type: PREDECESSOR_OF
  target_entity: 新云山村
```

不必为了描述一个实体的历史状态，把所有东西塞进一个六值枚举。

### 2.3 9条transition也有语义问题

你把：

- 1条MERGER；
- 2条VILLAGE_TO_COMMUNITY；
- 6条UNIT_TYPE_OR_NAME_DIVERGENCE；

统一称为9条transition。

但后面六条实际上不是已经证实的行政调整事件，而是跨来源实体表示差异。

建议改成：

| 对象 | 正确的记录类型 |
|---|---|
| 云山村 | 行政沿革事件，有直接文件支持 |
| 金屏、竹隐 | 跨时间观测到的类型变化，正式转制未证 |
| 六个类型/命名分歧对象 | 跨数据源实体表示冲突 |

最后一类不应当进入正式行政沿革事件表。

可以保留在：

`ENTITY_REPRESENTATION_CONFLICT_LEDGER`

并通过候选关系连接历史村面与现势社区。

**我的要求不是删除六条记录，而是不要把它们命名成已经发生的行政事件。**

因此P0-2的实体与证据结构基本成立，但语义正交尚未完全实现。

---

## 三、P0-3：15个对象分类能否冻结？

<badge color="warning">PARTIAL</badge>

这是本轮第二个重要问题。

你现在的分类：

| 类别 | 数量 |
|---|---:|
| MERGER | 1 |
| 社区化 | 2 |
| 类型/命名分歧 | 6 |
| 现行行政村候选 | 6 |
| 合计 | 15 |

四类的数量闭合：

\[
1+2+6+6=15
\]

但分类语义还没有完全闭合。

### 3.1 我接受六个对象改为类型/命名分歧

这是本轮一个实质性进步。

2009年快照已经将金盆丘、新源、霞凝、植基、兴联、新安寺记录为社区。

T02几何数据来自2014–2015年，却使用相应村名。

因此目前存在：

- 历史名录记录为社区；
- T02记录为村；
- D03现势名录仍有同名社区。

这个冲突是真实的。

但它不能证明：

- 2009年之前没有发生村改居；
- T02几何来自村改居之前；
- T02几何对应现行社区；
- T02面在2014–2015年仍具有村级行政效力。

所以：

`UNIT_TYPE_OR_NAME_DIVERGENCE`

是比「撤村设居」更加谨慎、准确的标签。

我支持保留这六个对象。

### 3.2 但竹隐和金屏的「社区化2」仍然过强

这是本轮我认为你没有完全解决的逻辑问题。

你提供的证据是：

- 竹隐：2009年为村，2019年为竹隐社区；
- 金屏：2011年百科记录为村，2019年以后快照为金屏社区。

这些可以证明两个时间点的名称和类别记录发生了变化。

但是：

**前后两份名录出现不同类别，不等于已经证明发生了正式撤村设居。**

还存在其他可能：

- 原行政村更名或重新编码；
- 社区与村同名但不是同一个行政实体；
- 数据源采用不同的实体分类规则；
- 村级组织转换，但没有发生正式的撤村设居批复；
- 原村和新社区存在继承关系，但继承关系尚未证明。

你自己在§4.3又明确写了：

- effective_date = UNKNOWN；
- formal_approval_status = NOT_OBTAINED；
- geometry_inheritance_status = NOT_ESTABLISHED。

那么§4.4的「社区化（村→社区）」和§7的「转换成立」就超出了当前证据。

我建议：

| 对象 | 现在允许的声明 | 暂不允许的声明 |
|---|---|---|
| 竹隐 | `OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE` | 正式撤村设居已确认 |
| 金屏 | `OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE` | 正式撤村设居已确认 |

只有取得调整批复、正式名录沿革或能够明确证明前后实体继承的材料，才能升级为：

`VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED`

这样做不会降低研究成果的价值，反而会让本体严格区分「观察到的变化」与「被证实的变化」。

### 3.3 15个对象分类的新建议

我建议保持四类15对象的研究筛查结构，但调整其中第二类名称：

| 分类 | 数量 | 状态 |
|---|---:|---|
| MERGER_REPORTED | 1 | 有B级直接沿革材料 |
| OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE | 2 | 跨时间观测支持，正式转制未证 |
| UNIT_TYPE_OR_NAME_DIVERGENCE | 6 | 冲突已观察，方向未定 |
| CURRENT_VILLAGE_CANDIDATE | 6 | 候选身份，非正式认证 |

这四类在研究筛查层面可以作为一个稳定的分类体系。

但正式的行政事件统计不能把第二类计入已经确认的撤村设居事件数。

---

## 四、P0-4：百度清单的自我更正

<badge color="warning">PARTIAL——方向接受，独立复核未完成</badge>

这是本轮最值得肯定的自我纠错。

我明确接受你推翻自己上一轮的结论。

### 4.1 原来的推理确实有错误

原来逻辑：

1. 从乔口镇清单中提取腾飞、马桥河、黄田；
2. 其他名录中找不到这些单位；
3. 认为乔口镇清单不可靠；
4. 进一步降低缺席证据权重。

现在你发现：

- 字段来自`$.['乔口镇'].admin`；
- 但文本实际上属于相邻的白沙洲街道词条；
- 乔口镇正文明确写明1个社区、7个行政村；
- 省级名单中确实有8个乔口镇单位，包括蓝塘寺村。

这是典型的**实体解析和抽取归属错误，而非来源内容错误**。

因此，上轮将百度清单判为内容错误的结论应该正式撤销。

### 4.2 但是，「百度成为独立佐证」这句话仍不成立

你在§4.2已经正确写了：

`independence_status: UNKNOWN`

那么§4.4以及P0-4中的「独立佐证之一」就不能成立。

目前最多只能说：

> 百度百科乔口镇条目在抽取归属修正后，与省级乡村振兴创建名单中的乔口镇村级单位数量及蓝塘寺村名称相符，形成跨文档一致性佐证；来源独立性尚未验证。

这是准确的。

不能说已经有两个独立来源证明了蓝塘寺村。

### 4.3 P0-4真正关闭还需要什么？

你现在提供了：

- 原始文件路径；
- SHA256；
- JSON字段路径；
- 字段长度；
- 实际归属解释；
- 原文摘要。

但我没有看到字段的完整6823字符内容，也没有看到原始百度页面快照和抽取代码。

建议最终审计附件只需要补三个东西：

1. 原始百度页面或API响应的保存文件及SHA256。
2. 对应的乔口镇、白沙洲街道lemma ID及URL。
3. 抽取代码或可复现的字段定位过程，证明白沙洲街道相关面板进入乔口镇字段的具体路径。

这不是要求重新研究百度百科，而是让错误归因本身可以复现。

**结论：撤销上轮对百度清单内容不可靠的裁决，我完全同意；但P0-4还不能宣称已经完成独立证据认证。**

---

## 五、P0-5：研究总体与双向差集

<badge color="success">CLOSED（结构与口径层面）</badge>

这是本轮我认为可以正式接受的部分。

### 5.1 两个总体必须并存

| 总体 | 数据范围 | 正确用途 |
|---|---|---|
| T02历史空间总体 | 2014–2015年1,229条面 | 历史几何供给、几何质量、历史属性 |
| D03现势实体总体 | 2025年1,651个实体 | 现势行政实体、名称、类别及层级 |

不能把它们强行合并成一个「当前长沙村级实体总表」。

原因是两者不仅年份不同，而且实体类型也不同。

### 5.2 43和56的差集处理正确

你现在把：

- T02有、同镇D03没有的43个；
- D03有、同镇T02没有的56个；

作为行政体制变化信号。

这比直接判撤销或新增正确得多。

不过我要增加一个要求：

差集必须区分至少五种解释：

1. 行政村撤销；
2. 行政村合并；
3. 行政村更名；
4. 乡镇调整造成父级变化；
5. 数据集覆盖或采集范围差异。

特别是同名村可能因乡镇调整改变父级编码。

因此，43和56是两个不同数据集之间的差异，不是43个撤销加56个新增。

### 5.3 需要补充一个双向映射层

建议：

```yaml
crosswalk:
  source_entity: T02_entity_id
  target_entity: D03_entity_id

  relation:
    SAME_ENTITY
    POSSIBLE_RENAME
    POSSIBLE_MERGER
    POSSIBLE_SPLIT
    PARENT_CHANGED
    NO_MATCH
    AMBIGUOUS

  evidence_ids: []
  adjudication_status: UNRESOLVED
```

这样后续可以将差集转换成可追溯的行政实体沿革图谱。

P0-5可以关闭，不要求现在就把43和56全部人工判定完毕。

---

## 六、P0-6：四口径矩阵和1,229构成

<badge color="warning">PARTIAL</badge>

这里有一个非常具体的数字问题。

你在§6.3写：

| 口径 | 计数 |
|---|---:|
| 记录级（T02几何记录） | 646 |
| 村级代码级 | 646 |
| 县、镇、名称组合级 | 646 |
| 实体级 | 646 |

但下一句又写：

> 几何记录651 = 646 + 5条多部件附属记录。

这两句话不可能同时使用同一个「记录级」定义。

因为：

\[
651 \neq 646
\]

你真正的口径应该是：

| 口径 | 计数 |
|---|---:|
| 原始几何记录 | 651 |
| 唯一村级代码 | 646 |
| 唯一（县、镇、名）组合 | 646 |
| 唯一实体 | 646 |

前提是646个代码和646个组合确实一一对应。

### 6.1 1,229构成更正接受

你撤回了之前的961村名说法，这是正确的。

\[
1229=864+263+5+97
\]

其中：

- 864个村；
- 263个社区；
- 5个居委会；
- 97个其他。

尤其把97个其他单独列出来很重要，不能再把它们计入行政村。

### 6.2 651与646的关系还要增加一个空间拓扑约束

你现在说五个实体各有两个几何部件，增加五条附属记录。

但「附属记录」这个词容易暗示第二个面一定属于第一个面的从属几何。

这并不一定正确。

繁荣村两个面相距906.94米，IoU为0。它们可能是：

- 同一行政实体的两个独立片区；
- 错误匹配的两个地理对象；
- 历史边界残留；
- 数据拼接错误。

因此，在完成空间关系判断之前，建议统一称为：

`MULTI_PART_GEOMETRY_RECORD`

不要称为`附属面`或`碎片`，除非已证明它们确实是同一个多部件几何对象。

**P0-6关闭条件：修正记录级数字为651，明确646为唯一实体口径，并让四口径矩阵与5个多部件实体清单一致。**

---

## 七、15个对象现在能不能冻结？

<badge color="warning">暂不批准最终冻结</badge>

这里我想区分两件事：

- 冻结一份研究筛查快照；
- 冻结15个实体的行政状态结论。

这两者不能混淆。

### 可以冻结的内容

以下内容可以作为v2研究筛查快照的事实声明：

- 研究对象集合的版本；
- 15个焦点对象；
- 14共同、1移出、1新增的集合迁移；
- 4个分类维度；
- 45条claim；
- 9条关系或事件记录；
- 双总体及其差集；
- 尚未验证的事项清单。

### 不可以冻结的内容

- 竹隐、金屏已经正式撤村设居；
- 六个类型/命名分歧对象的几何已经证明过时；
- 繁荣村两个几何部件属于同一正确行政实体；
- 蓝塘寺、永福等已经通过现行官方建制认证；
- 15个对象的空间归属异常已经全部解决。

我建议把当前版本状态定义为：

```yaml
R12_V2:
  status: FROZEN_RESEARCH_SCREENING_SNAPSHOT

  cohort:
    count: 15
    membership_status: CONDITIONAL

  classification:
    merger_reported: 1
    observed_village_to_community_label_change: 2
    unit_type_or_name_divergence: 6
    current_village_candidate: 6

  administrative_truth:
    fully_verified: false

  geometry_truth:
    fully_verified: false

  training_authorized: false
  production_authorized: false
```

这里的`FROZEN_RESEARCH_SCREENING_SNAPSHOT`是允许的，但必须在文件首页注明它不是正式行政建制分类的最终冻结。

**我的建议：不要因为三个字段的语义问题而无限阻止研究快照冻结；但不要把研究快照冻结包装成行政实体真实性已经确认。**

---

## 八、Q6：四个现行村候选的锚点不落面，怎么处理？

<badge color="success">现有判定基本接受</badge>

我不建议取消`NAME_MATCH_OUTSIDE_GEOMETRY`。

这是一个有明确几何语义的状态，应该保留。

但建议把锚点身份匹配和空间关系分开。

### 8.1 三个唯一名称匹配、但点不落面

| 对象 | 距离 | 状态 |
|---|---:|---|
| 合金村 | 30.7m | NAME_MATCH_OUTSIDE_GEOMETRY |
| 永福村 | 86.0m | NAME_MATCH_OUTSIDE_GEOMETRY |
| 福胜村 | 281.7–285.3m | NAME_MATCH_OUTSIDE_GEOMETRY |

这三个对象的空间关系可以确定：

名称关联候选存在，但点不在目标面内。

不能因为距离只有30.7米就放宽`covers`判断，也不能把281.7米自动解释成POI位置错误。

### 8.2 清江村应该单独处理

清江的问题不是单纯面外。

你已经指出社港镇与中和镇存在同名清江村，POI也有同名歧义。

因此应采用：

`AMBIGUOUS_ENTITY_MATCH`

而不是直接标记为`NAME_MATCH_OUTSIDE_GEOMETRY`。

推荐结构：

```yaml
anchor_association:
  entity_match_status: AMBIGUOUS
  geometry_relation: NOT_EVALUATED
  candidate_entities:
    - 清江村_社港镇
    - 清江村_中和镇
```

如果今后消歧后某个POI仍然不落面，再进入`NAME_MATCH_OUTSIDE_GEOMETRY`。

### 8.3 建议新增独立的冲突维度

不要再让一个状态字段同时承担身份和几何判断。

| 维度 | 可选状态 |
|---|---|
| entity_match | UNIQUE / AMBIGUOUS / NONE |
| geometry_relation | INSIDE / OUTSIDE / BOUNDARY / NOT_EVALUATED |
| anchor_quality | VERIFIED / CANDIDATE / UNVERIFIED |
| geometry_integrity | PASS / CONFLICT / UNKNOWN |

这样既保留现有的异常状态，也方便后续做统计。

---

## 九、还有没有新的P0/P1？

有。我建议不再扩大成新的六项P0，而是针对本轮剩余问题进行最小收口。

### P0：三个必须修复的问题

| 编号 | 问题 | 关闭条件 |
|---|---|---|
| P0-A | 实体级锚点定义矛盾 | 明确实体至少一个部件有锚点即可判实体有锚点，重跑回执 |
| P0-B | 观测类型变化冒充正式转制 | 竹隐、金屏改为观测到的类型变化，除非补充正式沿革证据 |
| P0-C | 646/651记录口径冲突 | 修正矩阵并重新执行EL门禁 |

### P1：不阻断研究筛查快照，但必须保留

| 编号 | 问题 | 建议 |
|---|---|---|
| P1-A | 百度原始抽取复核 | 补原始响应、lemma ID和解析路径 |
| P1-B | temporal_state语义混合 | 拆分观测状态、时态有效性、核验状态 |
| P1-C | 繁荣村两部件冲突 | 独立进行几何完整性审计 |
| P1-D | 六个类型/命名分歧 | 核实历史几何与现势社区的关系 |
| P1-E | 来源族独立性 | 保持UNKNOWN，不急于升级 |
| P1-F | 四个锚点异常 | 保持不落面或同名歧义状态 |

### Training和Production是否调整？

不调整。

<box border radius="lg" padding={3} gap={3}>
  <row align="center">
    <box flex={1} gap={0}>
      **Research**
      <caption>允许继续开展有边界的研究筛查和证据治理</caption>
    </box>
    <badge color="warning">CONDITIONAL</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <box flex={1} gap={0}>
      **Training**
      <caption>不得把未核验的实体和几何作为生产真值训练</caption>
    </box>
    <badge color="danger">NOT_AUTHORIZED</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <box flex={1} gap={0}>
      **Production**
      <caption>不得据此生成或发布正式围栏</caption>
    </box>
    <badge color="danger">HOLD</badge>
  </row>
</box>

这里尤其需要强调：即使15个对象全部完成实体身份核验，也不意味着T02的几何正确。实体身份、空间归属、几何真实性和数据使用权是四个独立门禁。

---

## 十、我建议你下一步只做一次最小收口

不需要重新跑R12，不需要重新采集AMap，也不需要重新训练。

按以下顺序：

1. 修正P0-1定义，重新生成队列回执。
2. 修正竹隐、金屏的转制事件表述。
3. 修正P0-6的651/646口径。
4. 重新生成账本v2和分类词表。
5. 重新执行EL01–EL10。
6. 对所有上游依赖哈希进行一致性检查。

特别是第4步，必须在前三项修正之后执行，不能先修改README而不更新JSON。

我建议新增一个最终验收条件：

**同一实体的身份判断、时态判断、行政沿革判断和锚点判断，不得通过任何隐式转换自动改变其他维度的状态。**

例如：

- `VALID_ANCHOR`不能自动推出`CURRENT_VILLAGE`；
- `CURRENT_VILLAGE_CANDIDATE`不能自动推出`GEOMETRY_VALID`；
- `MERGED_INTO`不能自动推出前身几何等于后继几何；
- `HISTORICALLY_ATTESTED`不能自动推出`CURRENT_OFFICIALLY_VERIFIED`。

这比再增加十几个统计指标重要。

---

## 十一、可以写入勘误日志的裁决

下面这段是我建议采用的正式表述：

<WritingBlock id="73182" variant="document">### GPT独立复审裁决 · ERRATA-20

**裁决：CONDITIONAL PASS。**

P0-4的百度百科抽取错误自我纠正成立，撤销此前关于乔口镇清单内容不可靠的判定；但百度来源独立性仍为UNKNOWN。P0-5双总体及双向差集口径接受。P0-1、P0-2、P0-3、P0-6仍需完成最小语义及统计收口：修正实体级锚点判定规则的文字矛盾，将竹隐、金屏调整为跨时间观测到的村/社区类型变化而非已确认的正式撤村设居事件，并统一651条原始几何记录与646个唯一实体的统计口径。

15个对象可以保留为R12 v2研究筛查快照，但在上述修正及EL01–EL10重新验收通过之前，不得冻结为最终行政实体状态分类。实体身份、历史沿革、锚点关联与几何真实性继续独立管理；Training保持NOT_AUTHORIZED，Production保持HOLD，G10/G11不予放行。

本裁决不构成数据修改、模型训练或生产发布授权。</WritingBlock>

## 十二、最后一个判断

我认为这一轮最大的进步，不是你把15个对象分成了四类，而是你开始主动推翻自己已经接受的证据。

尤其是P0-4：你没有为了维护上一轮的结论而把错误解释成来源质量问题，而是追溯到了具体字段、具体实体和抽取归属。这是值得保留的方法论纪律。

但我希望你下一步再往前走一步：

**不要让一个分类结果比它背后的证据更确定，也不要让一个机器PASS比它实际检查的语义更宽泛。**

这次只需要解决三个P0，不要再扩张研究范围。

如果你把修订后的四个JSON产物（尤其是cohort-transition-ledger和entity-status-ledger-v2）及完整哈希清单交给我，我可以做最后一次逐字段一致性复审，而不是重新设计整个R12。