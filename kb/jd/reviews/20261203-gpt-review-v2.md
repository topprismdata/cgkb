# CB-GCN 长沙独立实现 v2 · 第三轮独立复核裁决

**评审日期：2026-12-03｜评审范围：v2 锚点补、全链路运行、E3 偏差研究、λ 隔离实验**

## 一、总体裁决

这轮比上一轮有实质性进步。尤其是三件事值得肯定：

1. 锚点供给从原来的极低检出率提升到667/841，研究输入发生了实质变化。
2. 你没有把E3当成无条件可信的真值，而是主动检查了参考几何与陈述面积之间的矛盾。
3. 你撤回了上一版关于 λ 驱动面大小变化的因果断言，并区分了原始标签与后处理几何。

第三点尤其重要。这说明你开始建立真正的实验因果纪律，而不是看到结果变化就寻找解释。

但我有一个核心判断：

**v2 证明了你的系统能够在更丰富的锚点条件下生成社区标签和空间面；尚未证明这些面在真实社区管辖范围意义上更准确。**

<box border radius="lg" padding={3} gap={3}>
  <row align="center">
    **v2 锚点检出**
    <spacer/>
    <badge color="success">计算通过</badge>
  </row>
  <title size="2xl" color="success" tabularNums>79.2%</title>
  <text color="secondary" size="xs">667 / 841，名称、街道、区三级约束匹配，未经独立核验</text>
  <divider color="subtle"/>
  <row align="center">
    **城区图标签落位**
    <spacer/>
    <badge color="success">计算通过</badge>
  </row>
  <title size="2xl" tabularNums>246 / 256</title>
  <text color="secondary" size="xs">96.1%，城区候选点中落入空间单元的标签数</text>
  <divider color="subtle"/>
  <row align="center">
    **E3 九社区比较**
    <spacer/>
    <badge color="warning">描述性结果</badge>
  </row>
  <title size="2xl" tabularNums>0.120</title>
  <text color="secondary" size="xs">九个选定案例的 IoU 中位数，不是总体精度</text>
  <divider color="subtle"/>
  <row align="center">
    **λ 隔离**
    <spacer/>
    <badge color="success">局部结论成立</badge>
  </row>
  <title size="2xl" tabularNums>0 / 14,915</title>
  <text color="secondary" size="xs">同一 D 下非锚点原始标签变化数量</text>
  <divider color="subtle"/>
  <row align="center">
    **真实围栏发布**
    <spacer/>
    <badge color="danger">HOLD</badge>
  </row>
  <text color="secondary" size="sm">锚点独立核验、参考面质量和真实管辖范围准确性均未建立。</text>
</box>

本轮我不会要求你推翻 v2，也不建议回退到 v1。

我建议保留 v2 作为新的实验基线，但严格限制它的结论范围。

---

## 二、A–F 逐条裁决

| 项目 | 裁决 | 我的判断 |
|---|---|---|
| A 锚点79.2% | 成立 | 必须与可用标签覆盖率分开 |
| B E3 IoU 0.120 | 成立 | 有局部比较价值，无总体精度意义 |
| C 三个 sliver | 部分成立 | E3 存在强烈异常，但不能直接认定根因 |
| D λ 默认值 | 部分成立 | 支持暂时保留 λ=1，不支持完整几何结论 |
| E 富雅坪北扩 | 成立 | 仅限对应运行及其 bbox 比较 |
| F 文艺新村/富雅坪原因 | 成立 | 需要受控重跑，但不必立即扩大实验规模 |

### A. 79.2% 锚点匹配率——成立

首先，你不能把79.2%写成社区锚点覆盖率，更不能写成社区识别准确率。

现在实际上存在四个不同的数字：

