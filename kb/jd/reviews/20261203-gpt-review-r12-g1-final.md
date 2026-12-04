# CGKB R12 · G1 四项收口最终裁决

<row align="center" gap={2}>
  <badge color="success" size="lg">G1-A PASS</badge>
  <badge color="success" size="lg">G1-B PASS</badge>
  <badge color="danger" size="lg">G1-C HOLD</badge>
</row>

**我的最终意见：G1 的内部验证工作已经通过，但 G1 整体仍为 CONDITIONAL PASS，不得标记为完整 PASS。**

这次四项收口基本解决了上一轮提出的问题。尤其是 1,397 与 538 的交叉表、14,000 点的正反向闭环，以及 41 条异常明细，已经把研究从「看起来合理」推进到了有明确证据边界的状态。

但我还要指出两个小问题：

1. 41 条异常的 C 类根因判断，证据还不够充分。
2. 97.1% 的指标名称必须与实际使用的 1,397 个宽松子串样本一致。

下面逐项裁决。

## 一、1,397 与 538：解释成立

<badge color="success">PASS</badge>

### (a) 复核方法

按 POI ID 建立两个集合：

- S：R12 严格名称匹配唯一集合。
- L：E-A 宽松村名子串命中集合。

检查集合交集、差集和并集。

### (b) 独立算术复核

\[
|S|=538,\quad |L|=1397
\]

\[
|S\cap L|=538
\]

\[
|S-L|=0
\]

\[
|L-S|=859
\]

\[
|S\cup L|=1397
\]

因此：

\[
S\subseteq L
\]

不存在集合基数矛盾。

两套规则的用途也确实不同：

| 规则 | 数量 | 用途 |
|---|---:|---|
| 严格精确匹配 | 538 | 村级锚点身份识别 |
| 宽松唯一村名子串 | 1,397 | 坐标空间一致性诊断 |
| 宽松独有 | 859 | 额外的空间诊断样本 |

**我确认：E-A 使用 1,397，R12 锚点供给使用 538，是合理的。**

E-A 关注的是一个 POI 的名称是否指向一个唯一的 T02 村名，以及它的坐标是否落入相应村面；它不要求这个 POI 一定是村委会。

因此，党支部、治保调解委员会等可以进入 E-A 诊断集，但不能因此成为 R12 的村级锚点。

### (c) 一个文档一致性问题

你举的「白箬铺镇光明村村民委员会」例子需要修正文案。

如果剥离镇名前缀后得到「光明村」，而且全市确实只有一个「光明村」，那么按照你描述的严格规则，它应该进入 538 个唯一匹配集合。

如果它实际上被判为 `NAME_AMBIGUOUS`，就意味着全市唯一性条件没有成立。

这两种情况不能同时成立。

请以 POI ID 对应的实际归一化结果为准，修正示例，不需要重新设计两套规则。

**裁决：集合关系 PASS，个别示例的文字解释待修正，不阻塞 G1。**

---

## 二、E-D：G1-B 可以升级 PASS

<badge color="success">PASS（限定范围）</badge>

### (a) 复算方法

14,000 个 WGS-84 测试点，七个区县各 2,000 个。

两条闭环：

\[
WGS84 \rightarrow GCJ02 \rightarrow WGS84
\]

\[
GCJ02 \rightarrow WGS84 \rightarrow GCJ02
\]

检查中位数、P95 和最大残差。

### (b) 复算结果

| 指标 | 正向闭环 | 反向闭环 |
|---|---:|---:|
| 中位数 | 0.009 μm | 0.009 μm |
| P95 | 0.136 μm | 0.135 μm |
| 最大值 | 0.165 μm | 0.164 μm |

按最大残差计算：

\[
1m/0.165\mu m \approx 6.06\times10^6
\]

确实有约 6.8 个数量级的数值余量。

<badge color="success">数值闭环 PASS</badge>

### (c) 一个必须保留的技术限定

E-D 本身不能证明 GCJ-02 转换公式与现实世界的真实坐标完全一致。

