# L5 社区围栏生成方法 · 独立评审裁决

**评审日期：2026-12-02**

## 一、总体裁决

**方法研究：CONDITIONAL PASS；真实社区围栏生成能力：HOLD；进入下一轮实验：GO。**

四通道设计总体合理。在零采购、纯公开数据、全自动的约束下，你已经从单一算法研究转向多源证据驱动的空间重建，这个方向是正确的。

但目前存在一个比算法精度更根本的问题：**四个通道的产物并不是同一种东西，却被放在同一个“围栏生成覆盖率”体系中讨论。**

| 通道 | 实际获得的知识 | 方法裁决 |
|---|---|---|
| ① T02 名称匹配 | 候选行政归属关系＋已有几何 | CONDITIONAL PASS |
| ② 四至文本重建 | 有文本证据约束的候选边界 | CONDITIONAL PASS |
| ③ OSM＋Voronoi | 社区锚点的空间影响范围 | PASS，仅限 PROXY |
| ④ 父级代理 | 社区可能所在的父级范围 | PASS，仅限定位，不是L5围栏 |
| 多通道融合 | 尚未建立 | HOLD |
| 真实边界准确率 | 无独立真值支持 | HOLD |

本轮最有价值的发现不是 IoU 0.579，也不是面积误差31.6%，而是证明了**公开行政描述文本确实可以进入自动化几何重建流水线**。

然而，目前还没有证据证明这条流水线可以稳定、准确地恢复真实社区边界。

以下裁决属于方法论及报告数字的一致性审查，不代表我已经独立复算代码和原始数据。

## 二、Q1：哪一部分最先应该推翻？

### 2.1 首先推翻面积选面与面积验收的自证循环

你现在的四至重建逻辑是：

<box border radius="lg" padding={3} gap={1}>
  <svg viewBox="0 0 340 200" width="100%">
    <rect x="10" y="8" width="145" height="35" rx="5" fill="#64748b" fillOpacity=".12" stroke="#64748b"/>
    <rect x="185" y="8" width="145" height="35" rx="5" fill="#64748b" fillOpacity=".12" stroke="#64748b"/>
    <g fontSize="12" fill="currentColor" textAnchor="middle"><text x="82" y="30">四至文本</text><text x="257" y="30">百科声明面积</text></g>
    <path d="M82 43 V61 M257 43 V61" stroke="currentColor" opacity=".5"/>
    <rect x="10" y="61" width="145" height="35" rx="5" fill="#64748b" fillOpacity=".12" stroke="#64748b"/>
    <text x="82" y="83" fontSize="12" fill="currentColor" textAnchor="middle">生成候选多边形</text>
    <path d="M155 78 H185" stroke="currentColor" opacity=".5"/>
    <rect x="185" y="61" width="145" height="35" rx="5" fill="#d97706" fillOpacity=".12" stroke="#d97706"/>
    <text x="257" y="83" fontSize="12" fill="currentColor" textAnchor="middle">按面积最接近选面</text>
    <path d="M257 96 V116" stroke="#dc2626" strokeWidth="2"/>
    <rect x="185" y="116" width="145" height="35" rx="5" fill="#dc2626" fillOpacity=".1" stroke="#dc2626"/>
    <text x="257" y="138" fontSize="12" fill="#dc2626" textAnchor="middle">再以面积误差验收</text>
    <path d="M330 134 H337 V25 H330" stroke="#dc2626" strokeWidth="1.5" strokeDasharray="4 3" fill="none"/>
    <text x="170" y="180" textAnchor="middle" fontSize="13" fontWeight="bold" fill="#dc2626">选择目标被重复用作评估目标</text>
  </svg>
</box>

即使四至道路完全选错，只要候选面的面积接近声明值，也可能得到非常漂亮的误差指标。

因此：

- 31.6% 应改称**面积约束拟合残差**，不能称为边界精度。
- 面积误差小于6%的案例不能据此认定边界正确。
- 面积仍可作为求解约束，但不能再作为独立验收证据。

