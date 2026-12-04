# CB-GCN 论文独立复核与方法论裁决

**总体裁决：现有研究不构成 CB-GCN 的独立实现，但不应因此废弃整个实验。应该撤销其「社区管辖范围推断」的方法声明，将其重新定位为 CB-GCN 在纯公开数据条件下的输入可行性研究，以及低信息条件下的空间代理分区基线实验。**

对照论文《众源地理数据驱动的社区管辖范围生成》（郑聪等，2024，《地球信息科学学报》26(10): 2407–2418，DOI: 10.12082/dqxxkx.2024.240302），我认为你的五项自疑基本抓住了核心问题，但仍有几个更深层的方法论问题需要纠正。

其中最重要的一个是：**论文并不要求每个社区都有人工绘制的真值面才能训练模型。缺少人工真值面与缺少带社区归属标签的关联点位，是两种完全不同的研究障碍。** 前者限制模型评价，后者才直接限制原方法的训练和推断。这一点可以从原文 §2.3 的损失函数式（10）得到确认。<FileCite ref="turn0file0" line_range_start={355} line_range_end={366}/>

<card gap={3}>
  <title size="lg">研究裁决总表</title>
  <row align="center">
    <box flex={1}>CB-GCN 严格复现</box>
    <badge color="danger">永久关闭</badge>
  </row>
  <divider/>
  <row align="center">
    <box flex={1}>现有方法等价性</box>
    <badge color="danger">FAIL</badge>
  </row>
  <divider/>
  <row align="center">
    <box flex={1}>公开数据输入可行性研究</box>
    <badge color="success">保留</badge>
  </row>
  <divider/>
  <row align="center">
    <box flex={1}>最近锚空间代理分区实验</box>
    <badge color="warning">降级定位</badge>
  </row>
  <divider/>
  <row align="center">
    <box flex={1}>ALTERNATIVE-DATA 方法实验</box>
    <badge color="success">允许推进</badge>
  </row>
  <divider/>
  <row align="center">
    <box flex={1}>真实社区围栏发布</box>
    <badge color="danger">HOLD</badge>
  </row>
</card>

## A. 你的方法是否构成 CB-GCN 的独立实现？

**不构成。不是简化程度的问题，而是输入信息、基本空间单元、推断机制和验证目标均发生了改变。**

### A1. 两种方法的本质区别

