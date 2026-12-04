# GPT 第二轮方法论复核 · 回复存档

- **评审对象**：全国五级行政区划围栏工程 第二轮产出（WP0–WP7 + G0）
- **投送包**：[20261202-sent-package-round2.md](20261202-sent-package-round2.md)
- **评审会话**：ChatGPT conversation `6b0f620b-5954-83e9-9290-ef1e7e71400d`（2026-12-02）
- **本文件为 GPT 回复原文，未做删改**

---

# 全国五级行政区划围栏工程 · 第二轮独立方法论复核裁决

**评审日期：2026-12-02｜Round 02**

## 一、总体裁决

<card gap={3}>
  <row align="center">
    <text weight="medium">研究方向重定位</text>
    <spacer/>
    <badge color="success">PASS</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <text weight="medium">公开数据输入可行性研究</text>
    <spacer/>
    <badge color="warning">CONDITIONAL PASS</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <text weight="medium">CB-GCN 替代任务实验结论</text>
    <spacer/>
    <badge color="warning">需补证据</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <text weight="medium">全国五级行政区划资产完整性</text>
    <spacer/>
    <badge color="danger">FAIL</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <text weight="medium">含 T02 几何的新增对外发布</text>
    <spacer/>
    <badge color="danger">HOLD</badge>
  </row>
  <divider color="subtle"/>
  <row align="center">
    <text weight="medium">已发布陕西十市资产</text>
    <spacer/>
    <badge color="warning">REVIEW REQUIRED</badge>
  </row>
</card>

本轮最大的进步，不是完成了 WP0–WP7，而是发现了三个比 CB-GCN 算法性能更重要的问题：

- **数据权利问题**：T02 的可分发性缺乏充分依据。
- **空间覆盖问题**：局部边界贴合并不能证明整体行政区域完整。
- **行政身份问题**：几何层级、行政层级、实体编码三者没有真正统一。

这三个问题直接影响全国围栏工程的生产可信度。相比之下，CB-GCN 是否能在替代任务上超过最近锚基线，已经降为次级研究问题。

我建议把项目重新拆成两条独立主线：**行政区划资产工程**与**社区范围推断方法研究**。两条主线独立验收，任何一条的通过都不能替代另一条。

本轮是基于你提交的摘要数字进行的方法论审查，不是代码复核或原始数据复算。以下裁决不会把执行方自报的 PASS 当成独立实证结果。

## 二、A–I 逐条裁决

| 编号 | 裁决 | 核心问题 |
|---|---|---|
| A | 成立 | 名称关联候选不等于带归属标签的点位 |
| B | 部分成立 | 当前实现存在足以改变实验结论的结构性偏离 |
| C | 成立 | 质心归属不是数学意义上的上界 |
| D | 成立 | 特征置常量不等于删除语义信息 |
| E | 部分成立 | 暂缓分发正确，但内部研究并未自动获得授权 |
| F | 部分成立 | 相对坐标对齐有证据，绝对坐标系尚未证实 |
| G | 成立 | 覆盖缺口涉及已发布资产，必须提升优先级 |
| H | 成立 | 必须进行版本化语义迁移 |
| I | 成立 | 不能用不同输入、不同任务、不同实现否定原论文 |

### A. 「97.98% 社区零锚点」——成立

你确实存在口径偷换，而且不止一处。

原论文需要的是已经建立社区归属关系的空间点位，并以此进行空间语义建模与社区归属推断。你目前采集到的是通过名称匹配发现的候选点位，两者不是同一类资产。<Cite refs={["turn379922search0","turn379922search1"]}/>

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 214" width="100%">
    <rect x="12" y="8" width="316" height="44" rx="6" fill="#64748b" fillOpacity=".12" stroke="#94a3b8"/>
    <text x="170" y="25" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">公开空间点位</text>
    <text x="170" y="41" textAnchor="middle" fontSize="10" fill="currentColor">OSM POI / 楼栋 / 公共设施</text>
    <path d="M170 52 V70" stroke="#94a3b8" strokeWidth="1.5"/>
    <path d="M165 65 L170 71 L175 65" fill="none" stroke="#94a3b8"/>
    <rect x="12" y="72" width="316" height="44" rx="6" fill="#64748b" fillOpacity=".12" stroke="#94a3b8"/>
    <text x="170" y="90" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">名称关联候选</text>
    <text x="170" y="106" textAnchor="middle" fontSize="10" fill="currentColor">本轮供给盘点止于此处</text>
    <path d="M170 116 V158" stroke="#dc2626" strokeDasharray="4 3" strokeWidth="1.5"/>
    <rect x="86" y="125" width="168" height="24" rx="4" fill="#dc2626" fillOpacity=".1"/>
    <text x="170" y="141" textAnchor="middle" fontSize="11" fill="#dc2626">缺少可信归属关系证据</text>
    <rect x="12" y="160" width="316" height="44" rx="6" fill="#64748b" fillOpacity=".07" stroke="#94a3b8" strokeDasharray="4 3"/>
    <text x="170" y="178" textAnchor="middle" fontSize="12" fontWeight="600" fill="currentColor">带社区归属标签的关联点位</text>
    <text x="170" y="194" textAnchor="middle" fontSize="10" fill="currentColor">论文要求的输入类型</text>
  </svg>
</box>

另外，你提交的数字存在需要对账的地方：

- 841−824＝17，即只有17个社区存在候选点位。
- 同时又报告149个唯一 OSM ID。
- 149÷841＝0.177，而不是0.14。
- 97＋3＋18＝118，118÷841≈0.140。

因此，149个锚点、118次来源命中、17个有候选社区，必须分别明确实体集合及关联关系。否则这些数字不能放在同一统计口径下比较。

建议报告改成：

> 在指定数据快照、长沙研究范围及本研究定义的 OSM 检索和名称关联规则下，841个社区中有824个未检出名称关联候选点位。本轮未获得足以构建论文同口径监督输入的可信社区归属标签。该结果反映当前数据源及获取方法的局限，不代表全部公开数据的供给能力。

以下三项指标应独立存储：

| 指标 | 定义 |
|---|---|
| Candidate Coverage | 检出候选点位的社区比例 |
| Verified Association Coverage | 具备可信归属关系证据的社区比例 |
| Training-ready Coverage | 满足训练输入契约的社区比例 |