原因是正变换 F 和逆变换 I 可能共享同一套错误参数，仍然能够得到非常好的闭环残差。

所以必须区分：

| 验证目标 | E-D 能否证明 |
|---|---|
| 正反向函数数值闭环 | 能 |
| 实现没有明显数值不稳定 | 能 |
| 两个方向的调用逻辑一致 | 能，结合 E-C |
| GCJ-02 公式符合权威定义 | 不能单独证明 |
| T02 实际坐标一定是 WGS-84 | 不能 |
| POI 真实定位精度 | 不能 |

### G1-B 升级的最终理由

我不是仅凭 E-D 就升级 G1-B。

而是综合：

- E-A：转换后 T02-relative concordance 明显改善。
- E-B：长沙实际坐标偏移量级不可忽略。
- E-C：转换方向及调用顺序正确。
- E-D：正反向数值闭环通过。

这四项构成了完整的内部验证链。

因此，我批准：

**G1-B 从 CONDITIONAL 升级为 PASS，但 PASS 的准确含义是「转换执行链及内部空间一致性验证通过」，不是「外部 CRS 真实性验证通过」。**

## 三、41 条不一致：C 类方向合理，但不能直接认定为 T02 覆盖缺口

<badge color="warning">CONDITIONAL</badge>

这是本轮我唯一不完全接受的根因裁定。

### (a) 复核方法

你提供的分类：

| 类别 | 数量 |
|---|---:|
| A 名称与位置一致性疑点 | 0 |
| B POI 定位质量疑点 | 12 |
| C 村界几何或版本疑点 | 21 |
| D 边界谓词及数值精度问题 | 6 |
| E 未能自动归因 | 2 |
| **合计** | **41** |

距离分布：

| 最近村面边界距离 | 数量 |
|---|---:|
| 0–10m | 3 |
| 10–50m | 3 |
| 50–200m | 14 |
| 大于 200m | 21 |
| **合计** | **41** |

算术完全闭合。

### (b) 我认可什么？

我认可两个判断：

1. 不能把 41 条不一致直接归因于坐标转换错误。
2. 21 条远离最近村面边界的样本，确实值得优先检查 T02 的空间覆盖、几何完整性和版本问题。

尤其是如果这些异常不是集中在某个方向、某个区县，而是分布于不同位置，那么全局坐标偏移作为统一解释的可能性会降低。

但这里有一个关键的空间逻辑问题。

**距最近村面边界超过 200m，不等于位于所有村面之外。**

举例：

<grid columns={2} gap={2}>
  <grid-item>
    <box border radius="lg" padding={2} gap={1}>
      **情形 A：真正的覆盖缺口**
      <svg viewBox="0 0 160 112" width="100%" xmlns="http://www.w3.org/2000/svg">
        <path d="M5 8 H64 V103 H5 Z M96 8 H155 V103 H96 Z" fill="#16A36A" fillOpacity="0.15" stroke="#16A36A" strokeWidth="1.5"/>
        <circle cx="80" cy="54" r="5" fill="#E05252"/>
        <path d="M64 54 H75 M85 54 H96" stroke="#E05252" strokeDasharray="3 2"/>
        <text x="80" y="17" fontSize="8" fill="currentColor" textAnchor="middle">无村面覆盖</text>
        <text x="80" y="91" fontSize="8" fill="#E05252" textAnchor="middle">POI</text>
      </svg>
      <text color="secondary" size="xs">点不在任何村面内，支持覆盖缺口假设。</text>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="lg" padding={2} gap={1}>
      **情形 B：落入其他村面**
      <svg viewBox="0 0 160 112" width="100%" xmlns="http://www.w3.org/2000/svg">
        <path d="M5 8 H76 V103 H5 Z M84 8 H155 V103 H84 Z" fill="#16A36A" fillOpacity="0.15" stroke="#16A36A" strokeWidth="1.5"/>
        <circle cx="120" cy="54" r="5" fill="#E05252"/>
        <path d="M84 54 H114" stroke="#E05252" strokeDasharray="3 2"/>
        <text x="40" y="17" fontSize="8" fill="currentColor" textAnchor="middle">目标村</text>
        <text x="120" y="17" fontSize="8" fill="currentColor" textAnchor="middle">其他村</text>
        <text x="120" y="91" fontSize="8" fill="#E05252" textAnchor="middle">POI</text>
      </svg>
      <text color="secondary" size="xs">点落在其他村面内，不能称为 T02 未覆盖。</text>
    </box>
  </grid-item>