<card gap={3}>
  <svg viewBox="0 0 340 376" width="100%">
    <rect x="5" y="4" width="158" height="35" rx="6" fill="#28745b" fillOpacity=".13"/>
    <rect x="177" y="4" width="158" height="35" rx="6" fill="#b77924" fillOpacity=".13"/>
    <g fontSize="12" fontWeight="bold" fill="currentColor" textAnchor="middle"><text x="84" y="26">论文 CB-GCN</text><text x="256" y="26">当前长沙方法</text></g>
    {#each [52,118,184,250,316] as y,i}
      <rect x="5" y={y} width="158" height="48" rx="5" fill="#28745b" fillOpacity=".055" stroke="#28745b" strokeOpacity=".45"/>
      <rect x="177" y={y} width="158" height="48" rx="5" fill="#b77924" fillOpacity=".055" stroke="#b77924" strokeOpacity=".45"/>
      {#if i<4}
        <path d={`M84 ${y+48} v15 m-4 -5 l4 5 4 -5 M256 ${y+48} v15 m-4 -5 l4 5 4 -5`} fill="none" stroke="currentColor" opacity=".45"/>
      {/if}
    {/each}
    <g fontSize="11" fill="currentColor" textAnchor="middle">
      <text x="84" y="70">带社区标签的关联点</text><text x="84" y="86" opacity=".65">已知归属信息</text>
      <text x="256" y="70">OSM 地名锚点</text><text x="256" y="86" opacity=".65">名称匹配假设</text>
      <text x="84" y="136">路网 + 楼栋空间切分</text><text x="84" y="152" opacity=".65">细粒度自适应单元</text>
      <text x="256" y="136">T02 既有村级面</text><text x="256" y="152" opacity=".65">粗粒度固定单元</text>
      <text x="84" y="202">AOI / 路网 / 邻接图</text><text x="84" y="218" opacity=".65">多维空间语义</text>
      <text x="256" y="202">质心到锚点的距离</text><text x="256" y="218" opacity=".65">单一空间度量</text>
      <text x="84" y="268">GCN 学习与标签传播</text><text x="84" y="284" opacity=".65">数据驱动归属推断</text>
      <text x="256" y="268">最近邻硬分配</text><text x="256" y="284" opacity=".65">确定性几何规则</text>
      <text x="84" y="334" fontWeight="bold">社区管辖范围估计</text><text x="84" y="350" opacity=".65">基准社区面评价</text>
      <text x="256" y="334" fontWeight="bold">锚点代理影响区</text><text x="256" y="350" opacity=".65">几何与扰动评价</text>
    </g>
  </svg>
  <caption>对照论文图 2（印刷页 2411）和图 3（印刷页 2413）。两种方法仅在空间单元归属后进行几何聚合这一末端操作上具有共同点。</caption>
</card>

| 比较维度 | CB-GCN | 你的方法 | 等价性 |
|---|---|---|---|
| 研究对象 | 基层治理社区 | 地名锚点代理区域 | 不等价 |
| 归属先验 | 已标记社区归属的空间点 | 名称匹配的地名点 | 不等价 |
| 空间单元 | 楼栋级自适应单元 | 村面及街道聚合面 | 不等价 |
| 空间语义 | AOI、多级路网、距离 | 距离 | 不等价 |
| 关系图 | 多类空间关系边 | 无 | 缺失 |
| 推断模型 | 可训练 GCN | 最近邻规则 | 不等价 |
| 面生成 | 同归属单元并集 | 同锚单元并集 | 局部等价 |
| 评价 | 对应基准社区面 | 覆盖与扰动稳定性 | 不等价 |

论文 §2.1.1 对社区、社区关联点位及管辖范围推断均有明确的形式化定义；§2.2–2.3 则明确规定了空间语义建模和基于图卷积的节点归属判断。不能仅因为最终都生成了多边形，就认为两者实现了同一个算法。<FileCite ref="turn0file0" line_range_start={141} line_range_end={164}/><FileCite ref="turn0file0" line_range_start={247} line_range_end={318}/>

### A2. 建议正式命名

整个研究项目建议命名为：

**《纯公开数据条件下社区管辖范围推断的输入可行性与适用边界研究》**

英文：*Feasibility and Applicability Limits of Community Boundary Inference Using Open Data*

当前 S2 算法单独命名为：

**基于既有空间单元的最近锚代理分区**（Nearest-Anchor Spatial Unit Partitioning，NASUP）。

严格来说，你的算法甚至不是标准的连续 Voronoi 多边形生成。它是以既有多边形质心为代表点进行最近邻分类，然后聚合原始多边形，因此属于离散空间单元上的 Voronoi-like 分配。

可以将它作为未来 CB-GCN 对标实验的额外基线，但不能称为 CB-GCN 独立实现，也不能称为论文原有基线——论文的五种基线中没有这一算法。

## B. 五项自疑逐条裁决

### B1. 最近锚分配与 CB-GCN 是两个不同的问题

**成立。这是当前研究最根本的问题。**

论文 §2.1.1 的定义 2 明确规定，社区关联点位是具有所属社区标签的空间点位：

\[
p_c=((lng,lat),c)
\]

这里的 \(c\) 是输入信息，而不是需要通过最近距离猜测出来的信息。

论文所解决的是：已知部分位置属于某个社区，如何利用城市空间语义推断其他位置的社区归属。

你所解决的是：已知一些可能代表社区的地名点，如何把周围空间分配给这些地名点。

前者是带有标签先验的空间分类问题，后者是地理空间代理分区问题。

更加值得注意的是，论文 §2.1.2 已经明确讨论了直接利用节点自身特征判断社区归属的局限性，并以此作为引入空间关系图的理由。你的方法甚至还没有达到论文所讨论的这种简单分类方法所具备的输入信息条件。<FileCite ref="turn0file0" line_range_start={150} line_range_end={164}/><FileCite ref="turn0file0" line_range_start={177} line_range_end={205}/>

### B2. OSM 锚点与社区居委会存在语义错配

**成立，但不意味着所有公开 POI 都不能成为有效关联点位。**

这里有一个非常重要、且对下一步研究有价值的原文细节：

论文 §2.1.1 明确把社区居委会列为典型的社区关联点位。<FileCite ref="turn0file0" line_range_start={150} line_range_end={164}/>

因此，需要区分以下实体：

| 实体 | 能否作为社区关联点位 |
|---|---|
| 具有明确社区归属的楼栋 | 可以 |
| 明确对应某社区的居委会 | 可以作为关联点候选 |
| 具有明确社区归属描述的公共设施 | 可以作为弱标签候选 |
| OSM quarter | 不能直接认定 |
| OSM neighbourhood | 不能直接认定 |
| 同名住宅小区 | 不能直接认定 |
| 街道办事处 | 不应直接认定为社区关联点 |

你的 S3 名称匹配，实际上只建立了名称相似关系，没有建立行政实体身份关系，更没有可靠地建立空间管辖关系。

这三个关系必须分开建模：

<box border radius="lg" padding={3} gap={2}>
  <row justify="center">
    <box background="surface-secondary" radius="md" padding={3} width="85%" align="center">
      **名称匹配**

      <caption>两个名称是否相似？</caption>
    </box>
  </row>
  <row justify="center"><icon name="arrow-down" color="secondary"/> <caption>需要额外证据</caption></row>
  <row justify="center">
    <box background="surface-secondary" radius="md" padding={3} width="85%" align="center">
      **实体身份确认**

      <caption>两个记录是否指同一个社区？</caption>
    </box>
  </row>
  <row justify="center"><icon name="arrow-down" color="secondary"/> <caption>需要额外证据</caption></row>
  <row justify="center">
    <box background="surface" border radius="md" padding={3} width="85%" align="center">
      **空间归属确认**

      <caption>该地理位置是否属于该社区管辖？</caption>
    </box>
  </row>
</box>

你的 110 个匹配只能暂时称为名称关联候选，不能直接称为 110 个已确认社区关联点位。

此外，「差距是纯供给缺口，不是名称语义问题」这个结论也需要撤回。现有数据可以说明供给不足是明显的数量瓶颈，但不能排除名称匹配的假阳性、同名异实体及空间归属错误。

### B3. Leave-anchor-out 是否是不可能失败的数字？

**部分成立。该实验具有信息量，但信息量与社区范围正确性无关。**

在固定距离度量、固定单元质心、固定候选锚集合规则的条件下，你的最近邻模型为：

\[
f(v)=\arg\min_{a\in A}d(v,a)
\]

移除锚点 \(a_k\) 后，原本未分配给该锚点的单元，其最优锚点原则上不会改变（假定并列距离的处理规则一致）。

所以 outside ripple 为零，是算法的结构性性质，不是实验证明了算法稳定。

但其他指标并非毫无价值：

| 指标 | 实际测量对象 | 裁决 |
|---|---|---|
| outside ripple | 最近邻算法实现是否正确 | 保留为单元测试 |
| \(n_i\) | 锚点承担的单元数量 | 保留 |
| 空锚数量 | 锚点与既有单元分辨率的适配程度 | 保留 |
| 碎片数量 | 分区结果的几何连续性 | 保留 |
| 重吸附距离 | 移除锚点后的替代锚距离 | 保留 |
| 归属变动面积 | 单锚失效造成的空间影响 | 建议新增 |
| 社区边界准确率 | 当前实验无法测量 | 禁止推导 |

你的实验有价值的地方，是发现长沙的锚点代理分区对数据缺失具有较大的敏感性。

<box gap={3}>
  <title>单锚移除后的重分配距离对照</title>
  <caption>按你提供的实测摘要，单位：km</caption>
  <text weight="medium" size="sm">各 cell 重吸附距离中位数的均值</text>
  <row align="center">
    <text size="sm" color="secondary">长沙</text>
    <box flex={1}><box background="#c18443" height={19} width="100%" radius="sm"/></box>
    <text weight="medium" tabularNums={true}>4.9</text>
  </row>
  <row align="center">
    <text size="sm" color="secondary">东城</text>
    <box flex={1}><box background="#648baf" height={19} width="8.12%" radius="sm"/></box>
    <text weight="medium" tabularNums={true}>0.398</text>
  </row>
  <divider/>
  <text weight="medium" size="sm">单空间单元最大重吸附距离</text>
  <row align="center">
    <text size="sm" color="secondary">长沙</text>
    <box flex={1}><box background="#c18443" height={19} width="100%" radius="sm"/></box>
    <text weight="medium" tabularNums={true}>70.3</text>
  </row>
  <row align="center">
    <text size="sm" color="secondary">东城</text>
    <box flex={1}><box background="#648baf" height={19} width="1.72%" radius="sm"/></box>
    <text weight="medium" tabularNums={true}>1.212</text>
  </row>
  <caption>以上差异反映代理分区的扰动风险，但也受到城市面积、城乡结构、空间单元粒度及锚点分布的共同影响。</caption>
</box>

建议正式改名为 **锚点缺失扰动实验（Anchor Dropout Sensitivity Test）**。

还应将单锚移除与随机多锚移除、空间聚集型缺失、坐标扰动区分开来。这样才能进一步测量数据缺失机制，而不仅是验证最近邻的数学性质。

### B4. 「社区候选范围」是否应该存在？

**成立。当前产物不具有足够证据使用这一名称。**

这是空间分辨率问题，也是信息不可辨识问题。

假设一个 T02 单元实际代表整个街道直属区域，而该街道下辖十个社区。那么无论其中存在多少个社区锚点，只要你仍然把整个 T02 面视为不可拆分的基本单元，最终最多只能把这个面整体分配给其中一个锚点。

算法不可能从这一空间单元中恢复十个社区的内部边界。

<card gap={2}>
  <svg viewBox="0 0 340 212" width="100%">
    <text x="80" y="17" fill="currentColor" textAnchor="middle" fontSize="11" fontWeight="bold">真实内部划分（示意）</text>
    <text x="258" y="17" fill="currentColor" textAnchor="middle" fontSize="11" fontWeight="bold">当前 S2 可表达的结果</text>
    <rect x="8" y="31" width="145" height="145" rx="2" fill="#90b5cd" stroke="#666"/>
    <path d="M8 31 H81 V84 H8Z" fill="#dfbd84" stroke="white"/>
    <path d="M81 31 H153 V105 H111 V84 H81Z" fill="#9abf9e" stroke="white"/>
    <path d="M8 84 H60 V176 H8Z" fill="#c4aed8" stroke="white"/>
    <path d="M60 84 H111 V132 H153 V176 H60Z" fill="#e5a8a0" stroke="white"/>
    <path d="M111 105 H153 V132 H111Z" fill="#e1d88f" stroke="white"/>
    {#each [[37,54],[108,56],[31,120],[88,145],[129,118],[87,100]] as p}
      <circle cx={p[0]} cy={p[1]} r="3.5" fill="#333" stroke="white"/>
    {/each}
    <path d="M158 102 H181 M175 97 L181 102 L175 107" fill="none" stroke="currentColor" strokeWidth="1.5"/>
    <rect x="188" y="31" width="145" height="145" rx="2" fill="#e5a8a0" stroke="#666"/>
    {#each [[217,54],[288,56],[211,120],[268,145],[309,118],[267,100]] as p,i}
      <circle cx={p[0]} cy={p[1]} r={i===5?5:3} fill={i===5?"#a13737":"#777"} stroke="white" opacity={i===5?1:.5}/>
    {/each}
    <path d="M255 103 h11 M260.5 97.5 v11" stroke="#333" strokeWidth="1.2"/>
    <g fill="currentColor" fontSize="10" textAnchor="middle">
      <text x="80" y="192">一个聚合面包含多个社区</text>
      <text x="260" y="192">一个聚合面只能分给一个锚</text>
      <text x="170" y="208" opacity=".65">基本单元粒度决定了可恢复的边界上限</text>
    </g>
  </svg>
</card>

论文为什么采用楼栋级的自适应切分？正是为了避免空间单元过粗导致社区边界不可恢复。论文图 9 更专门展示了单个 AOI 被多个社区分割的复杂情形。<FileCite ref="turn0file0" line_range_start={229} line_range_end={239}/><FileCite ref="turn0file0" line_range_start={527} line_range_end={542}/>

因此，当前几何产物可以存在，但应该作为研究图层，名称修改为：

**Anchor Influence Region——锚点代理影响区。**

不进入正式 L5 社区围栏表，不向下游业务提供真实社区归属判定。

### B5. 没有人工真值、没有社区配对先验，是否应该完全放弃对标？

**部分成立。应该放弃当前的社区管辖范围推断声明，但不应该放弃论文对标研究。**

需要区分四个层次：

| 层次 | 能否开展 |
|---|---|
| 原始数据与原始结果严格复现 | 不可开展 |
| 空间建模及算法组件复现 | 可以开展 |
| 替代数据上的机制实验 | 可以开展 |
| 真实社区管辖范围准确性验证 | 当前不可开展 |

论文最后一节明确承认，模型受到关联点位来源和精度的限制。<FileCite ref="turn0file0" line_range_start={549} line_range_end={567}/>

你的长沙实验，其实可以成为针对论文这一局限性的独立研究。但必须将研究问题定义为：

**当真实关联点位不可获得时，纯公开数据能够提供多少有效的替代输入，以及这些输入缺失会如何限制算法的可用性？**

这比在缺少前提条件的情况下强行生成社区面，更符合科学研究的逻辑。

## C. 当前实验产物的保留、改名与撤销

### C1. 资产处置清单

| 当前产物 | 处置 | 正式定位 |
|---|---|---|
| S0 五级围栏底座 | 保留、整改 | 多源行政区划几何底座 |
| S1 OSM 锚点层 | 保留 | 公开地名点供给画像 |
| S3 名称匹配 | 保留、改名 | 社区实体关联候选 |
| S2 社区候选范围 | 降级 | 锚点代理影响区 |
| S4 leave-anchor-out | 保留、改名 | 锚点缺失扰动实验 |
| outside ripple | 降级 | 算法正确性单元测试 |
| 锚密度门槛 | 保留、改名 | 输入可用性筛选门槛 |
| 岳麓区发布 PASS | 撤销 | 仅输入筛选通过 |
| CB-GCN 独立实现声明 | 撤销 | 方法不等价 |
| 社区范围准确性声明 | 禁止 | 缺乏评价证据 |

这里尤其要强调：**岳麓区通过了你设计的输入筛选条件，并没有通过社区管辖范围发布条件。**

两者之间不能画等号。

### C2. 长沙实验中最有价值的发现

<card gap={3}>
  <title size="lg">公开地名点的数量供给差异</title>
  <grid columns={2}>
    <grid-item>
      <caption>北京东城 · 名称候选覆盖</caption>
      <title size="2xl" color="#43816b" tabularNums={true}>98.8%</title>
      <caption>166 / 168</caption>
    </grid-item>
    <grid-item>
      <caption>湖南长沙 · 名称候选覆盖</caption>
      <title size="2xl" tabularNums={true}>13.1%</title>
      <caption>110 / 841</caption>
    </grid-item>
  </grid>
  <divider/>
  <title>长沙各区原始锚点数量 / D03 社区数量</title>
  {#each [{n:"岳麓区",v:60.5},{n:"望城区",v:25.8},{n:"浏阳市",v:18.5},{n:"长沙县",v:15.2},{n:"天心区",v:11.5},{n:"开福区",v:9.2},{n:"宁乡市",v:1.4},{n:"雨花区",v:0.6},{n:"芙蓉区",v:0}] as d}
    <row align="center" gap={2}>
      <text size="sm" width="64px">{d.n}</text>
      <box flex={1}>
        <box height={17} radius="sm" background="surface-tertiary">
          <box height={17} radius="sm" background="#648eaa" width={`${d.v}%`}/>
        </box>
      </box>
      <text size="sm" weight="medium" textAlign="end" width="48px" tabularNums={true}>{d.v.toFixed(1)}%</text>
    </row>
  {/each}
  <caption>依据送审数据计算。原始锚点数量比不是经过身份确认的社区覆盖率。</caption>
</card>

这个结果揭示的是众源地理数据的空间异质性：

- 同一种公开数据源，在不同城市的供给水平可能存在巨大差异。
- 即使在同一个城市内部，数据供给也高度不均衡。
- 在数据稀疏区域，强制全覆盖的算法可能产生面积很大、但证据很少的结果。
- 全国统一的空间处理流程，不意味着全国具有统一的数据质量。

这与论文引言中指出的众源数据名称不准确、采样时空分布不均衡等局限性具有直接关联。你的实验可以量化这种风险。<FileCite ref="turn0file0" line_range_start={114} line_range_end={129}/>

但东城区和整个长沙市的面积、城乡结构、行政实体构成差异很大，因此暂时不能将两者之间的差异全部归因于 OSM 数据维护水平。后续应该增加中心城区对中心城区的分层比较。

### C3. 额外发现的八项问题

除了你主动提出的五项自疑，我认为下面八项必须补查。

| 编号 | 问题 | 严重程度 |
|---|---|---|
| C01 | 零锚点区与近乎全市覆盖之间存在口径冲突 | 高 |
| C02 | 所谓五级围栏尚未形成完整五级层级 | 高 |
| C03 | 行政村与社区可能发生实体类别混淆 | 高 |
| C04 | 面积覆盖率被误解为实体覆盖率 | 高 |
| C05 | 使用经纬度直接计算欧氏距离 | 中高 |
| C06 | 单元统计对城乡空间粒度敏感 | 中高 |
| C07 | 锚点计数与唯一社区计数未明确区分 | 高 |
| C08 | 门槛缺乏独立校准依据 | 高 |

**C01：芙蓉区零锚点，为什么还能生成接近全市面积的结果？**

芙蓉区有 25 个空间单元，但没有任何锚点。如果 S2 限制在区内分配，这些单元应该保持未分配。如果 S2 使用全市最近锚，则可能发生跨区吸附。

需要对账：

- S2 与 S4 是否允许跨区分配；
- S5 门槛是否使用了不同的区内锚点集合；
- 未分配面积、跨区分配面积分别是多少；
- 删除某区唯一锚点后，是拒绝分配还是跨区重分配。

这是现有实验中最需要优先排查的一项。仅凭摘要无法判断属于实现错误还是统计口径不同。

**C02：S0 还不能称为完整的五级围栏。**

按照你提供的 S0 清单，目前具有几何的是长沙市、9 个区县市、1,229 个 T02 空间单元。

如果统一采用省→市→县→乡镇→村/社区的层级，长沙应当属于 L2，而非 L1；同时 L4 的乡镇街道几何仍需核验。

D03 提供完整的行政实体名录，不等于各层级都已有完整且可信的几何。

**C03：不应直接把行政村面分配给社区。**

D03 有 841 个社区和 810 个行政村，两者都是 L5 实体。

尤其在浏阳、宁乡等农村面积较大的区域，使用少量社区锚点吸附大量行政村面，可能从任务定义上就是错误的，而不仅是距离过远。

这也可能是你观察到数十公里吸附距离的原因之一。

**C04：99.97% 面积覆盖与社区覆盖是两回事。**

一个巨大的聚合面就可以覆盖整个街道，但不能代表该街道内每个社区都已获取有效边界。

应分别统计几何覆盖率、唯一行政实体覆盖率、身份关联覆盖率以及具备独立证据的边界覆盖率。

**C05：距离和面积应使用适当的度量坐标体系。**

长沙纬度下，经度一度与纬度一度对应的地面距离并不相等。直接在经纬度坐标上计算欧氏距离，不仅影响距离数值，还可能改变最近锚选择。

应使用适当的本地投影坐标或测地距离；面积使用平方米或平方公里，而不是 deg²。修复后需要重新运行 S2 和 S4。

**C06：n_i 与覆盖率存在分母问题。**

你给出的 8.25 实际上与 1,229 / 149 相符，即包含空锚的平均单元数。如果只计算 109 个非空锚，且全部单元均已分配，则均值约为 11.28。

此外，一个街道聚合面和一个小行政村面在数量统计中权重相同，却可能具有完全不同的面积和建筑数量。

建议同时报告单元加权、面积加权和楼栋加权结果。

**C07：110 个匹配不一定代表 110 个唯一社区。**

一个社区可能有多个锚点，一个锚点也可能匹配多个同名社区。应输出唯一 D03 ID 数、唯一 OSM ID 数、一对多、多对一及未消歧数量。

还有一个需要谨慎处理的外部证据：OSM 中国地区制图指南确实建议部分社区使用 `place=quarter`。因此，你选择这个标签并非完全没有依据；但 OSM 通用定义并不要求 quarter 一定是行政实体，仍需逐实体自动建立身份关联，不能把标签视为归属证明。<Cite refs={["turn947440search1","turn947440search6","turn947440search15"]}/>

**C08：20%、3 km、70% 是工程假设，不是科学验证过的发布阈值。**

目前这些阈值可以充当输入风险筛选规则，但没有证据证明满足它们的区域具有可信的社区范围生成质量。

而且，你所做的 3/5/10 km 敏感性实验只改变了距离门槛，供给门槛仍保持不变。最终 PASS/FAIL 不变，可能只是因为条件 A 已经排除了多数地区。

建议分别报告两个门槛的独立通过率及联合通过率，避免把门槛结果不变解释为整体稳健性。

## D. 在硬约束下，如何形成真正有效的论文对标？

我不建议继续优化现有最近锚算法，也不建议现在就直接编写 GCN。

应该把后续研究拆成三个相互独立、证据等级不同的实验。这样既能够对标论文，又不需要突破你的任何硬约束。

<box border radius="lg" padding={3} gap={2}>
  <title>ALTERNATIVE-DATA 研究路线</title>
  <box background="surface-secondary" radius="md" padding={3}>
    <caption>实验一 · 真实公开数据</caption>
    **社区关联点位供给研究**

    测量能否构建符合论文定义的输入。
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box background="surface-secondary" radius="md" padding={3}>
    <caption>实验二 · 替代数据</caption>
    **CB-GCN 算法机制验证**

    在已知参考面的替代任务上检验算法。
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box background="surface-secondary" radius="md" padding={3}>
    <caption>实验三 · 真实城市弱标签</caption>
    **社区归属预测的自动评价**

    用独立留出的关联点位评价归属预测能力。
  </box>
  <divider/>
  <row align="center">
    <icon name="shield-check" color="secondary" size="xl"/>
    <box flex={1}>
      **研究结论与生产发布隔离**
      <caption>三个实验均不自动授予真实 L5 社区围栏发布资格。</caption>
    </box>
  </row>
</box>

### D1. 实验一：重建社区关联点位供给

这是最应该优先完成的工作。

论文的 Definition 2 已经给出了居委会这一合法的研究入口。你的数据搜索范围不应仅限于 OSM 的 `quarter` 和 `neighbourhood`。

应当对现有公开下载数据进行一次完整的实体类型盘点。

| 数据类型 | 可能提供的信息 | 证据等级 |
|---|---|---|
| D03 官方区划名录 | 社区身份及行政层级 | 身份参考 |
| OSM 居委会、社区服务中心 | 社区关联位置 | 弱标签候选 |
| OSM quarter | 社区或街区地名位置 | 待消歧候选 |
| OSM neighbourhood | 居住地名位置 | 待消歧候选 |
| 具有明确社区名称的公开地址 | 社区与位置关联 | 弱标签候选 |
| 公开社区管辖楼栋名录 | 楼栋与社区归属关系 | 较强参考候选 |
| 公开四至描述 | 边界约束 | 辅助参考 |
| T02 行政村面 | 村级几何及替代实验参考 | 第三方参考 |

后面三类数据是否具有可用、可下载、可再利用的来源，尚未实证，不应预先认定能够获取。

建议在本体层明确以下关系，禁止混用：

<svg viewBox="0 0 340 232" width="100%">
  <rect x="100" y="8" width="140" height="42" rx="6" fill="#658dad" fillOpacity=".16" stroke="#658dad"/>
  <text x="170" y="25" fontSize="12" fontWeight="bold" textAnchor="middle" fill="currentColor">Community</text>
  <text x="170" y="40" fontSize="10" textAnchor="middle" fill="currentColor">D03 社区实体</text>
  {#each [{x:7,t:"地名点",e:"Name match"},{x:121,t:"居委会",e:"Associated with"},{x:235,t:"楼栋 / 设施",e:"Within jurisdiction"}] as d,i}
    <rect x={d.x} y="112" width="98" height="48" rx="5" stroke="currentColor" strokeOpacity=".35" fill="currentColor" fillOpacity=".035"/>
    <text x={d.x+49} y="132" fontSize="12" fontWeight="bold" textAnchor="middle" fill="currentColor">{d.t}</text>
    <text x={d.x+49} y="148" fontSize="9" textAnchor="middle" fill="currentColor">{d.e}</text>
    <path d={`M${d.x+49} 112 V85 H${110+i*60} V50`} stroke="currentColor" strokeOpacity=".5" fill="none" strokeDasharray={i===0?"4 3":"none"}/>
    <path d={`M${106+i*60} 56 L${110+i*60} 50 L${114+i*60} 56`} stroke="currentColor" strokeOpacity=".5" fill="none"/>
  {/each}
  <rect x="18" y="183" width="304" height="41" rx="5" fill="currentColor" fillOpacity=".045"/>
  <text x="170" y="200" textAnchor="middle" fontSize="11" fill="currentColor">每条关系记录来源、时间、匹配规则</text>
  <text x="170" y="215" textAnchor="middle" fontSize="10" fill="currentColor">证据等级 / 歧义状态 / 可用权限</text>
</svg>

最重要的变化是，不再统计每个社区有没有一个锚，而是统计每个社区拥有多少个不同位置、不同类型的有效关联点候选。

论文的 18,877 个关联点对应 180 个社区，平均每个社区约 105 个关联点。你的长沙实验，即使暂时假定全部 149 个锚都有效，平均每个社区也只有约 0.18 个锚。

这两个平均值不是严格同口径的质量指标，但足以说明原论文与当前数据条件之间的信息供给差距。

建议新增以下评价维度：

| 指标 | 研究意义 |
|---|---|
| 零关联点社区比例 | 完全缺乏标签输入的实体规模 |
| 单关联点社区比例 | 无法开展社区内部留点验证的比例 |
| 多关联点社区比例 | 可进行空间归属预测实验的规模 |
| 关联点空间离散程度 | 是否集中于单一办公地点 |
| 有效点位所在楼栋单元比例 | 论文空间单元的标签稀疏度 |
| 名称关联歧义率 | 实体识别风险 |
| 不同来源的空间一致性 | 弱标签的交叉支持程度 |

这一部分即使最终发现无法获得足够点位，也是有价值的负面研究结果。

---

### D2. 实验二：用 T02 构造可控的替代任务

**这是我认为最值得执行、最容易在你的约束下建立有效证据的一项实验。**

你没有真实社区面，但已经有第三方行政村面。

可以把问题倒过来：不再假设第三方村面是真实社区面，而是明确使用它作为已知参考几何，开展遮蔽边界的重建实验。

<card gap={2}>
  <svg viewBox="0 0 340 315" width="100%">
    {#each [6,120,234] as x,i}
      <rect x={x} y="32" width="100" height="100" rx="3" fill="#98b6cc" fillOpacity=".18" stroke="currentColor" strokeOpacity=".4"/>
      {#if i!==1}
        <path d={`M${x} 32 H${x+53} V78 H${x+42} V132 H${x} Z`} fill="#91b7a0" fillOpacity=".85"/>
        <path d={`M${x+53} 32 H${x+100} V95 H${x+42} V78 H${x+53} Z`} fill="#e4bc83" fillOpacity=".85"/>
        <path d={`M${x+42} 95 H${x+100} V132 H${x+42} Z`} fill="#a6b6d8" fillOpacity=".9"/>
      {/if}
      {#each [[15,15],[35,34],[19,70],[75,12],[82,47],[62,36],[65,83],[81,89]] as p,j}
        {#if i!==2||j%2===0}
          <circle cx={x+p[0]} cy={32+p[1]} r="2.7" fill={j<3?"#397554":j<6?"#ac772d":"#49699c"} stroke="#fff" strokeWidth=".6"/>
        {/if}
      {/each}
      {#if i===1}
        {#each [20,40,60,80] as k}
          <path d={`M${x+k} 32 V132 M${x} ${32+k} H${x+100}`} stroke="currentColor" strokeOpacity=".13"/>
        {/each}
      {/if}
    {/each}
    <g fill="currentColor" fontSize="10" textAnchor="middle">
      <text x="56" y="17" fontWeight="bold">① 参考面</text>
      <text x="170" y="17" fontWeight="bold">② 遮蔽边界</text>
      <text x="284" y="17" fontWeight="bold">③ 重建分区</text>
      <text x="56" y="149">T02 村级面</text>
      <text x="170" y="149">仅保留抽样点</text>
      <text x="284" y="149">预测空间归属</text>
    </g>
    <path d="M107 82 H118 M113 78 L118 82 L113 86 M221 82 H232 M227 78 L232 82 L227 86" stroke="currentColor" fill="none"/>
    <path d="M56 158 V181 H284 V158 M170 181 V195" stroke="currentColor" strokeOpacity=".5" fill="none"/>
    <rect x="70" y="195" width="200" height="49" rx="6" stroke="#668da9" fill="#668da9" fillOpacity=".09"/>
    <text x="170" y="215" fill="currentColor" fontSize="12" textAnchor="middle" fontWeight="bold">自动计算 P / R / F1 / IoU</text>
    <text x="170" y="232" fill="currentColor" fontSize="10" textAnchor="middle">不需要任何新增人工标注</text>
    <rect x="15" y="261" width="310" height="43" rx="5" fill="currentColor" fillOpacity=".045"/>
    <text x="170" y="278" fill="currentColor" textAnchor="middle" fontSize="11">评价的是参考边界重建能力</text>
    <text x="170" y="293" fill="currentColor" textAnchor="middle" fontSize="10" fontWeight="bold">不是真实社区边界准确率</text>
  </svg>
</card>

实验步骤如下：

1. 从 T02 选择具有明确行政村身份、几何有效、非街道聚合单元的参考面。
2. 使用独立的 OSM 楼栋坐标，在参考面内部自动抽样产生带标签关联点。
3. 冻结参考面，将其从模型输入中彻底隔离。
4. 使用 OSM 路网、AOI 和楼栋重新构建论文要求的空间单元。
5. 分别运行论文基线、Plain GCN、CB-GCN 及你的最近锚方法。
6. 使用被遮蔽的 T02 参考面进行全自动面积评价。
7. 在不同点位密度、空间分布、噪声和边界复杂度条件下比较算法表现。

这里可以完整复用论文 §3.1 的 P/R/F1/IoU 数学定义，但指标名称必须注明 `Reference-Reconstruction`，不允许称为真实社区边界准确率。

#### 最关键的实验纪律：防止参考面泄漏

如果使用 T02 面作为空间单元，又用 T02 面生成标签，最后仍用 T02 面评价模型，就形成了循环验证。

因此：

| 用途 | T02 参考面是否允许使用 |
|---|---|
| 自动生成实验标签 | 允许 |
| 最终评价 | 允许 |
| 生成模型的基本空间单元 | 禁止 |
| 构建空间关系图 | 禁止 |
| 模型边界特征 | 禁止 |
| 测试集调参 | 禁止 |

这项实验能够回答一个原论文相关的问题：**在给定稀疏空间关联点的条件下，城市空间语义图是否比纯距离模型更有利于重建已知区域？**

但行政村和城市社区的空间结构可能不同，所以只能称为替代任务机制验证，不能外推为城市社区算法效果。

如果 T02 的来源许可不明确，可以进一步降级为程序化生成参考区域的完全合成实验。合成数据能够验证算法性质，但其现实外部有效性更低。

---

### D3. 实验三：留出真实公开关联点进行预测

如果 D1 成功找到具有明确社区归属、来自不同空间位置的公开点位，就可以开展更接近论文原始任务的评价。

例如某社区具有若干居委会、楼栋和明确社区归属的公共设施位置，可以自动划分为：

<box gap={2}>
  <svg viewBox="0 0 340 132" width="100%">
    <rect x="6" y="6" width="328" height="120" rx="6" fill="currentColor" fillOpacity=".025" stroke="currentColor" strokeOpacity=".2"/>
    <path d="M15 15 H170 L160 58 L180 117 H15Z" fill="#6a9bb7" fillOpacity=".16"/>
    <path d="M170 15 H325 V117 H180 L160 58Z" fill="#79ae8e" fillOpacity=".16"/>
    {#each [[38,33],[75,26],[96,68],[55,94],[120,43],[208,29],[251,46],[278,91],[224,77],[303,28]] as p,i}
      <circle cx={p[0]} cy={p[1]} r="4" fill={i<5?"#4d84a7":"#4c956a"}/>
    {/each}
    {#each [[130,96],[83,59],[194,100],[277,60]] as p,i}
      <circle cx={p[0]} cy={p[1]} r="6" stroke={i<2?"#4d84a7":"#4c956a"} strokeWidth="2" fill="none"/>
    {/each}
    <path d="M170 15 L160 58 L180 117" fill="none" stroke="currentColor" strokeDasharray="4 4" opacity=".6"/>
  </svg>
  <row justify="center" wrap="wrap">
    <row gap={1} align="center"><box size="10px" radius="full" background="#4d84a7"/><caption>输入关联点</caption></row>
    <row gap={1} align="center"><box size="10px" radius="full" border={{size:2,color:"#4c956a"}}/><caption>独立留出评价点</caption></row>
  </row>
  <caption>评价模型能否恢复留出点的已知社区标签，而不是评价整个边界面的准确程度。</caption>
</box>

可以自动计算：

- 点位社区归属 Accuracy、Macro-F1；
- 分社区正确率分布；
- 拒绝预测比例及覆盖率；
- 不同点位密度下的预测表现；
- 空间分块留出后的泛化能力。

这里必须执行空间分块或实体分组留出，避免同一楼栋的重复记录分别进入训练和测试集。

同时，评价点的标签不能由同一个最近邻算法生成，否则评价又会变成算法自我验证。

**点位归属准确率不等于边界面 IoU。** 即使所有留出点都预测正确，点与点之间的真实边界依然可能完全错误。

因此，这项实验可以对标论文的节点归属推断机制，但不能对标表 1 的社区面生成精度。

## E. 论文中可以直接开展的 ALTERNATIVE-DATA 组件

逐节检查原文后，我认为你至少可以恢复以下研究组件。

### E1. 论文组件复现矩阵

| 论文位置 | 组件 | 当前可行性 | 替代方案 |
|---|---|---|---|
| §2.2.1 | H/M/O 多级路网切分 | 可直接实现 | OSM 路网 |
| §2.2.1 | AOI 语义特征 | 可直接实现 | OSM 住宅区等适用 AOI |
| §2.2.1 | 楼栋级空间单元 | 可直接实现 | OSM 楼栋与泰森切分 |
| 式（1） | 关联点标签初始化 | 有条件 | 替代标签或公开弱标签 |
| 式（2）–（6） | 空间关系图 | 有条件 | 构建标签节点与无标签节点 |
| 式（7） | 节点近邻度学习 | 有条件 | 替代数据训练 |
| 式（8） | 加权图卷积 | 有条件 | 替代数据训练 |
| 式（9）–（10） | 分类与交叉熵 | 有条件 | 替代标签训练 |
| 式（11） | 空间单元聚合 | 可直接实现 | 预测归属后合并 |
| §3.1 | 五种对照基线 | 有条件 | 统一替代数据 |
| 式（12）–（15） | 面积评价指标 | 可实现 | 第三方参考面 |
| 图5 | 指标累积分布 CDF | 可实现 | 替代任务评价 |
| 图6–8 | 建筑密度分层评价 | 可实现 | 替代参考区域 |
| 图9 | 单 AOI 多归属实验 | 可实现 | 替代或合成数据 |

可实现不代表已经实现，更不意味着 OSM 在目标城市的楼栋和 AOI 数据必然足够完整。

### E2. 原论文中你漏掉的几个重要技术细节

**第一，Voronoi 本身并不是论文排斥的技术。**

论文 §2.2.2 明确使用楼栋空间坐标构造泰森图。但其用途是建立楼栋空间单元之间的拓扑邻接关系，而不是以社区中心点直接划定社区范围。

这恰好说明了同一种数学工具，在不同的方法结构中可以承担完全不同的职责。

**第二，语义图并不是简单地将同一 AOI 内的全部节点两两连接。**

论文式（2）至（5）将空间节点划分为具有关联点属性的 \(V_p\) 与无关联点属性的 \(V_n\)，共现关系边连接同一语义块面中的这两类节点。

因此，缺少社区关联点不仅影响分类器，还会直接影响图的边构造。<FileCite ref="turn0file0" line_range_start={264} line_range_end={318}/>

**第三，论文没有将 AOI 和路网类别直接当作社区归属标签。**

AOI、路网和距离信息主要用于学习空间近邻度和消息传播权重。真正被聚合的核心信息是节点关联点位特征。

这意味着即使你的 OSM 路网和楼栋数据很完整，也无法自动替代缺失的社区归属信息。

**第四，论文的分类层还保留了初始关联点特征。**

§2.3 将初始特征与多层卷积后的特征拼接，再进行节点分类。这个细节不能在独立实现中随意省略。<FileCite ref="turn0file0" line_range_start={330} line_range_end={365}/>

**第五，原论文的训练和评价协议本身仍有未充分披露的部分。**

例如关联点为空时均匀初始化，但训练损失具体是否只在有标签节点上计算；30 个训练社区与 150 个测试社区的类别空间如何适配；后处理的具体规则、参数及评价指标的汇总方式，都没有达到可以毫无歧义地重建全部实验的程度。

因此，将来即使实现了完整网络，也应记录所有自行补充的设计决定，称为基于论文描述的独立算法实现，而不是严格复现。

### E3. 原论文的五种基线值得全部保留

论文第 2414 页表 1 的结果如下。<FileCite ref="turn0file0" line_range_start={436} line_range_end={455}/>

<box gap={3}>
  <title>原论文结果：社区面 IoU</title>
  {#each [{n:"CB-GCN",v:.728},{n:"Plain GCN",v:.636},{n:"核密度分析",v:.498},{n:"AOI 投票",v:.493},{n:"DBSCAN 凸包",v:.438},{n:"G-RoI",v:.154}] as d}
    <row align="center" gap={2}>
      <text size="sm" width="98px">{d.n}</text>
      <box flex={1}><box background={d.n==="CB-GCN"?"#42846e":"#91a9bb"} height={21} width={`${d.v*100}%`} radius="sm"/></box>
      <text size="sm" weight="medium" width="45px" textAlign="end" tabularNums={true}>{d.v.toFixed(3)}</text>
    </row>
  {/each}
  <caption>仅展示论文原始西城区实验数据，不是长沙实验结果或替代数据实验结果。</caption>
</box>

原论文参数也可以作为初始参考：DBSCAN 聚类核心点数量为 3、距离 100 m；核密度分析半径 100 m；CB-GCN 为三层网络，学习率 0.005、权重衰减 0.0005、训练 500 轮。<FileCite ref="turn0file0" line_range_start={373} line_range_end={434}/>

不过，替代任务的空间尺度与西城区不同，不能直接假定这些参数最优。应在训练或开发数据上选择参数后冻结。

### E4. 最值得复现的是论文图 9，而不仅是表 1

论文图 9 展示了同一个 AOI 内存在多个社区时，CB-GCN 如何避免简单地把整个 AOI 分配给同一个社区。

这恰好与长沙 T02 街道级聚合面的困境对应。

建议设计四类自动实验场景：

<grid columns={2} gap={3}>
  <grid-item>
    <box border radius="md" padding={2} gap={1}>
      <svg viewBox="0 0 140 98" width="100%">
        <rect x="8" y="8" width="124" height="82" fill="#9cbccf" fillOpacity=".4" stroke="currentColor"/>
        <path d="M70 8 V90" stroke="currentColor" strokeWidth="2" strokeDasharray="4 3"/>
        {#each [[22,22],[43,40],[36,66],[56,79],[84,18],[102,34],[89,59],[116,75]] as p,i}
          <circle cx={p[0]} cy={p[1]} r="3.5" fill={i<4?"#4e83a6":"#bb8745"}/>
        {/each}
      </svg>
      **单 AOI 多归属**
      <caption>验证模型能否突破粗粒度聚合面的限制。</caption>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="md" padding={2} gap={1}>
      <svg viewBox="0 0 140 98" width="100%">
        <rect x="8" y="8" width="124" height="82" fill="currentColor" fillOpacity=".03" stroke="currentColor" strokeOpacity=".4"/>
        <path d="M73 8 V90" stroke="currentColor" strokeDasharray="4 3"/>
        {#each Array.from({length:18},(_,i)=>[16+(i%5)*11,19+Math.floor(i/5)*18]) as p}
          <circle cx={p[0]} cy={p[1]} r="2.8" fill="#4e83a6"/>
        {/each}
        <circle cx="109" cy="25" r="3.5" fill="#bb8745"/><circle cx="96" cy="76" r="3.5" fill="#bb8745"/>
      </svg>
      **点位密度不均**
      <caption>验证密集类别是否侵入稀疏类别区域。</caption>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="md" padding={2} gap={1}>
      <svg viewBox="0 0 140 98" width="100%">
        <rect x="8" y="8" width="124" height="82" fill="currentColor" fillOpacity=".03" stroke="currentColor" strokeOpacity=".4"/>
        <path d="M70 8 V90" stroke="#888" strokeWidth="3" strokeDasharray="4 3"/>
        {#each [[22,22],[40,42],[28,73],[54,66],[85,24],[112,42],[103,72]] as p,i}
          <circle cx={p[0]} cy={p[1]} r="3.5" fill={i<4?"#4e83a6":"#bb8745"}/>
        {/each}
        <circle cx="89" cy="49" r="4" fill="#4e83a6" stroke="#c64c4c" strokeWidth="1.7"/>
      </svg>
      **关联点噪声**
      <caption>验证空间语义聚合能否纠正错误标签。</caption>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="md" padding={2} gap={1}>
      <svg viewBox="0 0 140 98" width="100%">
        <rect x="8" y="8" width="124" height="82" fill="currentColor" fillOpacity=".03" stroke="currentColor" strokeOpacity=".4"/>
        <rect x="74" y="9" width="57" height="80" fill="currentColor" fillOpacity=".08"/>
        <path d="M74 8 V90" stroke="currentColor" strokeDasharray="4 3"/>
        {#each [[22,22],[40,42],[28,73],[54,66]] as p}
          <circle cx={p[0]} cy={p[1]} r="3.5" fill="#4e83a6"/>
        {/each}
        <text x="102" y="57" fontSize="25" textAnchor="middle" fill="currentColor" opacity=".5">?</text>
      </svg>
      **整类标签缺失**
      <caption>验证算法失效边界及拒绝预测能力。</caption>
    </box>
  </grid-item>
</grid>

其中前三个场景与论文直接相关，第四个是针对长沙实测情况新增的压力实验，不属于论文原始实验。

特别注意，原始 CB-GCN 是归属分类模型，不具备自动发现一个从未获得任何归属标签的新社区的已验证能力。拒绝预测机制应作为额外研究扩展，不能算作原论文组件。

## F. 建议交给 Agent 的下一阶段任务书

不需要立即启动大规模研究，先执行一轮范围明确的实验。

| 工作包 | 任务 | 验收要求 |
|---|---|---|
| WP0 | 当前资产整改 | 撤销错误命名，隔离代理分区 |
| WP1 | 数据口径审计 | 行政层级、跨区分配、坐标、实体去重全部对账 |
| WP2 | 公开关联点供给盘点 | 输出唯一社区级多点位供给矩阵 |
| WP3 | 复现论文空间建模组件 | H/M/O、楼栋单元、AOI、空间关系图 |
| WP4 | 构建替代任务 | 自动标签、参考面隔离、冻结数据 |
| WP5 | 算法对照实验 | 五种论文基线、最近锚、CB-GCN |
| WP6 | 自动评价 | 参考面指标、CDF、分层分析、压力实验 |
| WP7 | 独立研究报告 | 明确支持的主张与禁止外推的结论 |

### F1. 预注册实验矩阵

建议将点位供给设置为独立变量，而不是事先确定某一个数据密度。

| 实验变量 | 建议初始设置 |
|---|---|
| 每参考区域关联点数 | 0、1、3、10、30、100 |
| 标签噪声比例 | 0%、5%、10%、20% |
| 点位分布 | 均匀、聚集、边缘缺失 |
| 空间单元 | 楼栋级、粗粒度面 |
| 模型 | 最近锚、论文基线、CB-GCN |
| 语义消融 | 移除 AOI、移除路网、仅距离 |
| 评价指标 | P/R/F1/IoU、点位分类、拒绝率 |
| 重复实验 | 冻结随机种子，报告配对差异及置信区间 |

以上是我建议新增的实验设置，不是论文原有参数。第一轮可以只选择其中少量代表性组合，验证链路后再扩展，不必直接运行全因子组合。

### F2. 重新建立研究验收门禁

| 门禁 | 验收目标 | 当前状态 |
|---|---|---|
| G0 | 数据来源及使用许可 | 待核验 |
| G1 | 社区实体语义一致性 | 未满足 |
| G2 | 关联点输入条件 | 未满足 |
| G3 | 空间建模组件等价性 | 尚未实现 |
| G4 | 替代实验无参考面泄漏 | 尚未执行 |
| G5 | 算法机制比较 | 尚未执行 |
| G6 | 真实社区预测证据 | 尚未建立 |
| G7 | 正式围栏发布资格 | HOLD |

关于合法性：OSM 数据允许依据 ODbL 进行再利用，须满足相应署名及适用的数据库许可义务。<Cite refs={["turn947440search21","turn947440search22"]}/> T02 和 D03 的具体授权尚未提供，因此我不能确认它们可以被无限制地合并、再分发或用于公开发布全国围栏。公开下载、免费使用与取得全部再利用权利并不等价。方法实现、内部实验与面向公众的地图发布也应分别审查。

## G. 对全国五级行政区划工程的更根本建议

我认为你当前暴露出来的不是简单的算法问题，而是行政实体、空间几何与证据质量没有充分解耦。

行政区划工程至少应包含三个独立的资产层。

<box border radius="xl" padding={3} gap={2}>
  <box background="#6487ad" theme="light" radius="md" padding={3}>
    <text color="#ffffff" weight="medium">第一层 · 行政实体主数据</text>
    <text color="#ffffff" size="sm">省 / 市 / 县 / 乡镇 / 村与社区</text>
    <text color="#ffffff" size="xs">唯一 ID、名称、层级、行政归属、时间版本</text>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box background="surface-secondary" radius="md" padding={3}>
    **第二层 · 多来源空间几何资产**
    <grid columns={2} gap={2}>
      {#each ["来源明确的边界面","第三方参考面","聚合代理面","算法推断面"] as t}
        <grid-item><box border radius="sm" padding={2}><text size="sm" textAlign="center">{t}</text></box></grid-item>
      {/each}
    </grid>
  </box>
  <row justify="center"><icon name="arrow-down" color="secondary"/></row>
  <box border radius="md" padding={3}>
    **第三层 · 证据与发布治理**
    <grid columns={2} gap={2}>
      <grid-item><text size="sm">来源可追溯</text></grid-item>
      <grid-item><text size="sm">空间粒度</text></grid-item>
      <grid-item><text size="sm">实体关联状态</text></grid-item>
      <grid-item><text size="sm">评价证据</text></grid-item>
      <grid-item><text size="sm">使用权限</text></grid-item>
      <grid-item><text size="sm">发布资格</text></grid-item>
    </grid>
  </box>
  <divider/>
  <text weight="medium" textAlign="center" size="sm">有行政实体，不一定有几何。</text>
  <text weight="medium" textAlign="center" size="sm">有几何，不一定具有管辖含义。</text>
</box>

对于全国工程而言，允许某个 L5 社区的身份、名称、行政编码完全明确，但空间几何仍为 UNKNOWN。

这比强制实现 100% 的面覆盖更加科学，也更适合下游企业级业务使用。

建议设置以下几何资产状态：

| 状态 | 含义 |
|---|---|
| SOURCE_GEOMETRY | 有来源明确的边界几何 |
| THIRD_PARTY_REFERENCE | 第三方参考边界 |
| AGGREGATED | 多个实体的聚合面 |
| INFERRED | 根据相关证据推断的面 |
| PROXY | 仅表示代理影响区 |
| UNKNOWN | 没有可信几何 |

发布资格则应另设字段，不由几何状态自动决定。

---

## 最终独立裁决

| 审查对象 | 裁决 |
|---|---|
| 当前方法属于 CB-GCN 独立实现 | **REJECT** |
| 长沙/东城公开数据供给研究 | ACCEPT，需修正统计口径 |
| 最近锚代理分区基线 | ACCEPT，限定研究用途 |
| leave-anchor-out 扰动实验 | ACCEPT，限定解释范围 |
| 当前锚点密度发布门槛 | REJECT，改为输入筛选 |
| 岳麓区正式社区围栏发布 | HOLD |
| 原论文严格复现 | CLOSED |
| ALTERNATIVE-DATA 算法研究 | **CONDITIONAL GO** |

本轮审查已经对照附件论文原文、公式、框架图及实验表格，但没有取得你的实际代码、原始几何数据和运行日志。因此，对 C01 等问题的判断属于独立方法审查和摘要一致性审计，并非代码级实证复核。

**我建议保留长沙实验作为负面实证案例，不再尝试通过调整门槛把它变成成功案例。**

它真正揭示的科学问题是：当公开地理数据无法提供足够的实体归属信息时，即使算法能够生成完整、连续、无重叠的多边形，也不能证明这些多边形代表真实的行政管辖范围。

下一阶段的价值，是通过严格的替代数据实验，研究 CB-GCN 在什么信息条件下有效、在什么条件下失效，以及全国性行政区划数据工程如何自动识别这种失效边界。