当前只能确认第一项。后两项应标记为未证实，而不是通过名称命中直接推导。

---

### B. CB-GCN 表现异常——部分成立

**我首先怀疑的是任务构造与实现，而不是论文方法本身。**

原因是密度从1增加到100，两个 GCN 都没有表现出稳定的学习趋势。尤其是零点位时 F1＝0.031，而加入一个点位后反而降至0.004–0.006。

<card gap={3}>
  <title size="sm">替代任务：测试面 F1</title>
  <caption>每个点位密度下的三种子均值</caption>
  <Chart content={{"chartType":"line","xKey":"density","series":[{"dataKey":"nasup","label":"NASUP"},{"dataKey":"aoi","label":"AOI 投票"},{"dataKey":"plain","label":"Plain GCN"},{"dataKey":"cb","label":"CB-GCN"}],"yAxisMin":0,"yAxisMax":0.15,"data":[{"density":"0","nasup":0,"plain":0.031,"cb":0.031},{"density":"1","nasup":0.123,"aoi":0.108,"plain":0.006,"cb":0.004},{"density":"3","nasup":0.119,"aoi":0.107,"plain":0.006,"cb":0.009},{"density":"10","nasup":0.122,"aoi":0.102,"plain":0.017,"cb":0.024},{"density":"30","nasup":0.119,"aoi":0.115,"plain":0.018,"cb":0.019},{"density":"100","nasup":0.116,"aoi":0.111,"plain":0.037,"cb":0.013}]}}/>
</card>

这不是通常意义上简单的性能不足，而是需要优先排除任务、标签空间、监督协议和评价实现异常的信号。

#### B1. 偏离项的排查顺序

以下是按潜在影响和排查价值排序，不是已经通过消融实验证明的贡献排名。

| 优先级 | 偏离项 | 潜在影响 |
|---|---|---|
| P0-1 | 训练社区与测试社区的标签空间、损失掩码 | 可能导致整个预测任务不可学习 |
| P0-2 | 全连接改为最近3个节点 | 改变信息传播范围及图拓扑 |
| P0-3 | 真实路网块面改为最近路段代理 | 改变原论文的空间语义关系 |
| P1-4 | 表示维度及分类层设计 | 可能造成类别表示与输出契约不一致 |
| P1-5 | 嵌入代替独热 | 改变输入语义及学习方式 |
| P1-6 | sigmoid / ReLU | 影响梯度、表示范围及训练稳定性 |
| P1-7 | 空间单元构成差异 | 影响图连通性及问题难度 |
| P2-8 | 自环 | 改变自身特征与邻域特征权重 |
| P2-9 | 未进行后处理 | 影响最终几何连续性与评价结果 |

#### B2. 最值得立即核查的隐藏问题：未见类别预测

你说有78个参考面，按空间分块留出29/49。

假如这是按社区类别划分训练集与测试集，且测试社区的类别没有在训练损失中出现，那么传统固定类别 GCN 分类器可能根本没有学习这些类别的有效监督信号。

此时实验不是在测社区边界推断，而是在测未见类别的空间分类能力。

必须检查：

- 训练类别集合与测试类别集合的交集。
- 测试社区锚点是否进入图、特征及监督。
- 输出分类维度是否包含所有测试类别。
- 标签 ID、输出列索引和解码结果是否一致。
- 零点位条件下非零 F1 是怎样产生的。
- 预测结果是否塌缩到少数类别。

如果这个问题存在，当前 WP5 的主要比较结论应直接标记为 `INVALID_TASK_PROTOCOL`，而不是继续做更多超参数实验。

#### B3. 仍需核对的论文实现项

原论文强调空间共现关系与近邻关系度的计算，不是仅使用普通 GCN 对距离特征进行分类。<Cite refs={["turn379922search1","turn379922search4"]}/>

你还应该检查邻接矩阵归一化、边权计算、消息传播方向、监督节点采样、类别不平衡处理、训练收敛条件、随机种子与最终几何解码。

对于论文没有充分披露的参数，应建立 `IMPLEMENTATION_ASSUMPTION_REGISTER`，明确区分：

`PAPER_SPECIFIED` / `PAPER_AMBIGUOUS` / `IMPLEMENTATION_CHOICE` / `INTENTIONAL_DEVIATION`

不允许把这些项目全部混成一个“论文组件已复现”的 PASS。

---

### C. F1＝0.739 是预言机上限吗？——成立，必须撤销上限声明

质心归属只是单元归属的一种规则，并不保证最大重叠面积，更不保证最大 F1。

<card gap={2}>
  <svg viewBox="0 0 340 192" width="100%">
    <rect x="15" y="24" width="310" height="118" rx="3" fill="#64748b" fillOpacity=".05" stroke="currentColor" strokeOpacity=".25"/>
    <path d="M15 24 H140 V58 H205 V110 H115 V142 H15 Z" fill="#3b82f6" fillOpacity=".22"/>
    <path d="M140 24 H325 V142 H115 V110 H205 V58 H140 Z" fill="#eab308" fillOpacity=".23"/>
    <path d="M140 24 V58 H205 V110 H115 V142" stroke="currentColor" strokeWidth="1.8" strokeDasharray="4 3" fill="none"/>
    <path d="M65 38 L253 38 L253 125 L65 125 Z" fill="none" stroke="currentColor" strokeWidth="2"/>
    <circle cx="159" cy="81.5" r="4" fill="#2563eb"/>
    <path d="M159 82 L159 153" stroke="#2563eb" strokeDasharray="3 3"/>
    <text x="159" y="166" fontSize="11" fill="#2563eb" textAnchor="middle">单元质心位于 A</text>
    <text x="75" y="17" fontSize="11" fill="#3b82f6">参考面 A</text>
    <text x="240" y="17" fontSize="11" fill="#ca8a04">参考面 B</text>
    <text x="170" y="186" fontSize="11" fill="currentColor" textAnchor="middle">质心所在区域不一定占据最大单元面积</text>
  </svg>
  <caption>示意：一个不可分割空间单元跨越两个参考面。</caption>
</card>

建议区分四种不同的参照水平。

| 类型 | 定义 | 是否严格上界 |
|---|---|---|
| O1 质心归属参考值 | 按质心所在面分配 | 否 |
| O2 最大重叠归属参考值 | 按最大相交面积分配 | 对特定面积准确率目标可成立 |
| O3 评价目标最优上界 | 在固定单元及归属约束下直接最大化指定评价指标 | 精确求解或有证明时成立 |
| O4 连续几何理想值 | 不受现有空间单元限制，完全等于参考面 | 理想条件下为1 |