</grid>

### (c) 我要求补充的唯一关键统计

请针对 21 条 C 类样本，增加以下字段：

| 字段 | 意义 |
|---|---|
| `target_village_id` | 名称匹配的目标村 |
| `actual_village_id` | 实际落入的村面 |
| `inside_any_polygon` | 是否落入任意村面 |
| `inside_target_polygon` | 是否落入目标村面 |
| `nearest_boundary_distance_m` | 到最近村面边界的距离 |
| `nearest_target_boundary_distance_m` | 到目标村边界的距离 |
| `polygon_gap_or_overlap` | 是否存在缝隙或重叠 |

据此拆成：

- C1：确实位于全部 T02 村面之外，疑似覆盖缺口。
- C2：落入其他村面，疑似 POI 归属、位置或行政区划版本问题。
- C3：几何重叠、缝隙或无效几何。
- C4：证据不足。

如果 21 条全部满足 `inside_any_polygon=false`，那么我会接受「这 21 条存在 T02 村面覆盖缺口」这一判断。

但即使如此，也还需要 POI 位置可信度证据，才能排除 POI 本身定位错误。

### 是否需要去掉 21 条后重新计算一致率？

<badge color="warning">不建议作为主指标</badge>

纯算术上：

\[
\frac{1356}{1397-21}=98.55\%
\]

但这个 98.55% 是通过排除已经发生不一致的样本得到的。

如果 C 类的判断本身又是根据这些不一致样本得出的，就会产生结果条件化偏差。

我的建议：

- 主指标继续保留 **97.1%（1,356/1,397）**。
- 可以将 98.55% 作为排除 21 条后的敏感性分析。
- 只有在独立证明这 21 条属于不符合预先定义的样本纳入条件时，才能另外报告过滤后的指标。
- 不允许用 98.55% 替代原始结果。

**41 条异常分类不阻塞 G1，但 C 类的具体根因不能冻结为已证实事实。**

另外，A 类的命名也建议明确一下：既然 41 条都是 E-A 的名称与空间不一致样本，A=0 应解释为「未发现 POI 名称语义本身异常的独立根因」，而不是「不存在名称与位置不一致」。否则容易造成概念混淆。

---

## 四、97.1% 的指标名称：建议再改一次

<badge color="warning">CONDITIONAL</badge>

你采用的：

> 唯一名称匹配 POI 的命名村面空间一致率（T02-relative concordance）

仍有一点歧义。

原因是 1,397 并不是 538 个严格名称匹配 POI，而是宽松子串命中集合。

我建议正式改成：

**基于全市唯一村名子串命中样本的 T02 村面空间一致率**

英文：

*Unique Village-name Substring Sample T02-relative Spatial Concordance*

并且固定指标定义：

| 项目 | 定义 |
|---|---|
| 样本 | 1,397 个 POI |
| 选取规则 | POI 原始名称包含全市唯一的 T02 村名子串，按最长命中规则确定目标村 |
| 分母 | 1,397 |
| 分子 | 转换后 POI 坐标落入对应目标村面的数量 |
| 结果 | 1,356 / 1,397 = 97.1% |
| 对照 | 不转换 1,127 / 1,397 = 80.7% |
| 参照基准 | T02 村面 |
| 评价性质 | 来源相对空间一致性，非真实边界精度 |

另外，建议报告同时展示严格 538 样本的空间一致性结果。它更贴近 R12 实际村级锚点的语义范围。

这不是 G1 的阻塞条件，但可以进一步证明 E-A 结论不是由额外 859 个非锚点 POI 主导的。

---