<box border radius="lg" padding={3} gap={3}>
  <title size="sm">锚点数据漏斗</title>
  {#each [{n:"名称/街/区匹配",v:667,p:100,c:"#64748b",d:"667 / 841"},{n:"城区几何内",v:256,p:38.38,c:"#3b82f6",d:"256 / 667"},{n:"落入空间单元",v:246,p:36.88,c:"#16a34a",d:"246 / 667"},{n:"城区标签落位率",v:246,p:96.09,c:"#0d9488",d:"246 / 256"}] as x}
    <box gap={1}>
      <row align="center">
        <text weight="medium" size="sm">{x.n}</text>
        <spacer/>
        <title size="lg" tabularNums>{x.v}</title>
      </row>
      <box height="10px" background="surface-tertiary" radius="full" clip>
        <box height="10px" background={x.c} radius="full" width={`${x.p}%`}/>
      </box>
      <caption>{x.d}</caption>
    </box>
  {/each}
</box>

注意：256是进入城区图的候选标签，246是实际落入空间单元的标签。411个城区外点位不是简单意义上的错误点位，它们可能对应城区外的社区，也可能涉及研究区边界与行政区划覆盖口径不一致。

建议最终采用以下四个指标：

| 指标 | 当前结果 | 含义 |
|---|---:|---|
| Name-constrained Match Rate | 79.2% | 名称关联候选检出 |
| Urban Graph Inclusion Rate | 38.4% | 匹配候选中进入城区图的比例 |
| Graph Label Placement Rate | 96.1% | 城区候选标签成功落位比例 |
| Independently Verified Anchor Rate | UNKNOWN | 独立核验后的可信锚点比例 |

第四项目前不能用79.2%代替。

**建议正式表述：**

> 基于名称、街道及区级约束的自动匹配，在841个社区实体中检出667个候选锚点，检出率79.2%。其中256个候选点位进入城区空间图，246个成功落入空间单元。该结果反映自动检索与图构建的输入供给能力，不代表锚点身份及社区归属已得到独立验证。

还有一个值得注意的事项：你使用的是名称、街道、区三级约束，但这些约束之间可能不是独立证据。

例如，街道和区信息可能同时来自同一个上游名称解析过程。不能把三重约束直接理解为三份独立证据。

---

### B. E3 IoU 中位数0.120——成立

这里需要区分三个问题：

1. 模型输出与E3是否空间重合？
2. 模型输出与E3是否具有相似的几何规模？
3. E3是否代表真实社区管辖范围？

IoU只能直接回答第一个问题。

第二个问题需要面积比、边界距离等指标辅助。

第三个问题目前没有证据。

因此，0.120不是纯粹没有意义的数字，但也不是稳定性指标。

我建议把九个案例分为三类：

<box border radius="lg" padding={3} gap={3}>
  <title size="sm">E3 参照质量分组</title>
  <box gap={1}>
    <row align="center">
      **I类：参照几何高度异常**
      <badge color="danger">不可评价</badge>
    </row>
    <text size="sm">嘉雨、马王堆、水风井</text>
    <caption>面积相对陈述面积缩小98.8%至100%，不宜用于模型误差评价。</caption>
  </box>
  <divider color="subtle"/>
  <box gap={1}>
    <row align="center">
      **II类：参照可用性待核验**
      <badge color="warning">条件评价</badge>
    </row>
    <text size="sm">文艺新村、富雅坪、留芳岭</text>
    <caption>存在面积、空间位置或陈述信息异常，需要补充几何验证。</caption>
  </box>
  <divider color="subtle"/>
  <box gap={1}>
    <row align="center">
      **III类：可用于局部比较**
      <badge color="success">有限使用</badge>
    </row>
    <text size="sm">宝南街、走马楼、燕山街</text>
    <caption>当前提供的面积差异相对较小，但仍不能视为权威真值。</caption>
  </box>
</box>

这里还有一个统计问题。

你报告的是九个社区 IoU 中位数0.120，但九个案例并不是随机抽取的841个社区样本。

所以这个中位数只代表当前选定案例集合，不代表长沙整体，也不代表城区整体。

建议报告：

- 九个案例各自 IoU。
- 参照质量分层后的分组 IoU。
- 有效参照案例的独立中位数。
- 每个案例的面积比、质心落入率及边界距离。
- 所有参照异常案例的排除理由。

**不要简单删除三个 sliver 后，把剩余六个案例的中位数改称模型总体表现。**

---

### C. 三个 sliver 社区——部分成立

你的方向是正确的，但目前结论还可以更精确。

先看三组数字：

| 社区 | E3 面积 | 模型面面积 | 倍数 |
|---|---:|---:|---:|
| 嘉雨 | 0.0003 | 0.176 | 587倍左右 |
| 马王堆 | 0.0032 | 2.156 | 674倍左右 |
| 水风井 | 0.0061 | 0.216 | 35倍左右 |

<text color="secondary" size="xs">单位均为 km²，倍数按未四舍五入原始数值应复核。</text>

这三组数据非常不寻常。

但是，要特别注意：

**参照面很小，不一定意味着模型面正确；模型面很大，也不一定意味着模型面错误。**

锚点落在模型面内只能证明：

`ANCHOR_CONTAINMENT = PASS`

不能证明：

`BOUNDARY_CORRECTNESS = PASS`

我建议将三者的评价状态改为：

| 检查项目 | 裁决 |
|---|---|
| E3 几何与陈述面积一致性 | FAIL |
| E3 参考几何可用于 IoU 评价 | HOLD |
| 模型锚点保持 | PASS（按报告数字） |
| 模型面真实准确性 | NOT EVALUABLE |

还需要进一步检查 E3 的原始点集。

你现在提供的是：

- 嘉雨6点。
- 马王堆6点。
- 水风井29点。

需要核查点位是否存在大量重复、坐标精度退化、异常聚集、重复采样，以及原始多边形生成时是否使用了错误的投影坐标系或单位。

建议额外记录：

- 原始点数与去重后点数。
- 唯一坐标数。
- 凸包面积。
- 最小旋转矩形面积。
- 点集最近邻距离分布。
- 多边形有效性。
- 生成前后坐标范围。
- CRS及面积计算单位。

这比单纯报告面积偏差更能定位 E3 的退化原因。

**可以将它们定性为 E3 参照数据异常，但不能直接将其定性为已经查明根因的 E3 数据质量事故。**

---

### D. λ 隔离是否足以支持不改默认 λ？——部分成立

这是本轮最值得仔细处理的地方。

你现在得到的是：

<box border radius="lg" padding={3} gap={2}>
  <title size="sm">同一 D、seed=0：λ 对原始标签的影响</title>
  <grid columns={2} gap={2}>
    <grid-item background="surface-secondary" radius="md" padding={2}>
      <caption>λ=1.0</caption>
      <title size="2xl" color="success">1.000</title>
      <text size="xs" color="secondary">锚点保持率</text>
    </grid-item>
    <grid-item background="surface-secondary" radius="md" padding={2}>
      <caption>λ=0.0</caption>
      <title size="2xl" color="danger">0.744</title>
      <text size="xs" color="secondary">锚点保持率</text>
    </grid-item>
  </grid>
  <divider color="subtle"/>
  <row justify="between">
    **非锚点原始标签变化**
    <title size="xl" color="success" tabularNums>0 / 14,915</title>
  </row>
  <row justify="between">
    **原始锚点标签变化**
    <title size="xl" color="warning" tabularNums>63 / 246</title>
  </row>
</box>

这个结果实际上支持一个很明确的判断：

**在这次同一 D、seed=0 的受控隔离中，λ 对非锚点原始标签没有观察到影响，但对锚点标签有明显影响。**

这可能意味着 λ 的主要作用是约束锚点身份，而不是改善非锚点分类。

但要注意，你没有提供 λ 的完整数学定义，因此我不会进一步推断它一定是锚点硬约束系数或某个特定损失项的权重。

#### D1. 能支持什么？

如果你的工程合同是：

> 已有可信锚点必须保持自身社区标签。

那么 λ=1.0 是当前更符合这个合同的配置。

即使没有后处理几何实验，这个结论也可以成立，因为它直接来自原始标签层面的锚点保持结果。

#### D2. 不能支持什么？

不能写：

- λ=1.0 使模型整体准确率更高。
- λ=1.0 改善了社区几何。
- λ=1.0 使文艺新村和富雅坪的边界更准确。
- λ=0.0 导致面变小。
- λ 是模型质量的最优参数。

尤其是63/246个锚点标签发生变化，意味着 λ 对锚点归属具有明显影响，应该检查这63个锚点究竟发生了什么变化。

它们是随机错误、类别冲突，还是模型将部分锚点分配给其他社区？这是很有价值的诊断信息。

#### D3. 我的建议

暂时不改默认 λ，理由不是已经证明 λ=1.0 最优，而是：

1. 当前 λ=1.0 满足锚点保持约束。
2. λ=0.0 已观察到锚点标签丢失。
3. 尚未发现足以支持切换默认值的正面证据。

因此，配置状态应该是：

```yaml
lambda_default: 1.0
lambda_status: PROVISIONAL
reason:
  - anchor_preservation_contract
  - controlled_raw_label_comparison

geometry_effect: NOT_ESTABLISHED
global_optimality: NOT_TESTED
```

#### D4. 后处理几何需要跑吗？

**需要，但不需要立即扩展成大规模实验。**

我建议做一个严格的配对实验：

| 条件 | λ=1.0 | λ=0.0 |
|---|---|---|
| 图 D | 完全相同 | 完全相同 |
| 模型参数 | 不变 | 不变 |
| seed | 相同 | 相同 |
| 原始预测 | 各自保存 | 各自保存 |
| 后处理算法 | 完全相同 | 完全相同 |
| 删除规则 | 完全相同 | 完全相同 |
| 几何评价 | 完全相同 | 完全相同 |

注意，不能把两个 λ 条件的面生成过程分别调整到看起来合理。

应将后处理脚本、阈值、最小连通块规则、空面处理规则全部冻结。

然后至少输出：

- 每社区原始单元数。
- 每社区后处理单元数。
- 面积变化。
- 锚点包含情况。
- 面几何变化率。
- 两个 λ 结果之间的几何 IoU。
- 删除单元的归属与原因。

这将回答一个关键问题：

**λ 改变了锚点标签之后，是否会通过空间分配及后处理改变最终面？**

这比单纯比较最终面积更重要。

---

### E. 富雅坪向北外扩——成立，但必须严格限定

你这次对两组数据的区分是正确的。

<box border radius="lg" padding={3} gap={3}>
  <title size="sm">富雅坪北缘对照</title>
  <box gap={1}>
    **原始 v2 运行**
    <row align="baseline">
      <title size="2xl" color="danger" tabularNums>28.2162°</title>
      <spacer/>
      <text color="secondary" size="xs">模型 bbox 北缘</text>
    </row>
    <caption>E3 参照北缘：28.2131°</caption>
    <badge color="warning">越过参照 bbox 约0.0031°</badge>
  </box>
  <divider/>
  <box gap={1}>
    **同一 D 隔离运行**
    <row align="baseline">
      <title size="2xl" tabularNums>28.2136°</title>
      <spacer/>
      <text color="secondary" size="xs">模型 bbox 北缘</text>
    </row>
    <caption>E3 参照北缘：28.2131°</caption>
    <badge color="warning">越过参照 bbox 约0.0005°</badge>
  </box>
</box>

这两个结果不能混合。

如果坐标系和单位相同，纬度差换算为距离：

- 原始 v2：约344米。
- 同一 D 隔离：约56米。

这是近似距离，不是精确边界距离。

而且 bbox 北缘越界只能证明模型几何的最北坐标超过了 E3 几何的最北坐标。

它不能证明：

- 整个面向北移动。
- 面整体偏北。
- 北侧一定存在错误扩张。
- 真实社区北界应该在哪里。

建议把正式描述改成：

> 在原始 v2 运行结果中，富雅坪输出面 bbox 的北缘超过 E3 参考面 bbox 北缘约0.0031°。该结果表明两者在北向空间范围上存在差异，不构成真实管辖边界错误的独立证据。受控隔离运行中，该差异缩小至约0.0005°，且两个 λ 条件的输出面相同。

还有一个值得补充的地方：你应计算实际面与参考面的差集：

\[
E_{\text{outside}}=A_{\text{model}}\setminus A_{\text{E3}}
\]

\[
E_{\text{missing}}=A_{\text{E3}}\setminus A_{\text{model}}
\]

然后分别计算面积。

这样可以区分北向局部突出与整个面的位置偏移。

---

### F. 文艺新村、富雅坪是否应该受控重跑？——成立

我建议跑，但目标不是重新追求更高的 IoU。

你现在有一个非常好的研究机会：

- 同一 D。
- 同一图。
- 同一后处理。
- 两个 λ。
- 两个异常案例。
- 可重复的原始预测。

这足以形成一轮很有价值的因果隔离实验。

不过，我建议把任务分成两个层次。

**第一层：λ 几何影响实验**

直接使用 D 项所述的同一 D、同一后处理对照，回答 λ 是否改变最终几何。

**第二层：异常案例诊断实验**

只针对文艺新村和富雅坪检查：

| 诊断项 | 文艺新村 | 富雅坪 |
|---|---|---|
| 原始锚点位置 | 核验 | 核验 |
| 锚点到输出面距离 | 计算 | 计算 |
| 锚点到 E3 面距离 | 计算 | 计算 |
| 输出面与 E3 差集 | 计算 | 计算 |
| 各 HMO 块违反情况 | 计算 | 计算 |
| 空间单元邻接关系 | 检查 | 检查 |
| 删除单元位置 | 检查 | 检查 |
| 不同 λ 输出差异 | 比较 | 比较 |

其中有一个我特别想让你检查的指标：

**社区输出面是否包含该社区锚点，是否包含其他社区锚点。**

你目前报告锚点保持率1.000，但还应区分：

- 每个社区至少包含自己的锚点。
- 一个面是否包含多个不同社区的锚点。
- 同一社区是否被分裂成多个面。
- 多个社区是否意外合并为一个连通区域。

这些指标比单纯的面积更接近模型的结构性正确性。

---

## 三、v2 全链路究竟能支持什么？

我把当前证据划分成五个层次。

| 层次 | 目前可以声明的内容 | 当前状态 |
|---|---|---|
| 数据检索 | 自动检出667个匹配候选 | 有产物数字支持 |
| 图构建 | 构建15,161个空间单元、1,627个HMO块 | 有产物数字支持 |
| 标签生成 | 形成246类原始标签分配 | 有产物数字支持 |
| 几何生成 | 生成246个输出面，后处理删除13个单元 | 有产物数字支持 |
| 真实管辖范围 | 输出面接近真实社区边界 | 未证明 |

### 3.1 块违反率8.1%值得特别关注

132/1,627个HMO块违反率8.1%，意味着你目前的输出还存在一定的语义块约束冲突。

但必须先搞清楚分母和违反定义。

建议分开计算：

- HMO块数量违反率。
- 违反块覆盖面积比例。
- 违反块涉及社区数量。
- 违反块内部标签纯度。
- 不同等级H/M/O的违反率。

因为一个面积很小的块与一个覆盖数平方公里的块，不能具有相同的风险权重。

另外，要检查132个违反块是否集中在少数社区。如果高度集中，说明系统可能存在局部结构性问题；如果广泛分散，则可能反映全局建模约束不足。

### 3.2 246个输出面不等于841个社区的覆盖

当前图只使用256个城区标签，其中246个成功落位。

因此，不能说 v2 已经完成841个社区的围栏生成。

应该将输出分成：

- 已产生面。
- 有锚点但未进入城区研究图。
- 匹配到候选但没有形成可用标签。
- 未检出锚点。
- 研究范围外。
- 无法评价。

**面数量、社区实体数量和真实管辖覆盖率必须分开。**

---

## 四、下一步优先级

你提出的两个主要方向，我建议排序如下。

<box border radius="lg" padding={3} gap={3}>
  <row align="start">
    <title size="2xl" color="success">01</title>
    <box flex={1} gap={1}>
      **(a) 同一 D＋同一后处理的受控实验**
      <badge color="success">最高优先级</badge>
      解决 λ 是否改变最终几何的问题，同时完成文艺新村、富雅坪异常诊断。
    </box>
  </row>
  <divider/>
  <row align="start">
    <title size="2xl" color="success">02</title>
    <box flex={1} gap={1}>
      **(b) 锚点独立核验**
      <badge color="success">最高优先级</badge>
      246个实际参与图构建的标签应优先核验，而不是平均分配841个社区。
    </box>
  </row>
  <divider/>
  <row align="start">
    <title size="2xl" color="warning">03</title>
    <box flex={1} gap={1}>
      **(c) E3 参考几何质量审计**
      <badge color="warning">必须补充</badge>
      先查三个 sliver，再查富雅坪和文艺新村。重新建立参考面的质量分级。
    </box>
  </row>
  <divider/>
  <row align="start">
    <title size="2xl" color="warning">04</title>
    <box flex={1} gap={1}>
      **(d) HMO 违反结构分析**
      <badge color="warning">必须补充</badge>
      不能只报告8.1%，需要定位违反发生在哪里、影响多大。
    </box>
  </row>
  <divider/>
  <row align="start">
    <title size="2xl" color="secondary">05</title>
    <box flex={1} gap={1}>
      **(e) 扩大算法参数搜索**
      <badge>暂缓</badge>
      当前先不扩大 λ 搜索，也不增加更多模型变体。先解决数据和输出结构的可解释性。
    </box>
  </row>
</box>

### 关于锚点核验，我建议采用分层抽查

你有D10全自动约束，所以不能偷偷引入人工真值。

但可以做自动独立交叉验证：

1. 原始候选来源与当前匹配来源是否独立。
2. 社区名称是否存在别名、重名及历史更名。
3. 街道与区县路径是否一致。
4. 经纬度是否落入合理的研究区域。
5. 是否与其他社区锚点存在不合理重合或异常聚集。
6. 是否有第二个独立公开来源支持同一关联。

特别注意：如果第二个来源与第一个来源实际上复制自同一个数据源，不能算独立证据。

建议建立锚点证据等级：

| 等级 | 定义 |
|---|---|
| A | 两个以上可追溯的独立来源一致 |
| B | 一个可信来源且行政路径一致 |
| C | 仅名称及地理约束匹配 |
| D | 名称歧义、位置异常或冲突 |
| U | 无法确认 |

当前667个候选最多先登记为C级，不能直接升级为A或B。

---

## 五、这轮还遗漏了哪些应该主动做的事情？

我认为有五项。

### 5.1 需要一个锚点冲突矩阵

这是本轮最值得补充的结构性检查。

246个落位标签之间，应该检查：

- 同一个空间单元是否存在多个候选社区标签。
- 同一社区是否有多个锚点落入同一空间单元。
- 不同社区锚点是否落入相邻单元。
- 锚点位置是否与社区名称所对应的行政路径矛盾。

建议生成：

`ANCHOR_CONFLICT_MATRIX`

它应成为图构建之前的固定门禁，而不是模型生成之后才检查。

### 5.2 必须区分锚点保持与锚点正确

这是 λ 实验最容易被误读的地方。

你证明了 λ=1.0 能够保持246个锚点的原始标签。

但如果某些锚点最初就匹配错了，λ=1.0 会更加稳定地保持错误。

所以：

\[
\text{Anchor Preservation}
\neq
\text{Anchor Correctness}
\]

建议今后将这两项完全分开。

### 5.3 检查 HMO 块违反是否具有方向性

8.1%的违反率可能来自：

- 空间单元切分造成的边界效应。
- 不同社区标签在同一语义块内混合。
- 块构建规则本身的问题。
- 模型传播造成的跨块标签污染。
- H/M/O等级差异。

不能直接用一个整体违反率来判断模型是否满足空间语义约束。

### 5.4 补充输出面的拓扑与互斥门禁

至少检查：

| 门禁 | 检查内容 |
|---|---|
| T1 | Polygon/MultiPolygon 几何有效 |
| T2 | 面积大于0 |
| T3 | 不同社区之间的重叠面积 |
| T4 | 同一社区的连通分量数 |
| T5 | 锚点包含率 |
| T6 | 其他社区锚点误包含率 |
| T7 | 输出面与研究区边界关系 |
| T8 | 删除单元后的面积变化 |

其中 T3、T4尤其重要。

你现在的246个面是246个社区标签的输出结果，但不代表它们之间不存在空间重叠、空洞或碎片化。

### 5.5 建立实验运行的完整身份

本轮同时存在：

- 原始 v2 unseeded SimNet。
- 同一 D、seed=0 的 λ 隔离。
- 不同原始标签。
- 不同面单元计数。
- 不同后处理结果。

这些不能只靠文件名管理。

建议每次运行固定记录：

```yaml
run_id: unique_run_id

graph_hash: sha256
anchor_hash: sha256
reference_hash: sha256

model_config_hash: sha256
seed: 0
lambda: 1.0

raw_prediction_hash: sha256
postprocess_config_hash: sha256
output_geometry_hash: sha256

evaluation_config_hash: sha256
```

这样未来才能回答：

究竟是锚点变化、图变化、模型变化、后处理变化，还是参考面变化导致结果不同。

---

## 六、建议的下一轮实验合同

我建议把下一轮命名为：

**R03 · Anchor Integrity & Geometry Attribution**

只做以下工作，不扩大范围。

<box border radius="lg" padding={3} gap={3}>
  <title size="lg">R03 验收清单</title>
  {@body const tasks = [{id:"r1",name:"冻结 v2 基准",desc:"记录 graph、anchor、prediction、postprocess 全部哈希"},{id:"r2",name:"同一 D 的 λ=1 / λ=0 几何对照",desc:"同一后处理、相同规则，比较输出几何"},{id:"r3",name:"文艺新村与富雅坪差异诊断",desc:"差集、锚点、HMO、邻接、删除单元"},{id:"r4",name:"三个 sliver 的 E3 质量审计",desc:"坐标、点集、凸包、有效性、面积单位"},{id:"r5",name:"246 个锚点冲突与独立证据检查",desc:"不引入人工验证集，保留未知状态"},{id:"r6",name:"132 个 HMO 违反块定位",desc:"面积加权、等级分层、社区分布"},{id:"r7",name:"246 个输出面的拓扑门禁",desc:"重叠、碎片、锚点误包含、空洞"}]}
  {@body const [done,setDone] = DIL.useState([])}
  <row align="center" justify="between">
    <text color="secondary" size="xs" tabularNums>{done.length} / {tasks.length} 项完成</text>
    <text color="secondary" size="xs" tabularNums>{Math.round(done.length/tasks.length*100)}%</text>
  </row>
  <box height="7px" background="surface-tertiary" radius="full" clip>
    <box height="7px" background="#16a34a" radius="full" width={`${done.length/tasks.length*100}%`}/>
  </box>
  {#each tasks as task}
    <checkbox key={task.id} checked={done.includes(task.id)} onChange={v=>setDone(old=>v?[...old,task.id]:old.filter(x=>x!==task.id))}>
      <box gap={1}>
        **{task.name}**
        <caption>{task.desc}</caption>
      </box>
    </checkbox>
  {/each}
</box>

### R03 通过条件

1. λ 默认值有明确的工程契约依据。
2. λ 对最终几何的影响得到同条件实测。
3. E3 异常参照被隔离，不进入有效评价集合。
4. 锚点身份与锚点保持得到区分。
5. 246个输出面的基本拓扑及互斥质量得到检查。
6. 所有结果可以从冻结输入和运行配置复算。

没有通过以上门禁，不启动更大规模的算法搜索。

---

## 七、最终裁决

```yaml
review:
  round: R03_PREPARATION
  date: 2026-12-03

v2:
  anchor_candidate_discovery: PASS_WITH_SCOPE_LIMIT
  urban_graph_inclusion: REPORTED
  label_placement: REPORTED
  geometry_generation: REPORTED
  real_boundary_accuracy: NOT_ESTABLISHED

E3:
  reference_quality: HOLD
  sliver_cases: NOT_EVALUABLE
  nine_case_iou_median: DESCRIPTIVE_ONLY
  overall_accuracy_claim: PROHIBITED

lambda:
  raw_label_isolation: PASS_WITH_SCOPE_LIMIT
  non_anchor_label_invariance: OBSERVED
  anchor_preservation: FAVOR_LAMBDA_1
  geometry_effect: NOT_ESTABLISHED
  default_lambda: 1.0_PROVISIONAL

geometry:
  anchor_containment: REPORTED
  HMO_violation: 8.1_PERCENT_REPORTED
  topology_validation: PENDING
  cross_community_overlap: PENDING

release:
  research_artifact: CONDITIONAL
  production_boundary: HOLD
```

**最后，我想强调一个判断：你现在不应该再把主要精力放在把 IoU 从0.12提高到0.2上。**

你已经有了246类标签、246个输出面，也有了可用于分析的空间图。现在最有价值的是搞清楚：

- 哪些锚点可信？
- 哪些参考面可信？
- 哪些面是由真实空间证据支持的？
- 哪些结果只是模型对输入约束的稳定响应？
- λ 究竟约束了什么？
- 空间语义冲突发生在哪里？

这几个问题解决之后，再谈算法改进才有意义。

我倾向于保留 v2，不回退，不扩大参数搜索，先完成 R03 的七项工作。这样才能把这次从「能够生成面」真正推进到「知道生成的面为什么可信、为什么不可信」。