定义空间单元 \(U_i\)、参考面 \(R_j\)，构造相交面积矩阵：

\[
a_{ij}=\operatorname{Area}(U_i\cap R_j)
\]

按最大重叠原则：

\[
\hat y_i=\arg\max_j a_{ij}
\]

这能优化特定条件下的总面积正确率，但未必能优化 macro-F1，因为不同参考面之间存在分配竞争和评价分母变化。

**立即整改：**

将目前的0.739改名为：

`CENTROID_ORACLE_REFERENCE_F1`

即“使用参考面信息的质心归属参照值”。

撤销「任何方法不应超过它」的声明。

同理，楼栋级0.739与200米网格0.505只能暂时说明两种粒度在质心归属规则下的表现差异，不能证明两者理论上限之间的差距。

---

### D. 语义消融是否扭曲结论？——成立

你目前的实验至少存在两个问题。

第一，置常量意味着所有节点共享一个特征值，但这个常量经过嵌入层之后可能仍是可训练向量，会影响网络偏置、激活和归一化。

第二，AOI和路网语义仍然存在于图的边结构中。

所以你的“仅距离”实际上应该叫：

**距离输入特征＋完整语义关系图。**

它不是纯距离模型。

<card gap={3}>
  <title size="sm">现有消融结果（ReLU，密度30）</title>
  {#each [{n:"完整模型",v:0.046},{n:"去 AOI 区分特征",v:0.036},{n:"去路网区分特征",v:0.043},{n:"去全部语义区分特征",v:0.046},{n:"距离特征＋仅泰森边",v:0.032}] as item}
    <box gap={1}>
      <row>
        <text size="sm">{item.n}</text>
        <spacer/>
        <text weight="medium" tabularNums>{item.v.toFixed(3)}</text>
      </row>
      <box height={10} radius="sm" background="#94a3b81c" clip>
        <box height={10} radius="sm" background="#64748b" width={`${item.v/0.05*100}%`}/>
      </box>
    </box>
  {/each}
</card>

正确的最低限度消融应为一个2×2因子设计：

| 实验 | 语义节点特征 | 语义关系边 |
|---|---|---|
| D00 | 无 | 无 |
| D10 | 有 | 无 |
| D01 | 无 | 有 |
| D11 | 有 | 有 |

四组必须共享相同的数据切分、随机种子、基础距离特征、训练预算和评价方式，并报告配对差异及不确定性。

再增加一个**语义置乱负对照**，保持特征频数和尽可能相近的图结构统计量，但破坏语义与空间归属之间的真实关系，以判断增益究竟来自语义还是图结构本身。

当前允许写：

> 在指定替代任务与现有语义关系图下，将 AOI 和路网区分特征置为常量后，三种子平均 F1 在当前报告精度下未发生变化。

禁止写：

- 语义特征没有价值。
- CB-GCN 的语义建模无效。
- 仅距离即可达到相同效果。

更重要的是，模型整体 F1 只有0.046，存在明显的低性能地板效应风险。在证明模型具备基本学习能力之前，消融实验的解释价值很有限。

---

### E. T02 的许可判定是否过严？——部分成立

**暂缓对外分发完全正确，但你对内部研究的判断反而偏宽松。**

我重新核查了 T02 上游仓库。其 README 明确区分了整理工作的权利与原始数据权利，并说明原始数据来源不详，时间跨度约为2010—2022年，大部分据估计为2016年前后。<Cite ref="turn164525view0"/>

CC0 只能覆盖声明者有权处分的权利，不能自动消除第三方的原始权利。<Cite refs={["turn164525search3","turn164525search4"]}/>

因此，“建议用于个人研究或学术分析”属于整理者的使用建议，并不是原始权利人的授权。

建议采用以下许可状态：

| 使用场景 | 裁决 |
|---|---|
| 隔离环境内的来源审计 | 有条件允许 |
| 内部研究与算法实验 | 风险待评估，不视为已授权 |
| 发表不含原始或可还原几何的统计结论 | 单独审核 |
| 发布 T02 原始几何 | HOLD |
| 发布 T02 聚合、简化或修复后的几何 | HOLD |
| 商业围栏产品交付 | HOLD |
| 作为正式行政区划依据 | REJECT |

这里还有一个你没有充分展开的问题：**数据版权合规与测绘地理信息合规是两套独立门禁。**

即使未来找到明确采用 CC0 或 CC-BY 的几何源，也不能直接推导出可以合法向社会发布中国行政区域地图。

《地图管理条例》《地图审核管理规定》对公开地图、行政区域界线表达及相关地理信息有独立要求，具体产品是否涉及审图、测绘资质及其他义务，需要按产品形态和使用场景判断。<Cite refs={["turn164525search0","turn164525search6","turn164525search7"]}/>

建议将 G0 拆为：

| 门禁 | 检查内容 |
|---|---|
| G0-A | 来源与数据获取方式 |
| G0-B | 原始权利及授权链 |
| G0-C | 派生资产许可兼容性 |
| G0-D | 测绘与地图发布合规 |
| G0-E | 数据安全及公开范围 |
| G0-F | 坐标参考系及转换历史 |
| G0-G | 数据年代与适用时点 |

G0 可以标记为 `AUDIT_COMPLETED`，但不能标记为 `PASS`。

另外，OSM 与其他数据混合之后是否整体适用 ODbL，需要区分派生数据库、集合数据库以及制成品，不能一概而论。<Cite ref="turn379922search20"/>

---

### F. 坐标系实测的证明力——部分成立

你的反例方向正确，但“贴合不携带坐标系信息”这个判断过于绝对。

需要区分两种情况：

<grid columns={2} gap={3}>
  <grid-item>
    <box border radius="lg" padding={2}>
      <svg viewBox="0 0 160 125" width="100%">
        <path d="M22 22 L130 15 L146 71 L112 108 L16 95 Z" fill="#64748b" fillOpacity=".08" stroke="currentColor" strokeWidth="2"/>
        <path d="M24 23 L129 17 L144 70 L111 106 L18 94 Z" stroke="#16a34a" strokeWidth="2" fill="none" strokeDasharray="4 3"/>
        <path d="M69 20 L64 60 L18 57 M64 60 L111 106 M64 60 L139 48" stroke="#16a34a" strokeWidth="1" fill="none"/>
      </svg>
      **独立来源自然贴合**

      <caption>对相对坐标对齐提供正面证据。</caption>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="lg" padding={2}>
      <svg viewBox="0 0 160 125" width="100%">
        <path d="M22 22 L130 15 L146 71 L112 108 L16 95 Z" fill="#64748b" fillOpacity=".08" stroke="currentColor" strokeWidth="2"/>
        <path d="M22 22 L130 15 L146 71 L112 108 L16 95 Z" stroke="#dc2626" strokeWidth="2" fill="none" strokeDasharray="4 3"/>
        <path d="M50 20 L90 105 M96 17 L127 93 M19 55 L140 51 M17 80 L138 80" stroke="#dc2626" strokeWidth="1" fill="none"/>
      </svg>
      **共享边界或裁剪后贴合**

      <caption>可能是处理流程强制产生的结果。</caption>
    </box>
  </grid-item>
</grid>

村级面平铺到某个区县边界，不代表必然贴合另一来源的区县边界。因此你的测试不是无效，而是必须排除共同来源、裁剪、吸附等循环验证问题。

我核查上游仓库后还发现了一个值得重点关注的事实：

T02 声称将58套数据统一为 EPSG:4326，但原始 `.prj` 曾声明多种坐标参考系，而仓库根据坐标数值表现进行了统一声明。<Cite ref="turn164525view0"/>

**统一 CRS 声明不等于正确完成坐标转换。**

你的现有证据支持：

| 主张 | 裁决 |
|---|---|
| 已测试区域 T02 与 OSM 局部相对对齐 | 支持 |
| 本次测试中的固定 GCJ 偏移假设更差 | 支持 |
| T02 全国数据均为准确 WGS84 | 不支持 |
| T02 完全不存在区域性坐标偏差 | 不支持 |
| T02 数据精度达到2–31米 | 不支持 |
| T02 村界不是直接描自当前 OSM 村界 | 有一定证据 |
| T02 与 OSM 完全不存在共同上游 | 不支持 |

#### 建议补充三类坐标系实验

第一类是**来源独立性审计**。回溯原始文件、原始 `.prj`、转换记录及几何处理历史，确定是否曾使用 OSM 边界进行裁剪或修正。

第二类是**独立几何对照**。寻找来源明确、允许用于研究且坐标参考系可信的独立行政边界，在多个区域自动匹配并评价局部偏差。

第三类是**区域性偏差检验**。不要只使用长沙一个位置的固定偏移量，应在不同区域分别比较候选坐标转换模型的残差分布。

至于 T02 是否存在独立的省级、市级几何，我目前核查的上游 README 可以确认存在省、市、县、乡镇、村的属性字段，但没有充分证据证明存在独立测制的上级边界资产。

**按省市字段 dissolve 出来的面，不是独立验证数据。**

---

### G. T02-COV-01 如何处理？——成立，P0级问题

我的选择是：

**先执行(c)，再立即执行(b)，最后根据结果决定是否执行(a)。**

即宁乡根因定位 → 陕西十市影响排查 → 全国推广。

但你现在把问题直接定性为“覆盖缺口而非坐标偏移”，依然略早。

宁乡79.6 km的异常值，很可能说明存在严重覆盖或实体选取问题，但还不能唯一确定根因。

至少需要排除：

| 根因编号 | 假设 | 自动检查方式 |
|---|---|---|
| COV-H01 | 原始村面数据缺失 | 核对原始记录及空间范围 |
| COV-H02 | 区县名称或编码映射错误 | 对比实体归属和编码分布 |
| COV-H03 | 过滤过程错误 | 逐阶段比较记录数和面积 |
| COV-H04 | 历史行政区划变化 | 对比来源年代及历史实体关系 |
| COV-H05 | 几何修复或合并丢失 | 比较修复前后几何 |
| COV-H06 | CRS 或单位异常 | 独立坐标与距离复算 |
| COV-H07 | 边界距离统计方法错误 | 检查采样权重及距离对象 |
| COV-H08 | OSM 对照面本身不完整或不一致 | 验证对照面的实体、年代和拓扑 |

尤其不能只评价双向边界距离。

设 T02 聚合面为 \(T\)，对照面为 \(R\)，至少增加以下三个指标：

\[
Coverage=\frac{|T\cap R|}{|R|}
\]

\[
Purity=\frac{|T\cap R|}{|T|}
\]

\[
IoU=\frac{|T\cap R|}{|T\cup R|}
\]

<box border radius="lg" padding={3} gap={3}>
  <svg viewBox="0 0 340 150" width="100%">
    <path d="M18 24 L220 13 L320 51 L296 123 L151 139 L22 115 Z" fill="#94a3b8" fillOpacity=".12" stroke="#94a3b8" strokeWidth="2"/>
    <path d="M18 24 L109 19 L130 61 L110 128 L22 115 Z" fill="#3b82f6" fillOpacity=".26" stroke="#3b82f6" strokeWidth="2"/>
    <text x="69" y="70" textAnchor="middle" fontSize="12" fill="#2563eb">T02</text>
    <text x="221" y="81" textAnchor="middle" fontSize="12" fill="currentColor">未覆盖区域</text>
    <path d="M201 25 L125 58" stroke="currentColor" strokeDasharray="4 3"/>
    <text x="226" y="23" fontSize="10" fill="currentColor">较大反向距离</text>
  </svg>
  <caption>示意图，非宁乡实际地图。局部几何可以与对照边界贴合，但整体覆盖仍可能严重不足。</caption>
  <divider/>
  <grid columns={2}>
    <grid-item>
      <caption>T02 → 对照边界</caption>
      <title size="xl" color="success">可能很小</title>
    </grid-item>
    <grid-item>
      <caption>整体面积覆盖率</caption>
      <title size="xl" color="danger">可能很低</title>
    </grid-item>
  </grid>
</box>

还需要增加：

- 缺口连通区域数量及面积分布。
- 不属于父级行政区的溢出面积。
- 子级面之间的重叠面积。
- 缺失行政实体数量。
- 几何处理前后的面积守恒检查。

对照面自身未经权威认证时，这些指标衡量的是**跨源一致性**，而不是绝对边界正确率。

陕西十市目前应统一调整为 `UNDER_REVIEW`，暂停新增生产依赖，但不能仅凭宁乡的异常就断言陕西十市全部错误。

---

### H. 层级下移一级与编码 Join 0——成立

我同意保留旧产物并进行版本化更正，但仅增加 append-only 更正块还不够。

你真正的问题是：**把数据集内部的树深度，当成了行政实体的语义层级。**

<box border radius="lg" padding={3} gap={2}>
  <grid columns={2}>
    <grid-item>
      <caption>旧体系：数据集相对层级</caption>
    </grid-item>
    <grid-item>
      <caption>新体系：全国标准层级</caption>
    </grid-item>
  </grid>
  {#each [{a:"缺失",b:"L1 · 省级",m:false},{a:"level=1",b:"L2 · 地级",m:true},{a:"level=2",b:"L3 · 县级",m:true},{a:"level=3",b:"L4 · 乡级",m:true},{a:"level=4",b:"L5 · 村级",m:true}] as item}
    <row align="center" gap={2}>
      <box flex={1} radius="md" background="surface-secondary" padding={2}>
        <text color={item.m?"default":"danger"}>{item.a}</text>
      </box>
      <icon name="arrow-right" color="secondary"/>
      <box flex={1} border radius="md" padding={2}>
        {item.b}
      </box>
    </row>
  {/each}
</box>

这是以陕西普通地级市数据集为例的映射，不能机械推广到直辖市、省直辖县级单位等特殊行政结构。

#### H1. 本体必须拆分三个概念

| 字段 | 语义 |
|---|---|
| `admin_level` | 行政区划标准语义层级 |
| `tree_depth` | 当前数据集中的相对深度 |
| `geometry_source_level` | 几何来源所对应的层级 |

同时增加 `entity_type`，区分正式行政区划、基层群众自治组织及其他统计或管理单元。尤其是村、社区不能简单视为与县、乡镇法律性质完全相同的行政层级。

#### H2. 编码问题不是补零就能解决

T02 九位编码与 D03 十二位编码 Join＝0，首先说明你正在使用不兼容的直接连接条件，并不能证明953个实体均无法匹配。

需要建立独立的编码映射资产，至少包含：

```yaml
entity_id: stable_internal_id
entity_type: community
admin_level: L5

source_codes:
  - namespace: T02
    code: source_code
    source_vintage: unknown

  - namespace: D03
    code: source_code
    source_vintage: versioned

mapping:
  status: UNVERIFIED
  method: null
  evidence_ids: []
```

匹配流程应先核实编码规范，再检查上级路径、历史时点、名称及独立空间证据。

特别禁止为实现100% Join 而强制补零、截断或自动确认模糊匹配。

#### H3. 已发布资产迁移方式

| 阶段 | 动作 |
|---|---|
| 旧版本 | 保留原始文件及哈希，不静默覆盖 |
| 更正记录 | 公布旧 `level` 字段的真实含义 |
| 新版本 | 引入标准行政层级及稳定实体 ID |
| 兼容层 | 保留原字段，明确标注 deprecated |
| 依赖扫描 | 检查全部下游系统是否误用旧层级 |
| 重新发布 | 在许可、覆盖和身份门禁全部满足后执行 |

这里的 append-only 是指审计历史不可抹去，不代表旧错误资产必须永久保持可下载、可消费状态。

---

### I. 是否正在用错误的基线否定论文？——成立

当前研究与论文之间至少存在五个不可直接等同的维度。

| 维度 | 原论文 | 当前研究 |
|---|---|---|
| 输入 | 带归属标签的关联点位 | 名称候选或参考面生成标签 |
| 研究目标 | 社区管辖范围推断 | 第三方参考面重建 |
| 评价对象 | 论文采用的社区真值 | 未经权威认证的 T02 参考面 |
| 空间建模 | 论文的完整空间关系构造 | 多项代理及简化 |
| 实现 | 作者实验实现 | 非等价的独立变体 |

因此当前实验不是严格复现，也不是严格意义上的外部验证，而是**受 CB-GCN 启发的受控替代任务实验**。

你提交的摘要中，以下表述必须修订：

| 原表述 | 问题 | 建议 |
|---|---|---|
| 公开数据给不了论文所需的输入 | 外推到全部公开数据 | 已调查数据源未满足同口径输入要求 |
| 论文空间建模组件复现 | 忽略实质性结构偏离 | 论文启发的空间建模组件实现 |
| CB-GCN | 容易被理解为等价实现 | CB-GCN-inspired variant |
| 预言机上限 | 无上界证明 | 质心归属参照值 |
| 语义特征零增益 | 缺少因果归因证据 | 当前消融未检出增益 |
| 纯公开数据下这条路不可生产 | 范围过宽 | 当前数据快照和输入契约下不具备生产准入条件 |

至于你完整报告是否还有其他容易误读的表述，因为本轮没有提交 WP7 全文，我无法确认。以上只针对送审摘要中实际出现的文字。

---

## 三、WP3–WP6 实验设计能否支撑结论？

**裁决：描述性结果 CONDITIONAL PASS；算法比较有效性 HOLD。**

当前可以记录如下事实：

> 在本项目构造的参考面重建任务、指定训练协议与实现变体下，已运行的 CB-GCN-inspired 模型未在所报告的 F1 均值上超过 NASUP。

但不能直接将其升级为：

> 在替代任务上，CB-GCN 未复现论文相对基线的优势。

两者看起来接近，证据要求实际上不同。后者需要先证明任务协议和实现有效，并完整对齐论文所涉及的比较基线。

### 3.1 最小补证据清单

| 门禁 | 实验要求 | 必须程度 |
|---|---|---|
| M01 | 训练与测试类别空间及监督协议检查 | 阻断项 |
| M02 | 人工构造的程序化合成场景正控 | 阻断项 |
| M03 | 小样本过拟合能力检查 | 阻断项 |
| M04 | 标签、预测解码、F1计算独立复算 | 阻断项 |
| M05 | 全连接与 KNN=3 的结构对照 | 必须 |
| M06 | 真实路网切分与最近路段代理对照 | 必须 |
| M07 | 相同输入、标签与预测范围的基线公平性 | 必须 |
| M08 | 逐种子、逐参考面配对结果 | 必须 |
| M09 | 质心参照值更正及最大重叠对照 | 必须 |
| M10 | 论文五种基线的完整结果及差异清单 | 必须 |

其中 M02 所说的人工构造是指使用程序生成已知归属关系的合成数据，不涉及人工地理标注，不违反你的全自动约束。

### 3.2 我最希望你做的三个实验

<box border radius="lg" padding={3} gap={3}>
  <row align="start">
    <svg viewBox="0 0 110 100" width="106px">
      <rect x="3" y="5" width="51" height="90" fill="#3b82f6" fillOpacity=".12" stroke="#3b82f6"/>
      <rect x="54" y="5" width="53" height="90" fill="#eab308" fillOpacity=".15" stroke="#ca8a04"/>
      {#each [16,32,46] as x}{#each [16,33,50,67,84] as y}<circle cx={x} cy={y} r="2.7" fill="#3b82f6"/>{/each}{/each}
      {#each [66,82,96] as x}{#each [16,33,50,67,84] as y}<circle cx={x} cy={y} r="2.7" fill="#ca8a04"/>{/each}{/each}
    </svg>
    <box flex={1} gap={1}>
      **实验一：最简单可解场景**

      两个规则区域、清晰标签、无噪声。

      检查 GCN 是否具备最基本的归属学习能力。
    </box>
  </row>
  <divider/>
  <row align="start">
    <svg viewBox="0 0 110 100" width="106px">
      {#each [0,1,2,3] as i}{#each [0,1,2,3] as j}
        <rect x={5+i*25} y={5+j*23} width="21" height="19" rx="2" fill={i<2?"#3b82f6":"#eab308"} fillOpacity=".22" stroke={i<2?"#3b82f6":"#ca8a04"}/>
        <circle cx={15+i*25} cy={14+j*23} r="3" fill={i<2?"#3b82f6":"#ca8a04"}/>
      {/each}{/each}
    </svg>
    <box flex={1} gap={1}>
      **实验二：充分监督与过拟合**

      固定小规模图，提供完整或高比例标签。

      排查损失函数、分类头、标签索引和训练链路。
    </box>
  </row>
  <divider/>
  <row align="start">
    <svg viewBox="0 0 110 100" width="106px">
      <rect x="4" y="5" width="102" height="90" fill="#64748b" fillOpacity=".05" stroke="#94a3b8"/>
      <path d="M4 50 H106 M55 5 V95" stroke="#94a3b8"/>
      <rect x="5" y="6" width="49" height="43" fill="#3b82f6" fillOpacity=".15"/>
      <rect x="56" y="6" width="49" height="43" fill="#16a34a" fillOpacity=".15"/>
      <rect x="5" y="51" width="49" height="43" fill="#3b82f6" fillOpacity=".15"/>
      <rect x="56" y="51" width="49" height="43" fill="#16a34a" fillOpacity=".15"/>
      {#each [[18,18],[40,35],[18,65],[40,80],[70,18],[92,35],[70,65],[92,80]] as p,i}
        <circle cx={p[0]} cy={p[1]} r="3.8" fill={i<4?"#3b82f6":"#16a34a"}/>
      {/each}
    </svg>
    <box flex={1} gap={1}>
      **实验三：已见类别与未见类别分离**

      分别测试社区内部节点留出、整个社区留出。

      判断性能异常是否来自任务协议。
    </box>
  </row>
</box>

三个实验通过前，不应继续扩大完整预注册矩阵。

如果预注册矩阵已经冻结，则保留原始注册记录，将剩余执行标记为 `SUSPENDED_PENDING_VALIDITY_AUDIT`。后续变更走正式 amendment，不能静默修改原计划。

---

## 四、下一步优先级裁决

你提出的五个候选任务，我的排序是：

<card gap={3}>
  {#each [{n:"01",t:"(a) 已发布陕西十市覆盖探针",p:"P0",d:"先定位宁乡根因，再检查历史发布资产的影响范围。",c:"#dc2626"},{n:"02",t:"(c) C02 层级与编码标准化",p:"P0",d:"不先统一实体身份，覆盖统计和几何替换都可能对错对象。",c:"#dc2626"},{n:"03",t:"(d) 权利明确的替代几何源",p:"P1",d:"建立独立来源准入与可替换的几何底座。",c:"#d97706"},{n:"04",t:"(e) 其他公开关联点位来源",p:"P2",d:"扩大供给调查，验证当前输入不足是否具有普遍性。",c:"#64748b"},{n:"05",t:"(b) 剩余预注册矩阵",p:"HOLD",d:"任务有效性尚未确认，继续扩展可能只会增加无效实验。",c:"#64748b"}] as item,i}
    {#if i>0}<divider/>{/if}
    <row align="start" gap={3}>
      <title size="xl" color="secondary">{item.n}</title>
      <box flex={1} gap={1}>
        <row align="center">
          <text weight="medium">{item.t}</text>
          <spacer/>
          <text size="xs" weight="medium" color={item.c}>{item.p}</text>
        </row>
        <caption>{item.d}</caption>
      </box>
    </row>
  {/each}
</card>

需要强调，(a)和(c)应该并行推进。

(d)可以同步做来源调查，但不应在实体身份契约尚未冻结时直接开展全国围栏重建。

(e)不需要无限扩张研究。建议预先定义有限来源目录、检索范围、匹配规则及结束条件，特别区分：

- 政府公开社区名录。
- 公开社区管辖地址与楼栋清单。
- 行政管理文件中的四至描述。
- 可公开下载且明确授权的行政区划数据。
- 带可信归属关系的公开地理点位。

政府网站可以公开浏览，不意味着其全部内容均可任意批量获取、加工及商用，仍然需要纳入来源准入。

### 两条主线的执行依赖

<box border radius="lg" padding={2}>
  <svg viewBox="0 0 340 352" width="100%">
    <rect x="66" y="7" width="208" height="37" rx="6" fill="#64748b" fillOpacity=".1" stroke="#94a3b8"/>
    <text x="170" y="30" fontSize="12" fontWeight="600" textAnchor="middle" fill="currentColor">Round 02 方法论裁决</text>
    <path d="M170 44 V59 H83 V75 M170 59 H257 V75" fill="none" stroke="#94a3b8" strokeWidth="1.5"/>
    {#each [{x:5,t:"A · 行政区划资产工程",c:"#2563eb"},{x:179,t:"B · 社区推断方法研究",c:"#64748b"}] as item}
      <rect x={item.x} y="75" width="156" height="38" rx="5" fill={item.c} fillOpacity=".1" stroke={item.c}/>
      <text x={item.x+78} y="98" fontSize="11" textAnchor="middle" fontWeight="600" fill={item.c}>{item.t}</text>
    {/each}
    {#each [{x:5,y:129,a:"宁乡根因定位",b:"陕西十市覆盖排查"},{x:5,y:191,a:"行政身份标准化",b:"数据权利与来源准入"},{x:5,y:253,a:"替代几何底座",b:"完整性与合规验证"},{x:179,y:129,a:"任务协议正控",b:"训练与标签复核"},{x:179,y:191,a:"关键偏离项对照",b:"公开点位供给补查"},{x:179,y:253,a:"有效性门禁通过后",b:"恢复预注册实验"}] as item}
      <rect x={item.x} y={item.y} width="156" height="46" rx="5" fill="#64748b" fillOpacity=".05" stroke="#94a3b8"/>
      <text x={item.x+78} y={item.y+18} textAnchor="middle" fontSize="11" fill="currentColor">{item.a}</text>
      <text x={item.x+78} y={item.y+34} textAnchor="middle" fontSize="10" fill="currentColor">{item.b}</text>
      <path d={`M${item.x+78} ${item.y-16} V${item.y}`} stroke="#94a3b8" fill="none"/>
    {/each}
    <path d="M83 299 V315 M257 299 V315" stroke="#94a3b8"/>
    <rect x="5" y="315" width="156" height="30" rx="5" stroke="#2563eb" fill="#2563eb" fillOpacity=".09"/>
    <rect x="179" y="315" width="156" height="30" rx="5" stroke="#64748b" fill="#64748b" fillOpacity=".09"/>
    <text x="83" y="334" fontSize="11" textAnchor="middle" fill="#2563eb" fontWeight="600">独立生产发布门禁</text>
    <text x="257" y="334" fontSize="11" textAnchor="middle" fill="currentColor" fontWeight="600">独立研究结论门禁</text>
  </svg>
</box>

---

## 五、本轮应该主动发现而没有发现的问题

除 A–I 之外，我认为你还遗漏了八项重要工作。

### 5.1 数据时态一致性——严重遗漏

T02 上游数据年代可能跨越2010—2022年，且主要集中于2016年前后。<Cite ref="turn164525view0"/>

这意味着你可能在用历史几何匹配较新的行政区划实体。

行政区划撤并、社区拆分、村改居、街道调整都可能造成编码与几何不一致。

因此，C02 的 Join 异常、T02-COV-01 的覆盖异常，甚至 WP4 的参考面选择，都可能受到时态问题影响。

必须增加 `TEMPORAL_COMPATIBILITY_GATE`，记录数据观察时间、实体有效期、几何有效期和处理时间。

不知道有效期时应保留 `UNKNOWN`，不能把下载日期当成数据有效日期。

### 5.2 研究区域由参考面并集定义，存在任务简化

你在 WP4 中直接使用参考面并集作为研究区。

这意味着算法已经获得了参考数据的整体覆盖范围，免去了真实生产中寻找外部边界、识别覆盖缺口等任务。

这不必然构成标签泄漏，但属于明显的**参考范围先验**。

建议定义为：

`REFERENCE_SUPPORT_CONDITIONED_TASK`

报告必须说明该实验只研究给定参考范围条件下的内部归属重建，不能外推至开放区域的真实围栏生成。

### 5.3 泄漏守卫没有区分合法监督和非法信息

从参考面内自动采样点位并赋予社区归属，是替代任务的合法输入生成方式。

但参考面不得再用于：

- 模型选择。
- 特征归属计算中未申明的辅助步骤。
- 测试阶段预测后处理。
- 根据测试成绩反复调参。
- 构造仅为测试类别提供的特殊编码。

建议建立 `INFORMATION_FLOW_REGISTER`，记录每个阶段允许读取哪些参考信息，而不只是检查文件路径是否隔离。

### 5.4 基线自身异常没有得到解释

NASUP 在点位密度1至100之间，F1 始终维持在0.116–0.123附近。

这同样值得怀疑。

如果新增带标签点位确实能够提供更多空间信息，至少应该检查为何没有形成预期的密度响应。

可能原因包括：

- 多个新增点位最终被合并成同一社区锚点。
- 新增点位未真正进入计算过程。
- 抽样集中度没有随密度变化。
- 基线只能消费一个代表性锚点。
- 评价或类别映射存在瓶颈。

这些目前都是待验证假设，不是已确认缺陷。

你不能只对表现最差的 GCN 做故障排查，基线也必须通过输入响应正控。

### 5.5 三种子均值不足以支持稳健性主张

当前结果可以用来发现异常，但不能充分证明算法在不同条件下的稳定性。

至少应保存：

| 统计层级 | 所需结果 |
|---|---|
| 种子级 | 每次独立运行的原始指标 |
| 参考面级 | 每个面的 Precision、Recall、F1、IoU |
| 空间分块级 | 区块间性能差异 |
| 配对级 | 同一输入下方法间差值 |
| 全局级 | Macro 与 Micro 结果 |

置信区间也必须考虑空间相关性，不能把6144个相互关联的空间单元简单当成独立样本。

### 5.6 参考面本身不是真值

T02 可能同时存在覆盖缺口、历史偏差和来源不明的问题。

所以自动评价能测量的是对 T02 的重建一致性，而不是对真实社区管辖范围的准确率。

即使未来 F1 达到0.95，也不能据此发布真实社区围栏。

建议整个项目明确区分：

<box border radius="lg" padding={3} gap={2}>
  <row align="center">
    <icon name="check-circle" color="success" size="lg"/>
    <box flex={1} gap=0>
      **参考面重建正确性**
      <caption>可以自动实证。</caption>
    </box>
  </row>
  <divider/>
  <row align="center">
    <icon name="alert-circle" color="warning" size="lg"/>
    <box flex={1} gap=0>
      **跨来源几何一致性**
      <caption>可以测量，但不能等同于真值准确率。</caption>
    </box>
  </row>
  <divider/>
  <row align="center">
    <icon name="lock" color="secondary" size="lg"/>
    <box flex={1} gap=0>
      **真实社区管辖范围准确性**
      <caption>当前证据与约束下不可认证。</caption>
    </box>
  </row>
</box>

不允许人工验证，是项目的有效约束，但不能因此降低对真实准确性声明的证据要求。

### 5.7 缺少历史发布资产撤销传播机制

你已经发现源数据风险，但没有说明风险是否自动传播至所有下游资产。

建议建立以下依赖链：

<svg viewBox="0 0 340 203" width="100%">
  {#each [{x:105,y:8,w:130,t:"T02 原始数据"},{x:105,y:57,w:130,t:"村级几何标准化"},{x:8,y:108,w:100,t:"乡镇聚合面"},{x:120,y:108,w:100,t:"区县聚合面"},{x:232,y:108,w:100,t:"城市聚合面"},{x:73,y:163,w:194,t:"已发布陕西十市围栏"}] as n,i}
    <rect x={n.x} y={n.y} width={n.w} height="32" rx="5" stroke="#dc2626" fill="#dc2626" fillOpacity={i===0?.15:.045}/>
    <text x={n.x+n.w/2} y={n.y+20} fontSize="11" textAnchor="middle" fill="currentColor">{n.t}</text>
  {/each}
  <path d="M170 40 V57 M170 89 V98 H58 V108 M170 98 V108 M170 98 H282 V108 M58 140 V150 H170 V163 M170 140 V163 M282 140 V150 H170" fill="none" stroke="#dc2626" strokeWidth="1.3"/>
</svg>

源数据权利或覆盖门禁变为 HOLD 时，下游资产自动进入重新审核状态。

不能只在研究报告中记录问题，而让发布系统继续将历史版本显示为 PASS。

### 5.8 行政区划实体存在，不等于存在可认证的面

这是整个五级围栏工程最根本的本体问题。

D03 有实体，不代表对应实体一定有公开、完整、授权明确且准确的几何。

因此，全国五级行政区划名录覆盖率与全国五级行政区划围栏覆盖率必须彻底分开。

每个行政实体应具有独立几何状态：

| 状态 | 含义 |
|---|---|
| `NO_GEOMETRY` | 尚无几何 |
| `PROXY` | 代理影响区或推断面 |
| `REFERENCE_UNVERIFIED` | 有参考几何，真实性未认证 |
| `CROSS_SOURCE_CONSISTENT` | 通过跨源一致性检查 |
| `AUTHORITATIVE` | 具有可核实的权威来源证据 |

许可、时态、几何质量、发布状态则作为独立字段，不应塞进这个枚举。

全国工程可以拥有完整的实体目录，同时仅拥有部分可发布几何。**允许留空，是数据诚实性的一部分。**

---

## 六、对 WP0–WP7 的重新验收

以下是我的独立方法论裁决，不代表对实际代码执行结果的认证。

| WP | 执行方报告 | 本轮裁决 | 主要原因 |
|---|---|---|---|
| WP0 | 完成 | CONDITIONAL PASS | 需建立历史资产风险传播 |
| WP1 | 完成 | REOPEN | 层级、编码、数据年代未解决 |
| WP2 | 完成 | CONDITIONAL PASS | 限定已调查来源，统计口径待对账 |
| WP3 | 完成 | REOPEN | 实现等价性不足 |
| WP4 | 完成 | CONDITIONAL PASS | 参考范围先验与信息流需声明 |
| WP5 | 完成 | HOLD | 模型有效性及基线响应异常 |
| WP6 | 完成 | HOLD | 上界误称、消融归因不足 |
| WP7 | 完成 | REVISION REQUIRED | 研究结论需收缩 |
| G0 | 完成 | HOLD | 审计完成不等于许可及数据质量通过 |

我建议不要再将 WP 的产物完成状态与验收状态合并。

后续统一使用：

```yaml
execution_status: COMPLETED
evidence_status: REPORTED
methodology_status: CONDITIONAL_PASS
release_status: HOLD
```

这样既承认工程执行成果，又不会提前授予尚未获得证据的质量认证。

---

## 七、第三轮最小工作包

不建议再启动一轮大规模研究。下一轮只解决足以改变当前裁决的问题。

| 编号 | 任务 | 验收产物 |
|---|---|---|
| R03-01 | 宁乡覆盖异常根因定位 | 根因报告及逐阶段面积账本 |
| R03-02 | 陕西十市自动覆盖排查 | 十市质量矩阵及影响范围 |
| R03-03 | 行政实体、层级、编码、时态契约 | Schema v2＋迁移映射 |
| R03-04 | T02 权利与下游风险传播 | 资产依赖图＋发布状态清单 |
| R03-05 | GCN 和 NASUP 基础有效性正控 | 合成任务、过拟合及输入响应结果 |
| R03-06 | 研究报告及评价术语修正 | 主张—证据对照表 |

禁止在第三轮未经上述门禁放行就开展全国几何重建、大规模超参数搜索或继续发布 T02 派生围栏。

## 八、最终裁决

```yaml
review_round: R02

research_repositioning: ACCEPTED
input_feasibility_study: CONDITIONAL_PASS

reference_reconstruction_task: CONDITIONAL_PASS
algorithm_comparison_validity: HOLD
strict_cbgcn_replication: NOT_CLAIMED
centroid_oracle_upper_bound: REVOKED
semantic_zero_gain_claim: REJECTED

national_geometry_completeness: NOT_ESTABLISHED
T02_absolute_crs_certification: NOT_ESTABLISHED
T02_redistribution: HOLD
T02_internal_research_rights: UNRESOLVED

historical_shaanxi_releases: UNDER_REVIEW
new_production_release: HOLD

next_round:
  mode: TARGETED_REMEDIATION
  expand_experiment_matrix: false
  priority: ASSET_INTEGRITY_AND_TASK_VALIDITY
```

**最后，我认为这轮研究最有价值的成果，恰恰不是任何一个算法的 F1。**

而是你开始发现，全国五级行政区划围栏不是一个简单的 GIS 数据加工工程，而是一个涉及实体身份、时态、空间表达、来源权利、证据质量和发布治理的地理知识资产工程。

这也是下一阶段最值得沉淀的方法论：实体、几何、证据和使用权相互关联，但彼此不能替代。

当前没有必要继续证明 CB-GCN 不行。真正应该优先证明的是：**你的围栏资产为什么可信、在哪些条件下可信，以及发现证据失效之后，系统能否自动停止使用它。**