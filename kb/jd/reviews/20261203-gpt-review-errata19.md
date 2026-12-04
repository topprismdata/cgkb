# GPT 评审原文 · CGKB R12 勘误第 18/19 块（实体状态账本 + 永福村沿革 / 蓝塘寺 / 云山官方名录核验）

- 投送日期：2026-12-03
- 投送包：kb/jd/reviews/20261203-sent-package-errata19.md
- 会话：https://chatgpt.com/c/6b0f620b-5954-83e9-9290-ef1e7e71400d
- 回复字符数：22690

---

# CGKB R12 村级实体状态账本 · 独立方法论复核裁决

**评审日期：2026-12-03｜对应勘误第18/19块**

## 一、总体裁决

**账本建设方向接受，历史实体对账方法接受，但「现行行政村已确认」这一核心声明需要降级。**

本轮最重要的成果不是关闭了几个待核验对象，而是发现了此前行政实体判定方法中的系统性缺陷：百科清单可能错误，来源之间可能并不独立，政府文件的权威性也不等于它对所有事实都具有同等证明力。

<box border radius="lg" padding={3} gap={2}>
  <row align="center">
    村级实体状态账本建设
    <spacer/>
    <badge color="success">ACCEPT</badge>
  </row>
  <row align="center">
    蓝塘寺原冲突依据撤销
    <spacer/>
    <badge color="success">ACCEPT</badge>
  </row>
  <row align="center">
    永福村历史存在性
    <spacer/>
    <badge color="success">SUPPORTED</badge>
  </row>
  <row align="center">
    官渡镇云山村合并关系
    <spacer/>
    <badge color="success">SUPPORTED</badge>
  </row>
  <row align="center">
    2026年现行行政建制确认
    <spacer/>
    <badge color="warning">证据不足</badge>
  </row>
  <row align="center">
    T02历史几何真实性
    <spacer/>
    <badge color="warning">方向未定</badge>
  </row>
  <row align="center">
    15个对象分类账本
    <spacer/>
    <badge color="warning">RECONCILIATION REQUIRED</badge>
  </row>
  <divider/>
  <row align="center">
    生产发布及G10/G11
    <spacer/>
    <badge color="danger">HOLD</badge>
  </row>
</box>

首先，我撤销上一轮裁决中对百度百科乔口镇2020年下辖清单的事实性依赖。此前将蓝塘寺判为身份冲突，在当时提供的材料下是一种保守处理，但不能将那份清单本身视为已经验证的证据。

本轮需要进一步建立一个原则：

**证据等级应该授予具体主张，而不是笼统授予某个网站、某份文件或者某个实体。**

同一份省级政府文件，可能足以支持一个村在2022年被政府以某名称列入项目，也可能不足以支持该村在2026年仍然具有独立行政村身份，更不能证明其空间边界正确。

此外，我发现本轮投送包还存在一个你没有主动提出的P0问题：**15个对象的集合成员发生了变化。** 原来的繁荣村消失，永福村进入，但没有提供完整的集合迁移回执。后面会专门裁决。

---

## 二、Q1：三个目标对象的判定是否成立？

我对你提供的省级文件、公开名单及部分更新资料进行了外部交叉核查。结果如下。

| 对象 | 你方判定 | 我的修订裁决 |
|---|---|---|
| 永福村 | 现行行政村、本级新设 | 2021–2022年建制村身份有B级支持；新设机制未确定 |
| 蓝塘寺村 | 现行行政村 | 原冲突依据撤销；存在性得到较强支持 |
| 官渡镇云山村 | 已撤销并入新云山村 | 历史合并关系有B级直接证据；具体批复及生效时间未确定 |

### 2.1 永福村：存在性通过，新设机制不通过

你提供的2022年湖南省交通运输厅文件确实包含永和镇永福村的项目记录。特别值得注意的是，该表格的村级字段明确使用了「建制村」，而非泛称村庄。<Cite ref="turn720646view0"/>

这比普通新闻中出现一个村名具有更强的行政身份证明价值。

但是，你关于「本级新设」的推理存在跳跃。

你的证据是：

- 2009年没有永福村。
- 2019–2021年有永福村。
- D03使用永和镇本级码。
- 同期其他并入村保留旧乡镇码段。

这些证据可以支持永福村的名称或实体表示在相关期间发生变化，却不能唯一确定变化机制是新设。

还有其他解释：

- 原有村合并后重新命名；
- 一个原有村更名；
- 历史实体重新编码；
- 地名库编码维护规则不同；
- 村级组织调整后建立新的记录。

因此，建议改为：

```yaml
entity: 永福村
parent: 浏阳市永和镇

historical_village_status:
  status: SUPPORTED
  evidence_grade: B
  observed_period: 2021-2022

transition:
  first_observed_snapshot: 2019
  absent_snapshot: 2009
  mechanism: UNKNOWN
  effective_date: UNKNOWN
  newly_established_claim: NOT_ESTABLISHED

anchor:
  status: NAME_MATCH_OUTSIDE_GEOMETRY
  reported_distance_m: 86.0
```

86米的距离异常也不能自动解释为T02面错误，仍需区分POI位置误差、历史边界变化、实体关联错误等因素。

### 2.2 蓝塘寺村：上一轮冲突应当关闭

这一项我支持你推翻原判定依据。

而且，我在本轮外部核查中发现了一个比你当前投送证据更值得注意的问题：