这里必须区分两个问题：同源证据导致独立性不足；同一个指标同时参与优化和验收导致评估偏差。后者即使换成其他数据来源，也依然成立。

### 2.2 第二个应该推翻的是道路延长逻辑

`_extend_line_to_boundary` 用于市场责任区划分可能合理，但用于行政社区边界重建存在目标错配。

市场责任区是**设计出来的**，社区管辖区是**需要恢复的**。

| 操作 | 市场分区 | 社区边界重建 |
|---|---|---|
| 道路延长至父级边界 | 合理的设计操作 | 无文本支持的几何假设 |
| 保证空间全覆盖 | 通常必要 | 可能掩盖未知区域 |
| 按面积选择分区 | 可作为优化目标 | 不能证明行政归属 |
| 强制每块土地归属 | 通常合理 | 可能制造错误归属 |

建议保留该函数作为候选生成基线，而不是默认重建算法。所有人工延长的线段都必须标记为 `INFERRED_EDGE`，不能与实际道路边界混为一谈。

### 2.3 当前四至算法甚至没有充分使用“四至”的语义

你提取了东、南、西、北方向，但后续面选择主要依据道路接触数量和面积。

**接触某条东界道路，不代表候选面处于该道路的西侧。**

例如：

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 190" width="100%">
    <rect x="15" y="15" width="310" height="158" rx="3" fill="#64748b" fillOpacity=".05" stroke="#94a3b8" strokeDasharray="4 3"/>
    <rect x="67" y="47" width="100" height="95" fill="#16a34a" fillOpacity=".18" stroke="#16a34a" strokeWidth="1.5"/>
    <rect x="173" y="47" width="100" height="95" fill="#dc2626" fillOpacity=".13" stroke="#dc2626" strokeWidth="1.5"/>
    {#each [47,142] as y}<path d={`M15 ${y} H325`} stroke="#94a3b8" strokeWidth="5"/>{/each}
    <path d="M170 15 V173" stroke="#64748b" strokeWidth="6"/>
    <text x="170" y="10" textAnchor="middle" fontSize="10" fill="currentColor">文本指定的东界道路</text>
    <text x="116" y="87" fontSize="12" fontWeight="bold" textAnchor="middle" fill="#16a34a">正确侧</text>
    <text x="116" y="107" fontSize="11" textAnchor="middle" fill="currentColor">位于东界以西</text>
    <text x="223" y="87" fontSize="12" fontWeight="bold" textAnchor="middle" fill="#dc2626">错误侧</text>
    <text x="223" y="107" fontSize="11" textAnchor="middle" fill="currentColor">面积可能相同</text>
  </svg>
  <caption>两个候选面都接触三条道路，面积也可能完全相同，但只有一个满足东界方向约束。</caption>
</box>

建议将四至算法从“道路切割＋面积选面”升级为**方向约束＋拓扑闭合＋候选消歧求解**。对于弯曲道路和不规则区域，应采用局部方向及边界链约束，而不是简单的全局东西南北半平面。

---

## 三、Q3：S1–S10 逐条裁决

P0＝必须立即修正；P1＝下一轮实验；P2＝记录局限，暂不投入。

| 编号 | 裁决 | 依据 | 优先级 |
|---|---|---|---|
| S1 覆盖低估 | 部分成立 | 词条检索存在召回损失，但15.1%也可能含错误词条，不能断言真实覆盖只会更高 | P1 |
| S2 面积非独立 | **成立** | 同源且重复参与选面和验收 | **P0** |
| S3 选面过拟合 | **成立** | 验收指标泄漏；但面积错误不必然导致几何错误 | **P0** |
| S4 OSM缺失 | 部分成立 | 目前证明的是落位失败，尚未证明底图要素不存在 | P1 |
| S5 KDE未实跑 | 成立 | 方法尚未验证，但稀疏地标下没有明显优势依据 | P2 |
| S6 T02重标注 | 部分成立 | 实体关系匹配未穷尽，但强制一对一分配不可取 | P1 |
| S7 父级仅名称对齐 | **成立** | 名称召回率不等于行政边界准确率 | **P0** |
| S8 样本量不足 | **成立** | 12例且存在明显的可落位样本选择偏差 | **P0：修正结论** |
| S9 缺负对照 | **成立** | 无法区分文本约束收益和面积搜索收益 | **P0** |
| S10 合并未定义 | **成立** | 无法计算有效覆盖、处理冲突及确定产物类型 | **P0** |

其中 S4、S5、S6 值得进一步解释。

### S4：你可能把检索失败误判成了数据缺失

列出的落位失败对象包括二环线、万家丽路、京广铁路等大型线性地物。

至少应将失败拆分成五种：

| 失败类型 | 优先解决方式 |
|---|---|
| 地物确实不存在 | 补充合法数据源 |
| 地物存在但名称不同 | 别名、道路编号、历史名称 |
| 道路分段或双幅道路 | 连续路网聚合 |
| 地物类型检索遗漏 | 扩展铁路、水系、桥梁等索引 |
| 同名道路存在多个候选 | 联合四至约束消歧 |

没有完成这五类诊断之前，不应宣布OSM底图达到硬天花板。

### S5：KDE不值得立即投入

Jones 等人在2008年的论文中，利用网络文本中共现地名构建密度表面，用于描述模糊地理区域及其近似边界，而不是恢复具有确定行政归属的管辖区。<Cite refs={["turn667073search2","turn667073search5"]}/>

你目前只有1–5个地标时，KDE的结果很可能主要由核带宽、核函数和地标分布决定。

我的裁决是：保留KDE为后续对照方法，不进入主链。它更适合提供软空间先验，而不是替代明确的四至约束。

### S6：T02强制分配可能造成比漏匹配更严重的错误

T02的1,229个面与D03的1,651个实体并不构成已知的一对一关系。

需要支持：

- 一对一：同一行政实体的名称变更。
- 多对一：多个村合并成一个社区。
- 一对多：旧村或聚合面被拆分为多个社区。
- 无匹配：时间版本不同、源数据缺失或错误。

应建立带有效时间的实体关系图，并允许 `UNMATCHED` 和 `AMBIGUOUS`，而不是要求每个T02面强制属于某个D03实体。

---

## 四、当前证据究竟支持什么？

<card gap={3}>
  <title size="md">四至文本重建漏斗</title>
  <caption>分母统一为长沙1,651个L5实体</caption>
  {#each [{n:1651,l:"D03全量实体"},{n:249,l:"检测到四至文本"},{n:183,l:"四至＋长沙关键词"},{n:172,l:"解析出方向与地物"},{n:27,l:"初步报告≥3向可落位"},{n:16,l:"最终全落位"},{n:12,l:"同时拥有声明面积"}] as d}
    <box gap={1}>
      <row align="center">
        <text size="sm">{d.l}</text>
        <spacer/>
        <text weight="medium" tabularNums={true}>{d.n.toLocaleString()} / {(d.n/1651*100).toFixed(2)}%</text>
      </row>
      <box height={10} background="#64748b18" radius="sm">
        <box height={10} background="#527fba" radius="sm" width={`${d.n/1651*100}%`}/>
      </box>
    </box>
  {/each}
  <divider/>
  <grid columns={2}>
    <grid-item>
      <caption>最终全落位覆盖率</caption>
      <title size="2xl" color="warning" tabularNums={true}>0.97%</title>
    </grid-item>
    <grid-item>
      <caption>可独立验证的真实边界准确率</caption>
      <title size="2xl">未知</title>
    </grid-item>
  </grid>
</card>

注意：27与16是否属于同一处理阶段的连续子集，需要你自行核验，不能仅凭当前报告认定漏斗完全成立。

另外，我发现了几个必须对账的数字：

| 报告项目 | 独立核算或疑问 |
|---|---|
| T02覆盖947/1,651 | 57.36%，属于候选几何覆盖 |
| 社区199/841 | 23.66% |
| 行政村748/810 | 92.35% |
| 4个四向落位案例中3个误差小于6% | 列出的4个案例其实全部小于6% |
| Voronoi IoU 0.579、F1 0.711 | 若同一面直接换算应为0.733；若分别做宏平均则可能成立，需说明聚合口径 |
| 5/12误差在±30%内 | 41.7%，Wilson 95%区间约19.3%–68.0%，且不是总体随机样本 |

特别是最后一项，即使有置信区间，也不能将这12例推广到长沙全部社区。

---

## 五、Q2：还有哪些更优、尚未尝试的方法？

我认为还有六个方向值得研究。其中前三个的优先级明显高于KDE、GCN和深度学习。

| 优先级 | 新方向 | 解决的问题 | 预期收益 |
|---|---|---|---|
| P0 | 公共文本中的社区—小区归属抽取 | 社区锚点严重不足 | 高覆盖潜力 |
| P0 | 四至地物联合消歧与拓扑求解 | 四至落位失败 | 提升重建成功率 |
| P1 | 行政区划时态实体对齐 | T02与D03名称、版本不一致 | 扩大已有几何利用率 |
| P1 | 相邻社区共享边界联合求解 | 单社区独立重建不稳定 | 降低几何歧义 |
| P1 | 基于街区原子的多源约束传播 | 部分证据无法形成闭合面 | 增加部分重建能力 |
| P2 | 历史L5面退化与盲重建 | 缺少可量化的算法能力评价 | 明确算法适用边界 |

### 5.1 公共文本中的社区—小区归属抽取

**这是当前方案中最大的输入侧遗漏。**

你一直在寻找两种信息：社区边界、社区自身的坐标。但实际上还有第三种更容易获得的信息：社区管辖哪些居民小区、自然村、楼栋和街巷。

建议调查以下公开文本：

| 来源 | 可抽取关系 | 优先级 |
|---|---|---|
| 街道、社区政府门户简介 | 社区→辖区小区 | P0 |
| 社区设立及调整公告 | 社区→原村、原社区、范围 | P0 |
| 民政部门区划变更文件 | 新旧行政实体继承关系 | P0 |
| 社区网格公开介绍 | 社区→网格→小区 | P0 |
| 选举相关公开公告 | 社区→居民组 | P1 |
| 公共服务范围公告 | 社区→服务对象区域 | P1，仅作弱证据 |
| 百度百科辖区描述 | 社区→地名 | P1 |

这里不是建议抓取居民个人信息，而是提取公开的地理实体归属关系。

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 220" width="100%">
    <rect x="105" y="7" width="130" height="33" rx="5" stroke="#527fba" fill="#527fba" fillOpacity=".13"/>
    <text x="170" y="28" textAnchor="middle" fontSize="13" fill="currentColor" fontWeight="bold">某社区 D03 ID</text>
    {#each [62,170,278] as x}
      <path d={`M170 40 L${x} 68`} stroke="#64748b" fill="none"/>
    {/each}
    {#each ["居民小区 A","居民小区 B","街巷 C"] as t,i}
      <rect x={12+i*108} y="68" width="100" height="30" rx="4" stroke="#64748b" fill="#64748b" fillOpacity=".08"/>
      <text x={62+i*108} y="87" fontSize="11" textAnchor="middle" fill="currentColor">{t}</text>
      <path d={`M${62+i*108} 98 V120`} stroke="#64748b" strokeDasharray="3 2"/>
    {/each}
    <g transform="translate(35 122)">
      <path d="M0 0 H270 V86 H0 Z" fill="#64748b" fillOpacity=".035" stroke="#94a3b8"/>
      <path d="M80 0 V86 M190 0 V86 M0 48 H270" stroke="#94a3b8" strokeWidth="4"/>
      <path d="M4 4 H76 V44 H186 V4 H266 V44 H220 V82 H4 Z" fill="#16a34a" fillOpacity=".13" stroke="#16a34a" strokeDasharray="4 3"/>
      {#each [[14,12],[42,12],[96,12],[121,12],[149,12],[207,12],[235,12],[20,59],[48,59],[104,59],[143,59],[231,59]] as p}
        <rect x={p[0]} y={p[1]} width="20" height="15" rx="1" fill="#94a3b8" fillOpacity=".5"/>
      {/each}
      {#each [[25,20],[130,20],[245,20]] as p}<circle cx={p[0]} cy={p[1]} r="5" fill="#16a34a"/>{/each}
    </g>
  </svg>
  <caption>示意：从寻找一个社区中心点，转向寻找多个具有明确行政归属关系的空间对象。</caption>
</box>

已有112个社区具备OSM锚点，不代表只有112个社区能够建立空间锚点。

通过文本归属关系与现有OSM AOI、楼栋、道路进行关联，有机会绕开社区自身POI缺失的问题。

这条路径的理论优势很明确，但长沙实际公开文本覆盖率尚未核实，不能提前承诺新增多少社区。

### 5.2 地物联合消歧，而不是逐条道路独立匹配

OSM本身支持 `alt_name`、`old_name`、`loc_name` 等名称字段，以及道路编号、路线关系等信息。<Cite refs={["turn193059search1","turn193059search8"]}/>

建议将现有落位算法升级为：

| 当前方法 | 改进方法 |
|---|---|
| 单地物模糊名称搜索 | 多字段地名索引 |
| 单条道路几何 | 连通道路链聚合 |
| 固定1.2km过滤 | 分级候选搜索＋空间惩罚 |
| 每条道路独立选最优 | 四至候选组合联合求解 |
| 接触道路数量 | 方向、接触长度、闭合关系 |
| 道路直接延长 | 最短合理连接路径＋缺失边界标记 |

例如开福寺路面积误差+1008%的案例，已经说明地物消歧错误可能比面生成算法错误更重要。

建议先计算候选地物组合的可满足性，再生成多边形，而非先生成大量多边形再按面积挑选。

### 5.3 T02时态实体对齐

可以借鉴 Fellegi–Sunter（1969）的概率记录链接方法，允许确定匹配、拒绝匹配以及不确定匹配，而不是仅依靠字符串相似度。<Cite ref="turn193059search5"/>

候选匹配特征应包括：

名称、历史名称、行政类型、父级名称、父级历史沿革、空间包含、公开变更事件、辖区小区重合。

尤其要建立以下关系：

| 关系 | 含义 |
|---|---|
| `SAME_AS` | 同一时期同一实体 |
| `RENAMED_TO` | 更名 |
| `CONVERTED_TO` | 村改居 |
| `MERGED_INTO` | 合并 |
| `SPLIT_INTO` | 拆分 |
| `TRANSFERRED_TO` | 管辖关系转移 |
| `POSSIBLY_MATCHED` | 证据不足 |

即使确认村改居，也不能默认原村边界完全继承为新社区边界。

### 5.4 相邻社区联合求解

你目前以单个社区作为求解单位，实际上应该进一步研究以**同一个乡镇或街道内的全部社区**作为联合求解单位。

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 162" width="100%">
    <text x="79" y="15" fontSize="12" textAnchor="middle" fill="currentColor">独立求解</text>
    <text x="260" y="15" fontSize="12" textAnchor="middle" fill="currentColor">联合求解</text>
    <rect x="5" y="29" width="150" height="122" stroke="#94a3b8" strokeDasharray="4 3" fill="none"/>
    <path d="M10 35 H95 V110 H10 Z" fill="#527fba" fillOpacity=".2" stroke="#527fba"/>
    <path d="M65 70 H150 V145 H65 Z" fill="#d97706" fillOpacity=".2" stroke="#d97706"/>
    <rect x="65" y="70" width="30" height="40" fill="#dc2626" fillOpacity=".35"/>
    <text x="80" y="94" fontSize="10" textAnchor="middle" fill="#dc2626">冲突</text>
    <path d="M164 90 H178 M173 85 L178 90 L173 95" stroke="currentColor" opacity=".5" fill="none"/>
    <rect x="185" y="29" width="150" height="122" stroke="#94a3b8" strokeDasharray="4 3" fill="none"/>
    <path d="M190 35 H265 V75 H245 V130 H190 Z" fill="#527fba" fillOpacity=".2" stroke="#527fba"/>
    <path d="M265 35 H330 V145 H245 V75 H265 Z" fill="#d97706" fillOpacity=".2" stroke="#d97706"/>
    <path d="M190 130 H245 V145 H190 Z" fill="#94a3b8" fillOpacity=".2"/>
    <text x="222" y="85" fontSize="13" textAnchor="middle" fill="currentColor">A</text>
    <text x="291" y="95" fontSize="13" textAnchor="middle" fill="currentColor">B</text>
    <text x="217" y="141" fontSize="9" textAnchor="middle" fill="currentColor">未知</text>
  </svg>
  <caption>同层实体在适用互斥规则时共享边界约束，同时允许保留未知区域。</caption>
</box>

如果A社区的东界是某条道路，而B社区的西界也是同一道路，两条描述可以相互约束。

但如果证据不完整，仍然允许有未知区域，不得为了拓扑完整性强行分配。

### 5.5 新地理数据源的裁决

| 数据源 | 建议 | 原因 |
|---|---|---|
| OSM完整标签及关系 | P0 | 现有数据可能尚未充分利用 |
| 地方政府公开地名资料 | P0 | 可能同时解决历史名称和归属关系 |
| 全国地名信息库 | P1调查 | 可用于标准地名及历史名称补充 |
| 天地图 | P1调查 | 需确认接口权限、存储及衍生用途许可 |
| 地方公共数据开放平台 | P1调查 | 有可能提供合法下载的地名、道路等数据 |
| 高德API | HOLD | 免费调用额度不等于获得数据库生产权 |
| 遥感影像 | P2 | 可以识别物理屏障，但无法直接识别行政归属 |

高德开放平台现行协议第3.5条对服务内部数据的存储、缓存及技术抓取存在明确限制，因此不能简单地把免费Key当作围栏生产的数据授权。<Cite ref="turn667073search0"/>

OSM采用ODbL许可，也需要落实署名、适用的衍生数据库许可义务及国内地图合规审查。<Cite ref="turn193059search0"/>

本轮尚未确认天地图、全国地名信息库以及长沙地方平台是否存在满足你全部约束的可下载数据产品，因此这些只能登记为待调查方向，不能计入已获得的数据资产。

---

## 六、必须建立统一的多通道产物体系

我不建议简单定义“通道①优先于②，②优先于③”。

优先级必须由证据决定，而不是由算法决定。建议建立以下五类产物。

<card gap={3}>
  {#each [{id:"E4",name:"直接边界证据",desc:"身份、时间、来源均明确的官方边界数据",color:"#15803d"},{id:"E3",name:"文本约束重建面",desc:"四至或辖区归属证据充分，几何约束可满足",color:"#0d9488"},{id:"E2",name:"参照候选面",desc:"T02等第三方几何与行政实体候选关联",color:"#527fba"},{id:"E1",name:"空间代理面",desc:"Voronoi、KDE或其他空间影响区",color:"#d97706"},{id:"E0",name:"父级定位范围",desc:"仅知道实体所属乡镇或街道",color:"#94a3b8"}] as d}
    <row align="center" gap={3}>
      <box background={d.color+"18"} radius="md" size="44px" align="center" justify="center">
        <text color={d.color} weight="semibold">{d.id}</text>
      </box>
      <box flex={1} gap=0>
        **{d.name}**
        <caption>{d.desc}</caption>
      </box>
    </row>
  {/each}
</card>

这里的E0–E4是建议的证据类别，不是已校准的准确率等级。E3与E2之间也可能发生证据冲突，需要保留候选和冲突记录。

每一个D03实体至少要有以下属性：

```yaml
entity_id:
parent_id:
geometry_candidates:
evidence_class:
source_ids:
source_effective_date:
identity_match_status:
geometry_constraint_status:
conflict_status:
rights_status:
release_status:
```

覆盖率必须拆分成不同指标，不能继续汇报一个笼统的数字。

| 指标 | 当前已知状态 |
|---|---|
| 名录覆盖率 | 100% |
| T02候选几何覆盖率 | 57.36% |
| 四至文本检测覆盖率 | 15.08% |
| 四至最终落位覆盖率 | 0.97% |
| 多通道有效并集覆盖率 | 未计算 |
| 独立验证的准确率 | 未知 |
| 合规可发布覆盖率 | 未确认 |

尤其禁止将父级代理面计入L5真实边界覆盖率。

---

## 七、Q4：如果只能再做一个实验

**我选择：社区—辖区对象归属关系的全量自动抽取实验。**

实验编号建议为 `L5-EXP-05`。

我没有选择优化Voronoi，也没有选择增加四至道路匹配算法的复杂度，因为目前最突出的瓶颈是行政归属信息不足，而不是几何求解能力不足。

### 7.1 实验假设

公开文本中存在大量尚未利用的“社区管辖小区、自然村、街巷”关系，将这些关系映射到现有OSM对象后，可以增加具备身份约束的空间锚点数量。

### 7.2 实验设计

| 项目 | 冻结要求 |
|---|---|
| 实验范围 | 长沙全部841个社区 |
| 基线 | 已有112个具备锚点的社区 |
| 输入 | D03、现有百科文本、合法可获取的政府公开文本、OSM |
| 唯一干预变量 | 是否引入辖区对象归属文本 |
| 固定项 | 底图版本、父级面、匹配规则、统计口径 |
| 提取关系 | `社区 CONTAINS 小区/自然村/街巷` |
| 自动消歧 | 行政层级、地名、时间、空间包含 |
| 输出 | 社区ID→证据文本→辖区对象→空间几何 |
| 禁止事项 | 人工裁定、强制匹配、用T02选择结果后再用T02验收 |

### 7.3 建议预注册的门槛

以下是我建议的实验推进阈值，不是预测结果，也不是准确率承诺。

<card gap={3}>
  <grid columns={2}>
    <grid-item>
      <caption>基线锚点覆盖率</caption>
      <title size="2xl" tabularNums={true}>13.3%</title>
      <caption>112 / 841</caption>
    </grid-item>
    <grid-item>
      <caption>建议实验推进门槛</caption>
      <title size="2xl" color="success" tabularNums={true}>23.3%</title>
      <caption>净增至少84个社区</caption>
    </grid-item>
  </grid>
  <box gap={1}>
    <row><caption>当前基线</caption><spacer/><text size="sm">112</text></row>
    <box height={12} radius="sm" background="#64748b15"><box background="#64748b" width="13.32%" height={12} radius="sm"/></box>
    <row><caption>建议门槛</caption><spacer/><text size="sm">196</text></row>
    <box height={12} radius="sm" background="#64748b15"><box background="#16a34a" width="23.31%" height={12} radius="sm"/></box>
  </box>
</card>

| 门禁 | 建议判据 |
|---|---|
| G1 新增有效锚点覆盖 | 净增≥84个社区 |
| G2 来源追溯 | 100%具有原文、URL及获取时间 |
| G3 父级空间包含 | 自动接受的新增锚点全部满足适用包含规则 |
| G4 实体冲突 | 未解决的冲突不得进入自动接受集 |
| G5 证据独立性 | 区分原始来源、转载来源及独立交叉证据 |
| G6 权利状态 | 未明确授权的来源及产物不得对外发布 |
| G7 负对照 | 同父级社区名置换、辖区对象随机置换，比较自动接受率 |

G7尤其重要：如果将辖区归属关系随机置换后，系统仍然能够高比例通过检查，说明消歧规则没有真正识别行政身份。

即使七个门禁全部通过，也只能证明新增锚点方法具有更好的输入可用性和约束区分能力，不能据此宣称真实边界生成准确率提升了10个百分点。

---

## 八、需要你自行实证的实现项

由于本轮没有代码和原始数据，我要求实施Agent补齐以下审计，不将报告中的陈述直接视作独立实证。

| 编号 | 自证事项 | 必须提交的结果 |
|---|---|---|
| I01 | D03全量去重及父级关联 | 1,651个唯一ID、父级映射和异常清单 |
| I02 | T02几何匹配唯一性 | 各匹配阶段增量、重复引用、跨镇误配风险 |
| I03 | 百科检索完整性 | HTTP状态、跳转、消歧页、错误词条及真实缺失分类 |
| I04 | 四至漏斗对账 | 249→183→172→27→16逐级ID集合差集 |
| I05 | OSM地物落位失败归因 | 数据缺失、索引缺失、别名、分段、歧义分别统计 |
| I06 | 坐标与面积计算 | CRS、米制距离、平方米面积、坐标转换记录 |
| I07 | 方向约束是否实际使用 | 东西南北反转测试及自动失败记录 |
| I08 | 道路延长几何贡献 | 原始道路边界与推断边界长度占比 |
| I09 | 面积泄漏消融 | 不使用面积选面后重新计算误差 |
| I10 | 空间负对照 | 随机候选面、仅面积选面、方向置换对比 |
| I11 | Voronoi指标复算 | 43个样本逐实体IoU/F1及宏微平均口径 |
| I12 | 父级拓扑检查 | 无效几何、重叠、包含、行政实体数量差异 |
| I13 | 多通道并集与冲突 | 1,651行实体级证据矩阵 |
| I14 | 数据使用权利 | T02、百科、OSM分别建立权利登记 |
| I15 | 可复现性 | 将/tmp中间文件迁入持久化工件目录并生成哈希 |

其中I09必须至少比较三个实验组：

| 实验组 | 面选择方式 | 验收 |
|---|---|---|
| A | 随机选择合法候选面 | 面积误差 |
| B | 仅按声明面积选择 | 面积拟合残差 |
| C | 仅按方向及拓扑证据选择 | 留出的面积一致性检查 |

如果C显著优于A，说明四至方向和拓扑信息提供了有效约束；如果B优于C，这本身并不意味着B的行政边界更准确，因为B直接优化了面积误差。

---

## 九、最终签核裁决

| 门禁 | 裁决 |
|---|---|
| 四通道研究方向合理性 | PASS |
| 方法体系完整性 | PARTIAL |
| 四至自动重建技术可行性 | CONDITIONAL PASS |
| 四至边界精度声明 | HOLD |
| T02真实行政归属声明 | HOLD |
| Voronoi作为空间代理 | PASS |
| 父级面作为L5围栏 | REJECT |
| 多通道生产融合 | HOLD |
| 数据权利与对外发布 | HOLD |
| L5-EXP-05新增实验 | GO |

**我的核心判断：你现在主要在解决几何生成问题，但这个工程最难的其实是行政归属识别问题。**

在已有道路、AOI、建筑和父级面的条件下，生成多边形并不困难；困难的是证明某一块空间为什么属于A社区而不是B社区。

因此，下一轮应优先研究如何获得更多具有明确行政语义的空间证据，而不是继续研究如何把未知区域切得更漂亮。

这才是目前最可能突破L5覆盖率天花板、同时避免制造虚假精度的方向。