## 五、客户材料的 G1-C HOLD 标注：可以使用

<badge color="success">PASS</badge>

你提出的表达方向正确，但我建议把「数值闭环」和「空间一致性」分开说，避免客户理解成已经验证了真实地理坐标精度。

推荐直接使用：

<WritingBlock id="83164" variant="document">### 空间基准验证状态

本轮已完成高德 POI 坐标转换执行链核验、正反向数值闭环测试，以及以 T02 村面为参照的空间一致性对照验证。

- **G1-A：PASS** — 坐标转换方向、调用顺序及分析处理链核验通过。
- **G1-B：PASS** — 正反向数值闭环测试通过，转换后相对 T02 的空间一致性明显改善。
- **G1-C：HOLD** — T02 原始坐标参考系语义及历史转换链尚未取得独立外部证据，独立空间基准验证待完成。

因此，本轮已完成内部坐标处理链与来源相对空间一致性验证，但尚未独立确认 T02 的实际坐标参考系，也未完成村级边界精度验证。

**G1 整体状态：CONDITIONAL PASS。**</WritingBlock>

这段话可以用于客户材料。

特别注意三个不能省略的限定：

1. 「相对 T02」。
2. 「内部数值闭环」。
3. 「G1-C HOLD」。

不要在页面上只显示一个绿色 G1 PASS。

---

## 六、剩余门禁及最终状态

我认为现在不应该再扩大 G1 的研究范围。

<box border radius="lg" padding={3} gap={3}>
  **CGKB 当前门禁状态**

  <row justify="between" align="center">
    **G1-A 转换执行链**
    <badge color="success">PASS</badge>
  </row>
  <text color="secondary" size="xs">调用方向、转换顺序和代码路径。</text>
  <divider color="subtle"/>
  <row justify="between" align="center">
    **G1-B 内部一致性**
    <badge color="success">PASS</badge>
  </row>
  <text color="secondary" size="xs">正反向闭环与 T02-relative concordance。</text>
  <divider color="subtle"/>
  <row justify="between" align="center">
    **G1-C 外部坐标语义**
    <badge color="danger">HOLD</badge>
  </row>
  <text color="secondary" size="xs">等待 T02 来源方 CRS 声明或独立控制点。</text>
  <divider color="subtle"/>
  <row justify="between" align="center">
    **G2 采集完整性**
    <badge color="warning">待复核</badge>
  </row>
  <text color="secondary" size="xs">77 镇乡的逐请求、分页、容差档位与去重审计。</text>
  <divider color="subtle"/>
  <row justify="between" align="center">
    **G3 输入条件**
    <badge color="warning">待复核</badge>
  </row>
  <text color="secondary" size="xs">B/R 空间单元有效性、拓扑和归属关系。</text>
  <divider color="subtle"/>
  <row justify="between" align="center">
    **G4 独立精度验证**
    <badge color="danger">HOLD</badge>
  </row>
  <text color="secondary" size="xs">独立村界真值、盲评及精度指标。</text>
</box>

### 最终回答

| 问题 | 裁决 |
|---|---|
| 1. 交叉表解释 | PASS，修正个别示例 |
| 2. E-D 与 G1-B | G1-B 升级 PASS；不是 E-D 单独通过，而是四项证据共同通过 |
| 3. 41 条 C 类判断 | CONDITIONAL；需要区分真正面外点与落入其他村面的点 |
| 4. 97.1% 指标命名 | 建议改为「唯一村名子串命中样本的 T02 村面空间一致率」 |
| 5. 客户材料标注 | PASS，G1-C HOLD 必须保留 |

**我的最终裁决：G1 内部验证通过，外部空间基准验证保留 HOLD，G1 总体 CONDITIONAL PASS。**

接下来可以正式转入 G2、G3 收口，不必继续围绕 GCJ-02 转换做无边界的重复实验。

唯一需要保留的后续工作是：取得 T02 外部坐标语义证据，以及对 21 条疑似覆盖缺口完成空间关系拆分。这两件事不应再被混为一个门禁。