**目前可以检索到的百度百科《乔口镇》词条，其2020年下辖清单本身就包含蓝塘寺村，并明确列为七个行政村之一。** <Cite ref="turn683917search5"/>

区划地名网2020年望城区快照同样包含蓝塘寺村，统计用区划代码为430112107208。<Cite ref="turn683917search1"/>

因此，你之前获取的「腾飞、马桥河、黄田」清单，不能继续归属于已经正确消歧的乔口镇词条。

需要调查的可能不是百科内容错误本身，而是：

- 词条ID错误；
- 重定向错误；
- 同名实体解析错误；
- 浏览器提取错误；
- 历史页面版本差异；
- 内容拼接错误。

在找到原始页面快照之前，不建议直接断言「百度百科乔口镇条目错误」。

此外，我找到了更新证据：

| 日期 | 来源 | 证据 |
|---|---|---|
| 2025-11-19 | [湖南省民政厅]({turn720646search6.url.uri}) | 提及乔口镇蓝塘寺村 |
| 2026-07-06 | [湖南省纪委监委网站]({turn720646search0.url.uri}) | 报道蓝塘寺村2026年村民分红 |
| 2026-09-04 | [湖南长安网]({turn720646search1.url.uri}) | 报道蓝塘寺村2026年基层治理事件及村委会参与 |

这些资料使蓝塘寺的存在性证据不再局限于2021–2022年。<Cite refs={["turn720646search0","turn720646search1","turn720646search6"]}/>

**我的裁决：**

- 原 `ENTITY_STATUS_CONFLICT` 的主要依据撤销。
- 蓝塘寺村具有截至2026年较强的存在性和村级组织活动证据。
- B级证据可以保留。
- 尚未获得A级现行建制名录或批复认证。
- 不再将蓝塘寺作为候选撤销村。
- 不由此认证T02蓝塘寺村几何正确。

建议将上述三份更新资料纳入账本的待核验来源队列，而不是直接沿用2021年材料完成时效门禁。

### 2.3 官渡镇云山村：历史合并关系成立

这一项是你本轮证据最强的案例。

我核查了湖南省农业农村厅2022年4月18日的原文。该文明确指出，新云山村由原云山村、桥港村、新安社区合并形成。<Cite ref="turn683917view0"/>

这里有一个本质区别：

- 永福村的新设机制主要是根据名录出现和编码变化推断；
- 云山村的合并机制具有公开文件中的直接文字陈述。

因此，官渡镇云山村可以认定为有B级证据支持的历史合并前身。

但是，仍然不能确定：

- 合并正式生效日期；
- 原村委会终止日期；
- 新云山村的正式登记代码变化过程；
- 原云山村几何是否完整并入新云山村；
- 新云山村当前边界是否等于三个前身几何的并集。

建议：

```yaml
historical_entity: 官渡镇云山村

transition:
  type: MERGED_INTO
  successor: 官渡镇新云山村
  evidence_grade: B
  occurred_no_later_than: 2022-04-18
  effective_date: UNKNOWN
  formal_approval: NOT_OBTAINED

geometry:
  successor_geometry_equivalence: NOT_ESTABLISHED

release_status: HOLD
```

这一项可以关闭「是否存在历史合并关系」的问题，不需要继续停留在 `CANDIDATE_ABOLISHED`。

但不能关闭正式生效时间和几何继承关系问题。

---

## 三、Q2：这些来源究竟算几个独立证据通道？

**裁决：不能按网站数、文件数或年度数计算独立来源数。**

你现在有三个证据渠道，但并不能证明存在三个完全独立的原始信息来源。

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 278" width="100%">
    {#each [{x:8,w:155,t:"统计区划／地名库",s:"可能存在共同数据来源"},{x:177,w:155,t:"地方行政组织及业务上报",s:"可能共享基层名录"}] as n}
      <rect x={n.x} y="8" width={n.w} height="48" rx="6" fill="#64748b" fillOpacity=".1" stroke="#94a3b8"/>
      <text x={n.x+n.w/2} y="27" textAnchor="middle" fontSize="11" fontWeight="600" fill="currentColor">{n.t}</text>
      <text x={n.x+n.w/2} y="42" textAnchor="middle" fontSize="9" fill="currentColor">{n.s}</text>
    {/each}
    <path d="M85 56 V76 H53 V100 M85 76 H162 V100 M85 76 H272 V100 M255 56 V85 H272 V100" stroke="#94a3b8" fill="none" strokeDasharray="4 3"/>
    {#each [{x:5,t:"xzqh.org"},{x:114,t:"D03"},{x:223,t:"百度百科"}] as n}
      <rect x={n.x} y="100" width="103" height="34" rx="5" fill="#eab308" fillOpacity=".1" stroke="#ca8a04"/>
      <text x={n.x+51.5} y="121" textAnchor="middle" fontSize="11" fill="currentColor">{n.t}</text>
    {/each}
    <path d="M255 56 V152 H56 V168 M255 152 H170 V168 M255 152 H284 V168" fill="none" stroke="#94a3b8" strokeDasharray="4 3"/>
    {#each [{x:5,t:"交通厅计划表",s:"OE-02/04"},{x:119,t:"示范创建名单",s:"OE-05"},{x:233,t:"农业农村厅报道",s:"OE-01"}] as n}
      <rect x={n.x} y="168" width="102" height="47" rx="5" fill="#2563eb" fillOpacity=".07" stroke="#2563eb"/>
      <text x={n.x+51} y="186" textAnchor="middle" fontSize="11" fill="currentColor">{n.t}</text>
      <text x={n.x+51} y="202" textAnchor="middle" fontSize="10" fill="currentColor">{n.s}</text>
    {/each}
    <rect x="46" y="235" width="248" height="33" rx="5" fill="#64748b" fillOpacity=".08" stroke="#94a3b8"/>
    <text x="170" y="255" textAnchor="middle" fontSize="11" fill="currentColor">不同载体 ≠ 独立事实来源</text>
  </svg>
  <caption>虚线表示可能的来源依赖关系，尚未证明这些具体来源确实共享同一上游。</caption>
</box>

### 3.1 逐项裁决

| 来源 | 证据家族 | 独立性裁决 |
|---|---|---|
| xzqh.org四年度快照 | 统计区划资料整理 | 一个纵向资料家族，不是四个独立来源 |
| D03 | 地名库派生资料 | 与统计区划快照可能不同源，但独立性未建立 |
| 百度百科 | 二手综合资料 | 可能转载前两者或共同上游 |
| OE-02与OE-04 | 交通建设业务台账 | 同一个PDF、同一批计划，算一个文档来源 |
| OE-05 | 乡村振兴创建名单 | 独立业务文件，基础实体名录可能同源 |
| OE-01 | 农业农村厅实地报道 | 对合并沿革具有不同的事实采集机制 |
| T02与AMap | 空间几何与POI | 对空间位置有意义，不直接证明现行建制 |

我的建议是：

**登记五类候选证据家族：统计区划、地名库、交通计划、乡村振兴名单、地方沿革报道。百度百科作为二手引用渠道处理。**

但是，不能声称这五类已经通过相互独立性认证。

尤其是多个政府部门使用相同的基层村级组织名录，可能导致同一错误被不同部门重复记录。

### 3.2 B级是否因为同源而自动降级？

不应该。

你的等级体系目前混合了两个不同概念：

- 单个来源对某项主张的证明力；
- 多个来源之间的独立性。

例如，农业农村厅明确记载云山村合并关系，即使暂时没有第二个独立来源，该条历史沿革证据仍然可以是B级。

因此建议分开记录：

```yaml
evidence_grade: B
independence_status: UNKNOWN
claim_directness: DIRECT
temporal_scope: 2022-04-18
```

不要采用「两个C自动变成B」或「一个B没有独立来源就自动变成C」这样的机械规则。

---

## 四、Q3：项目台账、工作名单能否作为B级建制证据？

**裁决：允许作为B级业务身份支持证据，不允许作为A级正式建制认证证据。**

我进一步查看了交通运输厅PDF的实际页面，而不是只依赖提取文本。

第66页明确属于新村与撤并村便捷连通路的投资计划；第22页属于旅游路、资源路、产业路投资计划。两个表均存在「建制村」字段，你提供的永福村及新云山村记录均可定位。<Cite refs={["turn697734view2","turn697734view3"]}/>

但要注意，两份表的调查目的不是编制完整行政村名录。

这直接影响名单的正面证据和缺席证据权重。

| 主张 | 项目台账是否支持 |
|---|---|
| 该村名被正式业务文件采用 | 支持 |
| 该村在当时被作为建制村登记 | 较强支持 |
| 该村在当时具有村级组织身份 | 有条件支持 |
| 该村在2026年仍然存续 | 单靠该文件不支持 |
| 该村的正式设置、撤销日期 | 不支持 |
| 未出现在文件中的村已撤销 | 不支持 |
| 村界正确 | 不支持 |

同样，OE-05确实是经过申报、乡镇推荐及县市审核等程序产生的省级创建名单，但它不是完整的行政村普查名录，并且同时包含村和社区。<Cite ref="turn683917view1"/>

我也核对了乔口镇第42–49项，蓝塘寺村确实位于第45项。<Cite ref="turn697734view0"/>

但你需要撤销「名单列出乔口镇全部8个村（社区）」中未经单独证明的“全部”二字。名单恰好列出八个单位，与同年度名录相符，不等于名单本身具备穷尽性。

因此：

**本轮不需要整体降为C，也不需要整个研究账本HOLD。**

应该保持B级历史事实支持，同时对2026年现行身份认证设置单独门禁。

---

## 五、Q4：时效问题——你自查成立

2021–2022年的证据不能无条件支撑2026年12月3日的现行行政身份。

但这不意味着四年前的资料失去全部价值。

历史事实与现行状态是两个不同的主张。

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 150" width="100%">
    <line x1="22" y1="70" x2="315" y2="70" stroke="#94a3b8" strokeWidth="2"/>
    {#each [{x:27,y:"2009"},{x:154,y:"2019"},{x:181,y:"2021"},{x:207,y:"2022"},{x:279,y:"2025"},{x:313,y:"2026"}] as p}
      <circle cx={p.x} cy="70" r="4" fill="#64748b"/>
      <text x={p.x} y="91" fontSize="9" textAnchor="middle" fill="currentColor">{p.y}</text>
    {/each}
    <rect x="177" y="37" width="35" height="13" rx="3" fill="#2563eb" fillOpacity=".6"/>
    <text x="195" y="28" fontSize="10" textAnchor="middle" fill="currentColor">B级历史证据</text>
    <rect x="270" y="101" width="18" height="12" rx="3" fill="#eab308" fillOpacity=".7"/>
    <text x="261" y="130" fontSize="10" textAnchor="middle" fill="currentColor">D03快照（C）</text>
    <path d="M211 43 H313" stroke="#d97706" strokeWidth="1.5" strokeDasharray="4 3"/>
    <text x="282" y="19" fontSize="10" textAnchor="middle" fill="#d97706">不能自动延续至今</text>
  </svg>
  <caption>证据的时间适用范围示意，不表示行政实体必然在两个观测时点之间持续不变。</caption>
</box>

### 建议采用四种时态状态

| 状态 | 定义 |
|---|---|
| `HISTORICALLY_ATTESTED` | 在明确历史日期得到证据支持 |
| `LATEST_SNAPSHOT_PRESENT` | 出现在最新取得的数据快照中 |
| `CURRENT_CANDIDATE` | 历史与较新资料一致，尚无现行原始名录确认 |
| `CURRENT_OFFICIALLY_VERIFIED` | 获得适用时点的官方身份直接证据 |

对于本轮三个目标对象：

- 永福村：2021–2022年有历史支持，据报告在D03最新快照中存在，现行候选。
- 蓝塘寺村：有2026年村级活动及村委会相关报道支持，属于较强现行候选。
- 官渡镇旧云山村：截至2022年已经有明确的历史合并关系，不需要每年重新证明历史合并曾经发生；但新云山村的当前身份仍需独立维护。

**重要区别：历史事件不会仅仅因为证据变旧而失效，当前状态会因为证据变旧而需要重新核验。**

---

## 六、Q5：T02究竟是面过时、名称过时，还是两者都过时？

<badge color="warning">裁决：目前只能认定实体表示存在冲突，几何年代及错误方向未定</badge>

我不接受以下两种现阶段的确定性表达：

- T02把社区错画成了村。
- T02保存的是社区化之前的真实村界。

第二种说法看起来比第一种更谨慎，但实际上引入了一个未经证明的历史假设：T02几何确实产生于社区化之前，并且当时正确地表达了村界。

目前你没有这个证据。

### 6.1 必须区分五个不同假设

| 假设 | 含义 | 当前证据 |
|---|---|---|
| H01 | 几何正确，名称或实体类型过时 | 未确定 |
| H02 | 名称正确，几何过时 | 未确定 |
| H03 | 名称与几何均属于历史状态 | 未确定 |
| H04 | T02原始属性标注错误 | 未排除 |
| H05 | T02与D03发生实体关联错误 | 未排除 |

建议采用可证伪的主张：

> 对指定T02记录，其村名或实体类型与指定年度名录中的社区名称或类型不一致。现有证据尚不足以确定差异来源于历史行政调整、原始属性标注、几何年代差异或实体匹配错误。

登记状态：

```yaml
entity_representation_conflict: OBSERVED
name_vintage: UNKNOWN
geometry_vintage: UNKNOWN
historical_geometry_authenticity: NOT_ESTABLISHED
attribute_error_direction: UNRESOLVED
```

### 6.2 下一步应该查什么？

我建议优先寻找以下四类材料，而不是继续扩展百科检索。

| 优先级 | 文件类型 | 能解决的问题 |
|---|---|---|
| P0 | 县区政府村级建制调整批复、村改社区通知 | 确定转换事件、承接实体、生效日期 |
| P0 | 民政部门村委会、居委会现行名录 | 确定当前实体名称与类别 |
| P1 | T02上游原始Shapefile、数据说明及采集记录 | 确定属性与几何年代 |
| P1 | 历史与现行村级界线图、调整前后附图 | 确定几何是否随建制调整发生变化 |
| P2 | 乡镇村级国土空间规划及公开附图 | 补充空间范围和实体关系 |

可使用以下检索入口及查询形式。这些是建议的检索路径，不代表已经取得对应文件。

| 入口 | 检索关键词 |
|---|---|
| [长沙市政府](https://www.changsha.gov.cn/) | 村级建制调整、撤村设居 |
| [湖南省民政厅](https://mzt.hunan.gov.cn/) | 村民委员会、居民委员会、地名变更 |
| [湖南省自然资源厅](https://zrzyt.hunan.gov.cn/) | 村庄规划、村域范围、行政界线 |
| [民政部](https://www.mca.gov.cn/) 国家地名信息库入口 | 标准地名、村委会所在地 |
| `site:gov.cn "金盆丘" "撤村"` | 针对性历史沿革 |
| `site:gov.cn "植基" "社区" "调整"` | 承接关系 |
| `site:gov.cn "新云山村" "合并" "批复"` | 正式调整日期 |

国家地名信息库具有标准地名公布及更新职能，可以作为寻找D03原始证据的重要入口。<Cite refs={["turn697734search0","turn697734search4"]}/>

但标准地名记录仍须区分它描述的是村委会所在地、自然村，还是村级组织本身，不能直接把地名等同于完整管辖范围。

### 6.3 如何最终证明T02几何过时？

至少需要同时满足：

1. 有证据确定T02几何的有效时点。
2. 有证据确定村级实体调整事件。
3. 有证据证明调整前后管辖范围不同。
4. 能够证明T02几何更接近调整前范围。

如果只证明名称发生了变化，却没有证明边界发生变化，那么只能确认属性或实体映射需要调整，不能认定原始几何已经失效。

---

## 七、Q6：C级双通道是否足以升级为CONFIRMED？

**裁决：不批准升级为无条件的CONFIRMED；允许新增“跨资料一致”状态。**

华鑫市村、福胜村当前具备：

- 多年度统计用区划代码快照支持；
- D03较新快照支持；
- 尚无你已经登记的直接政府正式文件；
- 来源独立性尚未建立。

我建议：

| 状态字段 | 华鑫市村 | 福胜村 |
|---|---|---|
| 历史名录存在 | 支持 | 支持 |
| 最新D03快照存在 | 支持 | 支持 |
| 跨资料一致性 | PASS | PASS |
| 证据等级 | C | C |
| 独立来源认证 | UNKNOWN | UNKNOWN |
| 现行官方身份 | NOT_VERIFIED | NOT_VERIFIED |
| 综合状态 | CURRENT_CANDIDATE | CURRENT_CANDIDATE |

可以新增：

`CROSS_DATASET_CORROBORATED_C`

这比普通候选具有更丰富的证据，但不等于正式认证。

即便未来你证明两个C级来源真正独立，也不能将其直接并入B级证据名单。**C级交叉印证与B级直接业务证据应该分别保存。**

---

## 八、Q7：15个单位的成因分类是否合理？

这是我认为本轮最需要补正的部分。

### 8.1 首先，15个对象的集合成员发生变化

上一轮与本轮对比：

<box border radius="lg" padding={3} gap={2}>
  <grid columns={2}>
    <grid-item>
      <caption>上一轮15对象</caption>
      <title size="xl">15</title>
      <text size="sm" color="danger">包含繁荣村</text>
      <text size="sm" color="secondary">不包含永福村</text>
    </grid-item>
    <grid-item>
      <caption>本轮15对象</caption>
      <title size="xl">15</title>
      <text size="sm" color="secondary">不包含繁荣村</text>
      <text size="sm" color="success">新增永福村</text>
    </grid-item>
  </grid>
  <divider/>
  | 集合关系 | 数量 |
  |---|---:|
  | 共同对象 | 14 |
  | 移出 | 1 |
  | 新增 | 1 |
  | 两轮对象并集 | 16 |
</box>

两个集合都是15个，不代表它们是同一个集合。

我理解这可能来自繁荣村同码异形问题的实体级去重，以及重新计算永福村的锚点落面状态。

但这是我的推测，不是本包已经提供的证据。

你必须补一份：

`R12_COHORT_TRANSITION_LEDGER`

其中明确：

- 繁荣村为什么退出；
- 繁荣村的3个几何锚点是否在实体级完成去重与核验；
- 永福村为什么进入；
- 永福村此前为什么没有出现在初始15个对象中；
- 新旧无锚点定义是否发生改变；
- 两轮是否使用相同的锚点全集和空间关系判断；
- 是否存在其他因同码异形而改变状态的实体。

**在集合迁移对账完成之前，我不批准将4+2+1+2+6直接冻结为R12最终统计。**

这是P0问题。

### 8.2 「自2009年起即为社区」与「撤村设居」应不应该分开？

应该分开，但你现在的命名不够严谨。

它们分别涉及两个不同的事实：

| 分类 | 实际表达 |
|---|---|
| 撤村设居 | 有证据证明发生了实体转换事件 |
| 2009年快照已是社区 | 在最早取得的快照中已经被记录为社区 |

第二类并不说明其从来没有当过行政村，也不说明2009年就是社区化发生的年份。

建议改成：

`COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT`

中文为：

**最早可用快照已记录为社区，转换时间与机制未知。**

只有在找到明确的转换事件证据后，才添加：

`VILLAGE_TO_COMMUNITY_TRANSITION`

这两个字段也不必互斥。一个实体可以在2009年已经是社区，同时具有2005年撤村设居的历史事件。

因此，把二者当成完全互斥的成因分类仍有风险。

### 8.3 我建议改为三维分类

<box border radius="lg" padding={3} gap={2}>
  <title size="lg">村级实体状态账本：三个正交维度</title>
  <box background="surface-secondary" radius="md" padding={3} gap={1}>
    **维度一：实体身份状态**
    <caption>行政村候选／社区／历史合并前身／未确定</caption>
  </box>
  <box background="surface-secondary" radius="md" padding={3} gap={1}>
    **维度二：历史变化机制**
    <caption>撤并／村改居／更名／迁移／未知</caption>
  </box>
  <box background="surface-secondary" radius="md" padding={3} gap={1}>
    **维度三：锚点关联状态**
    <caption>无召回／未匹配／名称匹配但面外／同名冲突／几何关联异常</caption>
  </box>
</box>

这三个维度不应合并成一个 `reason` 字段。

例如，永福村可能是现行行政村候选，同时沿革未知、锚点面外。

蓝塘寺村可能是身份得到较强支持的行政村，同时没有有效锚点。

官渡镇旧云山村则是历史合并前身，同时旧几何的历史真实性未确定。

### 8.4 对4+2+1+2+6的最终意见

| 原分类 | 数量 | 修订建议 |
|---|---:|---|
| 现行行政村已确认（B） | 4 | 改为具有B级历史或业务身份支持的现行候选 |
| 现行村候选（C） | 2 | 保留 |
| 已撤销并入新云山村 | 1 | 历史合并关系有B级支持 |
| 撤村设居 | 2 | 转换事件证据需要逐项登记 |
| 自2009年起即为社区 | 6 | 改为最早可用快照已记录为社区 |

其中合金、清江的具体B级证据并没有在本包中逐条展示，我不能替你认证这两条证据已经达到B级要求。

数字可以作为待收口分类保留，但不能声称本轮已经完成15个实体的独立认证。

---

## 九、Q8：VILLAGE_ENTITY_STATUS_LEDGER还缺什么？

根据你提供的字段描述，我接受账本的总体设计。但因为本轮没有看到实际JSON及脚本，我不能确认下面的字段是否已经存在，只能将它们作为验收要求。

我建议正式将账本升级为**时态行政实体证据账本**，而不仅是村级状态表。

### 9.1 本体关系

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 267" width="100%">
    <rect x="94" y="8" width="152" height="42" rx="6" fill="#2563eb" fillOpacity=".1" stroke="#2563eb"/>
    <text x="170" y="25" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">Village Entity</text>
    <text x="170" y="40" textAnchor="middle" fontSize="10" fill="currentColor">稳定实体身份</text>
    {#each [{x:6,y:94,w:102,t:"Entity State",s:"时间切片"},{x:119,y:94,w:102,t:"Transition",s:"沿革事件"},{x:232,y:94,w:102,t:"Source Code",s:"来源编码"},{x:6,y:181,w:102,t:"Geometry",s:"空间表达"},{x:119,y:181,w:102,t:"Evidence",s:"主张证据"},{x:232,y:181,w:102,t:"Anchor",s:"位置候选"}] as n}
      <rect x={n.x} y={n.y} width={n.w} height="43" rx="5" fill="#64748b" fillOpacity=".07" stroke="#94a3b8"/>
      <text x={n.x+51} y={n.y+17} textAnchor="middle" fontSize="10" fontWeight="600" fill="currentColor">{n.t}</text>
      <text x={n.x+51} y={n.y+32} textAnchor="middle" fontSize="10" fill="currentColor">{n.s}</text>
    {/each}
    <path d="M170 50 V70 H57 V94 M170 70 H283 V94 M170 70 V94" stroke="#94a3b8" fill="none"/>
    <path d="M57 137 V181 M170 137 V181 M283 137 V181 M108 202 H119 M221 202 H232 M146 181 L83 137 M196 181 L255 137" stroke="#94a3b8" fill="none" strokeDasharray="4 3"/>
    <text x="170" y="248" textAnchor="middle" fontSize="11" fill="currentColor">每条关系均有时间、证据和核验状态</text>
  </svg>
</box>

尤其应该把历史沿革事件作为独立对象。

例如新云山村：

```yaml
transition_id: TR-XXXX
transition_type: MERGER

predecessors:
  - 官渡镇原云山村
  - 官渡镇原桥港村
  - 官渡镇原新安社区

successor: 官渡镇新云山村

effective_date: UNKNOWN
reported_no_later_than: 2022-04-18

evidence_ids:
  - OE-01

formal_approval_status: NOT_OBTAINED
geometry_inheritance_status: NOT_ESTABLISHED
```

不能直接在旧云山村记录中改名为新云山村，否则会丢失多前身合并关系。

### 9.2 必须增加的字段

| 字段组 | 必须内容 |
|---|---|
| 实体身份 | 稳定ID、实体类型、同名消歧键 |
| 编码 | namespace、原始编码、编码有效期 |
| 时间 | 有效时间、观测时间、发布日期、采集时间 |
| 沿革 | predecessor、successor、事件类型、生效日期 |
| 来源 | URL、发布机构、原始信息提供者、文件哈希 |
| 证据依赖 | upstream_source_id、source_family、独立性状态 |
| 主张 | claim_id、支持或反驳、直接性、证据等级 |
| 缺席证据 | 清单是否完整、检索是否成功、消歧是否成功 |
| 几何 | geometry_id、来源、CRS、有效时间、权利状态 |
| 锚点 | anchor_id、候选身份、落面状态、距离、匹配规则 |
| 核验方式 | 自动计算、人工录入、人工转录、独立复核 |
| 冲突治理 | supersedes、contradicts、retracted、未解决事项 |
| 发布治理 | 研究准入、训练准入、生产发布准入分别记录 |

时间字段建议采用双时态设计：

- `valid_time`：事实在现实世界中成立的时间。
- `transaction_time`：事实被写入知识库的时间。

这将解决很多历史数据更新导致的错误覆盖问题。

### 9.3 建议新增十道账本门禁

| 编号 | 门禁 | 验收要求 |
|---|---|---|
| EL01 | 实体唯一性 | 同名不同实体不会被合并 |
| EL02 | 编码命名空间 | 不同编码体系不会直接等同 |
| EL03 | 时态完整性 | 观测时间不冒充事件生效时间 |
| EL04 | 来源追溯 | 原文、URL、哈希及提取位置齐备 |
| EL05 | 证据适格性 | 证据与具体主张匹配 |
| EL06 | 缺席推理控制 | 清单不完整或查询失败不得推导不存在 |
| EL07 | 沿革完整性 | 前身、后继、事件关系可追溯 |
| EL08 | 集合迁移 | 对象新增、移出、去重逐项对账 |
| EL09 | 自动化纪律 | 人工录入与机器核验边界明确 |
| EL10 | 发布隔离 | 实体状态核验不得自动提升生产资格 |

其中EL05、EL06、EL08是本轮新增的重点阻断项。

---

## 十、Q9：有没有被误读为生产放行的风险？

有，而且风险不小。

最危险的几个字段是：

| 字段或表述 | 潜在误读 |
|---|---|
| `CONFIRMED` | 行政身份、坐标、边界均可信 |
| `CURRENT_VILLAGE` | 已完成最新官方行政身份认证 |
| `B级` | 政府已经认证整个几何资产 |
| `ENTITY_RECONCILED` | T02可以直接映射到现势围栏 |
| `NO_ANCHOR_RESOLVED` | 已经解决锚点缺失 |
| `LEDGER_COMPLETE` | 可以进入模型训练或发布 |

我建议强制采用独立的发布状态。

```yaml
entity_identity:
  status: SUPPORTED
  evidence_grade: B

anchor_validity:
  status: NOT_ESTABLISHED

geometry_validity:
  status: NOT_ESTABLISHED

geometry_rights:
  status: UNRESOLVED

research_eligibility:
  status: CONDITIONAL

training_eligibility:
  status: NOT_AUTHORIZED

production_eligibility:
  status: HOLD
```

### 建议直接写入README及账本Schema的禁止语

<WritingBlock id="58321" variant="standard">本账本仅用于行政实体状态、历史沿革及锚点异常的研究筛查。

实体身份得到证据支持，不代表其锚点位置正确、管辖范围准确、几何数据具有合法使用权，亦不代表已通过模型训练或生产发布门禁。

历史名录、项目台账及工作名单中的记录，不得未经适格性和时效核验直接转换为现行行政建制认证。

任何实体合并、撤销、社区化或更名判断，均不得自动触发T02原始几何删除、边界合并、POI替换、D03修改或冻结基线更新。

本账本不构成官方行政区划证明，不构成真实边界准确性证明，不构成G10/G11通过凭证，不构成执行或发布授权。</WritingBlock>

---

## 十一、Q10：你没有自查到的其他缺陷

除了上述问题，我再补充七项。

### 11.1 乡村试点的定义可能出现了时态循环

此前651个村面是根据T02历史属性中的镇、乡类型筛选出来的。

但你现在发现青竹湖镇、新港镇等上级建制已经发生变化。

因此必须区分两个研究总体：

- **历史T02镇乡村集合**：根据T02原始属性筛选。
- **现势D03镇乡行政村集合**：根据现势实体和现势上级行政路径筛选。

前者适合研究历史几何数据，后者才更符合用户实际关注的「乡镇的村」。

不能通过T02的历史乡镇属性决定2026年的现势村级研究范围。

**这是整个乡村试点的研究分母问题，不只是15个异常对象的问题。**

### 11.2 651条记录与646个唯一实体必须统一对账

本轮数字为：

\[
613+14+24=651
\]

此前数字为：

\[
622+4+20=646
\]

前者是记录级统计，后者是唯一名称键口径。

二者不必矛盾，但没有直接可比性。

建议生成记录级、代码级、名称组合级和最终实体级四张交叉矩阵，明确重复记录是否集中在匹配、未匹配或乡镇变更类别中。

不要把24条T02未匹配记录直接称为24个已撤销行政村。

### 11.3 「961村名」不能称为961行政村

你本轮说T02共有：

- 961村名；
- 268社区或居委会名。

合计1,229条。

而之前的统计是：

- 864村；
- 263社区；
- 5居委会；
- 97其他。

两种统计之间的关系显然是：

\[
961=864+97
\]

所以961更准确的称谓应当是**非社区／居委会名称记录**，除非你已经对97条其他记录重新完成分类。

建议保留原始四分类，不将农场、直属区域等对象纳入行政村数量。

### 11.4 9个历史异常单位的数量尚未对齐

§5.5提到「这9个单位」。

但§4中：

- 2个撤村设居；
- 6个最早快照已为社区。

合计8个。

加上旧云山村历史合并前身才达到9个。

然而旧云山村并不是社区化案例。

必须明确这9个对象的成员，并说明9是指所有历史冲突对象，还是专门指村名与社区名冲突对象。

### 11.5 人工录入与D10的边界需要明确

你说官方文件采用人工录入可核，而锚点核验全部机器化。

这两句话并不必然矛盾，但需要先定义D10约束的范围。

如果D10禁止的是人工地理真值、人工锚点裁定，那么政府原文的人工转录可以作为来源采集行为。

如果D10禁止任何人工参与实体判定，那么当前人工录入流程就必须登记为例外或者改为自动提取。

建议记录：

```yaml
acquisition_mode: MANUAL_TRANSCRIPTION
claim_extraction_mode: DECLARED
ground_truth_annotation: false
manual_geometry_adjudication: false
independent_machine_validation: PENDING
```

不能把人工转录说成机器化自动获取，也不能因为允许人工转录就放宽人工实体裁定的边界。

### 11.6 CC-BY-4.0与「授权未授权」语义冲突

你对D03的登记为：

> CC-BY-4.0、授权未授权。

这里至少要区分：

- 上游仓库声明的许可证；
- 原始数据权利链是否已经核实；
- 项目是否批准使用；
- 是否允许派生资产分发。

建议改成：

```yaml
declared_license: CC-BY-4.0
upstream_rights_chain: NOT_VERIFIED
project_use_approval: PENDING
redistribution_approval: PENDING
official_data_status: DERIVED_THIRD_PARTY_DATA
```

不要用一个“未授权”字段否定上游已声明的许可证，也不要因为仓库声明了CC-BY就自动认为原始地名数据的全部权利已经明确。

### 11.7 SHA256与可复算不是事实真实性证明

我接受你提供的四个产物哈希及确定性重跑说明作为治理信息，但它们只能分别证明或支持：

| 机制 | 能证明什么 |
|---|---|
| 文件SHA256 | 文件身份与完整性 |
| 确定性脚本 | 相同输入下的输出一致性 |
| 原文可追溯 | 主张具有可检查来源 |
| 来源适格性 | 该证据能否支持该主张 |
| 独立复核 | 执行和推理是否通过外部检查 |

它们不能相互替代。

一份错误的名录，也可以拥有完全正确的哈希和完全确定性的解析结果。

---

## 十二、下一轮最小收口任务

我不建议再次扩大数据采集范围，也不建议继续追求更多官方报道。

当前应该先解决账本自身的逻辑一致性。

| 优先级 | 工作 | 验收标准 |
|---|---|---|
| P0-1 | 新旧15对象集合迁移 | 14共同、1移出、1新增逐项解释 |
| P0-2 | 时态声明整改 | 历史证据与2026现行状态分开 |
| P0-3 | 来源与主张重新定级 | B级文件不自动认证现行建制 |
| P0-4 | 蓝塘寺错误清单溯源 | 保存原lemma ID、URL、快照及提取路径 |
| P0-5 | 研究总体重新定义 | T02历史范围与D03现势范围分别统计 |
| P0-6 | 651/646及961/864口径对账 | 行、名称、代码、实体四级闭合 |
| P1-1 | 永福村沿革核验 | 找到新设、合并或更名事件直接证据 |
| P1-2 | 九个历史冲突对象复核 | 对象集合、事件类型及几何状态明确 |
| HOLD | 新模型训练、几何修改及发布 | 不执行 |

本轮不需要重新跑全部R12，也不需要等待高德额度恢复才能解决这些问题。

---

## 十三、最终裁决

| 请示 | 裁决 |
|---|---|
| Q1 三对象判定 | 部分接受；永福新设机制未证明，蓝塘寺旧冲突撤销，云山合并关系接受 |
| Q2 来源独立性 | 未建立完全独立性，按证据家族而非文件数登记 |
| Q3 B级适格性 | 保留具体历史及业务事实的B级，不等同于正式建制认证 |
| Q4 时效 | 历史事实保留；无条件现行声明撤销 |
| Q5 T02面名冲突 | 冲突成立，时间及错误方向未定 |
| Q6 C级双通道 | 不升级无条件CONFIRMED |
| Q7 15对象分类 | 暂定接受，集合迁移和分母收口前不得冻结 |
| Q8 实体状态账本 | 本体方向接受，增加双时态、来源依赖与主张门禁 |
| Q9 生产风险 | 增加显式禁止项，继续HOLD |
| Q10 额外缺陷 | 七项，其中研究总体、集合迁移与统计分母为P0 |

```yaml
review:
  correction_blocks: [18, 19]
  status: CONDITIONAL_PASS

ledger:
  ontology_direction: ACCEPTED
  schema_certification: NOT_PERFORMED
  evidence_grading: REVISION_REQUIRED
  temporal_semantics: REVISION_REQUIRED
  cohort_reconciliation: HOLD

entities:
  yongfu:
    historical_status: SUPPORTED_B
    establishment_mechanism: UNRESOLVED

  lantangsi:
    previous_conflict_basis: REVOKED
    current_candidate: STRONGLY_SUPPORTED
    formal_current_status: NOT_VERIFIED

  guandu_old_yunshan:
    historical_merger: SUPPORTED_B
    effective_date: UNKNOWN

  huaxinshi_and_fusheng:
    status: CURRENT_VILLAGE_CANDIDATE
    grade: C

T02:
  representation_conflict: OBSERVED
  historical_geometry_authenticity: NOT_ESTABLISHED
  error_direction: UNRESOLVED

release:
  research_ledger: CONDITIONAL
  final_classification_freeze: HOLD
  G10: HOLD
  G11: HOLD
  execution_authorization: false
```

## 十四、我对CGKB研究方向的新判断

这轮工作实际上让我们进一步理解了全国五级行政区划围栏工程应该建立怎样的本体。

以前的思路是：

**行政名称 → 编码 → 几何 → 围栏。**

现在应该调整为：

<box border radius="lg" padding={3} gap={2}>
  {#each [{n:"01",t:"行政实体身份",d:"确定研究对象是谁"},{n:"02",t:"实体生命周期",d:"确定何时存在、如何变化"},{n:"03",t:"证据与来源",d:"确定哪些主张获得了什么支持"},{n:"04",t:"空间表达",d:"关联历史几何、现势几何及代理几何"},{n:"05",t:"质量与权利",d:"确定几何能否使用、在哪些条件下使用"},{n:"06",t:"围栏产品",d:"在独立生产门禁通过后生成"}] as item,i}
    <row align="center" gap={3}>
      <title size="xl" color="secondary">{item.n}</title>
      <box flex={1} gap={0}>
        **{item.t}**
        <caption>{item.d}</caption>
      </box>
    </row>
    {#if i<5}<divider/>{/if}
  {/each}
</box>

我甚至建议将这次研究形成的实体生命周期本体提升为CGKB的通用核心组件，而不是留在长沙R12的临时脚本里。

因为蓝塘寺、永福、云山、繁荣所揭示的四类问题——来源错误、实体出现机制、历史合并、同码异形——在全国村级围栏工程中都可能反复发生。

**本轮接受研究成果，但不批准最终冻结15对象分类。先完成六项P0收口，再进行一次范围严格限定的冻结复核，不需要重新设计整个账本。**

本次裁决已对部分公开来源进行外部核查，但未执行你本地的三个脚本、验证四个产物哈希或逐条复算15个实体，因此不构成对全部实现结果的独立认证。所有新执行、数据修改和发布仍需另行授权。