我会按方法族检索，把论文真正解决的问题、所需输入、长沙现有数据能否满足，以及行政管辖范围与代理分区的区别分别核对，最后给出可执行的实验组合。



# 五级行政区划围栏生成：文献普查与技术路线研究

**研究对象：** 全国五级行政区划围栏，长沙作为首个验证城市，重点突破 841 个社区的管辖范围生成。

**研究约束：** 零数据采购、公开数据、全自动生成、无人工标注、无社区真值面。

本次研究不再局限于 CB-GCN 论文的复现，而是从空间计算、自然语言处理、遥感、图优化、知识图谱、弱监督学习等多个学科出发，寻找能够解决这一问题的方法。

## 一、首先重新定义研究问题

我认为需要把五级围栏工程拆解为四个不同的科学问题。它们需要不同的数据，也具有不同的可解决程度。

<card gap={3}>
  <svg viewBox="0 0 340 228" width="100%">
    {#each [{x:10,n:"01",t:"身份识别",s:"这是谁的区域？"},{x:180,n:"02",t:"空间定位",s:"这个区域在哪里？"},{x:10,n:"03",t:"边界推断",s:"区域延伸到哪里？"},{x:180,n:"04",t:"拓扑重建",s:"相邻区域如何衔接？"}] as a,i}
      <rect x={a.x} y={i<2?8:122} width="150" height="100" rx="8" fill="currentColor" fillOpacity=".035" stroke="currentColor" strokeOpacity=".2"/>
      <text x={a.x+10} y={i<2?25:139} fontSize="10" fill="#64748b">{a.n}</text>
      <text x={a.x+75} y={i<2?45:159} fontSize="14" textAnchor="middle" fontWeight="bold" fill="currentColor">{a.t}</text>
      {#if i===0}
        <rect x={a.x+30} y="55" width="90" height="21" rx="4" fill="#64748b" fillOpacity=".15"/>
        <text x={a.x+75} y="69" textAnchor="middle" fontSize="10" fill="currentColor">社区名称 + ID</text>
      {:else if i===1}
        <path d="M225 61 L254 51 L292 62 L280 80 L235 80 Z" stroke="#94a3b8" fill="none"/>
        <circle cx="259" cy="65" r="5" fill="#0d9488"/>
      {:else if i===2}
        <path d="M44 182 L65 168 L114 174 L131 192 L86 199 L49 192 Z" stroke="#0d9488" strokeWidth="1.5" strokeDasharray="4 2" fill="#0d9488" fillOpacity=".12"/>
        {#each [[65,182],[94,185],[105,190]] as p}<circle cx={p[0]} cy={p[1]} r="3" fill="#0d9488"/>{/each}
      {:else}
        <path d="M219 174 L257 174 L264 184 L248 199 L219 199 Z" fill="#0d9488" fillOpacity=".2" stroke="#0d9488"/>
        <path d="M257 174 L302 174 L302 199 L280 199 L264 184 Z" fill="#64748b" fillOpacity=".2" stroke="#64748b"/>
        <path d="M264 184 L280 199 L248 199 Z" fill="#d97706" fillOpacity=".2" stroke="#d97706"/>
      {/if}
      <text x={a.x+75} y={i<2?96:214} fontSize="10" textAnchor="middle" fill="currentColor">{a.s}</text>
    {/each}
    <path d="M162 57 H177 M162 172 H177" stroke="currentColor" strokeOpacity=".5" strokeWidth="1.5"/>
    <path d="M173 53 L177 57 L173 61 M173 168 L177 172 L173 176" stroke="currentColor" fill="none" strokeOpacity=".5"/>
  </svg>
</card>

当前长沙的 D03 已经较好地解决了第一个问题，OSM 在乡镇及以上层级提供了较好的空间约束，但第五级社区仍然缺少身份与空间之间的关联证据。

<grid columns={2} gap={3}>
  <grid-item>
    <card gap={1}>
      <caption>乡镇名称对齐率</caption>
      <title size="2xl" color="success" tabularNums={true}>100%</title>
      <caption>名称对齐不等于边界准确</caption>
    </card>
  </grid-item>
  <grid-item>
    <card gap={1}>
      <caption>T02 行政村名称匹配率</caption>
      <title size="2xl" tabularNums={true}>92.9%</title>
      <caption>几何来源权利待确认</caption>
    </card>
  </grid-item>
  <grid-item>
    <card gap={1}>
      <caption>T02 社区名称匹配率</caption>
      <title size="2xl" tabularNums={true}>23.7%</title>
      <caption>城区存在聚合块问题</caption>
    </card>
  </grid-item>
  <grid-item>
    <card gap={1}>
      <caption>社区点位覆盖率</caption>
      <title size="2xl" color="warning" tabularNums={true}>13.3%</title>
      <caption>112 / 841 个社区</caption>
    </card>
  </grid-item>
</grid>

这里有一个贯穿所有文献路线的基本原则：

**空间分区算法能够生成合理的多边形，但只有带有社区归属语义的证据，才能将合理的多边形转化为具有可信身份的社区管辖范围。**

因此，必须区分三种成果：

| 成果类别 | 含义 |
|---|---|
| RECONSTRUCTED | 有明确归属或边界证据支撑的重建面 |
| INFERRED | 有部分归属证据，通过模型推断的范围面 |
| PROXY | 根据道路、人口、建筑等生成的代理分区 |

不能因为三者都是合法的 GeoJSON 多边形，就将它们视为同等可信的行政围栏。

## 二、文献普查：10 大方法族

以下采用两级文献证据标记：

- **V（Verified）**：已检索到原始论文、出版机构页面或实质性摘要，能够确认研究内容和基本方法。不代表已经复算论文实验。
- **T（Title/Lead）**：仅有书目或检索线索，尚未完成方法核验，不作为工程选型的直接证据。

另外区分研究对象的相关程度：直接研究行政管辖范围的文献，与研究一般空间分区、自然区域、影像分割的文献，不能混为一谈。

---

### 方法族 1：点位 → 多边形

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 108" width="100%">
    {#each [0,1,2] as j}
      <rect x={j*114+3} y="3" width="106" height="81" rx="5" stroke="currentColor" strokeOpacity=".15" fill="none"/>
      {#if j===1}
        <path d="M117 3 L161 3 L166 39 L117 54 Z M161 3 L223 3 L223 40 L166 39 Z M117 54 L166 39 L185 84 L117 84 Z M166 39 L223 40 L223 84 L185 84 Z" fill="#0d9488" fillOpacity=".09" stroke="#0d9488" strokeWidth=".8"/>
      {:else if j===2}
        <path d="M244 12 L288 12 L288 43 L327 43 L327 72 L273 72 L273 49 L244 49 Z" fill="#0d9488" fillOpacity=".15" stroke="#0d9488" strokeWidth="1.3"/>
        <path d="M235 53 H270 V79 M291 5 V40 H335" stroke="#94a3b8" strokeWidth="3" fill="none"/>
      {/if}
      {#each [[26,23],[39,32],[29,44],[71,22],[81,35],[60,66],[86,63]] as p,i}
        <circle cx={p[0]+j*114} cy={p[1]} r="3" fill={i<3?"#0d9488":i<5?"#d97706":"#64748b"}/>
      {/each}
    {/each}
    {#each ["归属点位","Voronoi 分区","路网约束重建"] as t,i}<text x={56+i*114} y="100" fill="currentColor" fontSize="11" textAnchor="middle">{t}</text>{/each}
  </svg>
</box>

这是与你们原来研究最接近的路线。

| 代表文献 | 年份、出处 | 输入 → 输出及方法 | 局限 |
|---|---|---|---|
| [众源地理数据驱动的社区管辖范围生成](https://www.dqxxkx.cn/CN/abstract/article/1560-8999/69593) · V | 2024，地球信息科学学报 | 社区关联点位、众源地理数据 → CB-GCN 社区范围 | 高度依赖带归属语义的关联点 |
| [μ-shapes: Delineating urban neighborhoods using volunteered geographic information](https://josis.org/index.php/josis/article/view/67) · V | 2016，Journal of Spatial Information Science | 众源地理点位 → 模糊街区范围；采用模糊集合表达空间归属 | 自然街区不等于居委会 |
| [Understanding the dynamics of urban areas of interest through volunteered geographic information](https://link.springer.com/article/10.1007/s10109-018-0284-3) · V | 2018/2019，Journal of Geographical Systems | 众源点位 → 城市兴趣区域；Alpha Shape 等方法收缩点集外轮廓 | 点稀疏时难以稳定生成外轮廓 |

上述三项研究分别代表图学习、模糊范围推断及几何点集重建。<Cite refs={["turn347819search1","turn369512search0","turn369512search11"]}/>

**长沙可实现的算法：**

普通 Voronoi：

\[
R_k=\{x:d(x,s_k)\leq d(x,s_j),\ \forall j\}
\]

进一步将欧氏距离替换成路网距离、过河成本及道路阻隔成本：

\[
R_k=\{x:C(x,s_k)\leq C(x,s_j),\ \forall j\}
\]

然后以父级街道范围裁剪，并使用道路、楼栋、AOI 修正边界。

如果获得足够的关联点，可以将问题进一步转成图节点分类：

\[
H^{(l+1)}=\sigma(\hat A H^{(l)}W^{(l)})
\]

GCN/GAT 负责传播空间单元的社区归属概率，但没有可靠初始标签的节点，不能仅凭传播获得真实行政身份。

**长沙裁决：PARTIAL。**

- 112 个社区具有最低限度的点位输入。
- 729 个社区没有点位锚点。
- 每社区仅 1–3 点，无法支撑可靠的点集外轮廓估计。
- 可实施路网约束 Voronoi、种子区域生长及标签传播实验。
- 不能宣称达到 CB-GCN 论文的适用条件。

以用户提供的论文平均点数为参照：

<card gap={2}>
  <caption>每个有点位社区的关联点数量</caption>
  <row align="center">
    <box width="92px"><text size="sm">长沙现状</text></box>
    <box flex={1}><box height="20px" background="surface-tertiary" radius="sm"><box width="2.86%" height="20px" background="#d97706" radius="sm"/></box></box>
    **1–3**
  </row>
  <row align="center">
    <box width="92px"><text size="sm">CB-GCN 论文</text></box>
    <box flex={1}><box height="20px" background="#0d9488" radius="sm"/></box>
    **104.87**
  </row>
  <caption>长沙有锚点社区的输入密度约为论文平均值的 0.95%–2.86%。</caption>
</card>

---

### 方法族 2：文本 / 四至描述 → 多边形

<box border radius="lg" padding={3} gap={2}>
  <svg viewBox="0 0 340 163" width="100%">
    <rect x="4" y="25" width="124" height="109" rx="7" fill="currentColor" fillOpacity=".04" stroke="currentColor" strokeOpacity=".2"/>
    <g fontSize="11" fill="currentColor">
      <text x="15" y="47" fontWeight="bold">四至描述</text>
      <text x="15" y="67">东至：道路 A</text><text x="15" y="83">南至：道路 B</text><text x="15" y="99">西至：河流 C</text><text x="15" y="115">北至：道路 D</text>
    </g>
    <path d="M134 79 H170 l-5 -5 m5 5 l-5 5" stroke="currentColor" strokeOpacity=".6" fill="none"/>
    <path d="M186 36 L321 29 M183 128 L330 117 M314 10 L326 145" stroke="#94a3b8" strokeWidth="5" fill="none"/>
    <path d="M193 9 Q171 62 202 83 T198 150" stroke="#60a5fa" strokeWidth="5" fill="none"/>
    <path d="M184 36 L316 29 L323 117 L201 127 Q213 100 202 83 Q177 59 184 36 Z" fill="#0d9488" fillOpacity=".18" stroke="#0d9488" strokeWidth="1.5"/>
    <g fontSize="10" fill="currentColor">
      <text x="251" y="22">D</text><text x="329" y="77">A</text><text x="258" y="145">B</text><text x="170" y="83">C</text>
      <text x="253" y="77" textAnchor="middle" fontWeight="bold">重建面</text>
    </g>
  </svg>
  <caption>先把文字变为可计算的空间约束，再从真实地理要素构建闭合边界。不是让 LLM 直接编写经纬度。</caption>
</box>

**这是目前最值得长沙投入的新方向之一。**

| 代表文献 | 年份、出处 | 输入 → 输出及方法 | 局限 |
|---|---|---|---|
| [一种古代县级政区边界图的生成方法](https://patents.google.com/patent/CN115934877A/zh) · V（A 版） | 2023，中国发明专利公开文本 | 四至描述、地标、底图 → 政区面；地标落位、拓扑连线、细分 | 专利不是精度已经独立验证的论文 |
| [Modelling vague places with knowledge from the Web](https://doi.org/10.1080/13658810701850547) · V | 2008，IJGIS | 网页地名及共现地点 → 地理范围；GeoParsing 与空间统计 | 地名共现只能提供概率性空间证据 |
| [基于地名自动匹配的历史聚落空间重建与特征分析](https://www.geog.com.cn/CN/abstract/article/0375-5444/72834) · V | 2025，地理学报 | 历史文献地名 → 地理位置；自动匹配与空间重建 | 聚落定位不是完整管辖面重建 |
| [Extracting and analysing geographic information from natural language texts](https://doi.org/10.1080/13658816.2026.2629948) · V | 2026，IJGIS | 自然语言 → 地名、空间关系、地理知识图谱 | 属于方法综述及研究方向，不是现成社区边界生成系统 |

<Cite refs={["turn369512search9","turn369512search28","turn347819search13","turn347819search10"]}/>

其中用户提供的专利 B 版入口为 [CN115934877B](https://patents.google.com/patent/CN115934877B/zh)。本轮检索确认了对应 A 版公开文本，尚未完成 A/B 权利要求的逐条比较。

**我建议的长沙实现路线：**

<box border radius="lg" padding={3}>
  <list connector="solid" marker="number" gap={2}>
    <list-item>政府公告、区划调整文件、社区介绍、地名志</list-item>
    <list-item>规则 + LLM 提取边界方向、道路名、河流名、覆盖小区</list-item>
    <list-item>在 OSM 中匹配对应地理对象，保留候选及歧义</list-item>
    <list-item>转换为方向、包含、相邻、边界经过等空间约束</list-item>
    <list-item>通过平面图构造候选多边形并执行约束求解</list-item>
    <list-item>检查闭合性、覆盖对象、父级包含关系及约束冲突</list-item>
  </list>
</box>

例如，LLM 只负责产生结构化语义：

```json
{
  "subject_type": "community",
  "subject_id": "D03_ID",
  "constraints": [
    {
      "relation": "boundary_on_east",
      "feature": "道路A"
    },
    {
      "relation": "contains",
      "feature": "某某小区"
    }
  ],
  "source_id": "公告编号",
  "effective_date": null
}
```

后端求解：

\[
P^*=\arg\min_{P\in\mathcal P}
\left[
\sum_i w_i\,v_i(P)+\lambda L(P)
\right]
\]

其中：

- \(\mathcal P\)：由真实道路、水系、AOI 边缘生成的候选面集合。
- \(v_i(P)\)：违反某条文字约束的代价。
- \(L(P)\)：边界复杂度或偏离地理要素的惩罚。

这是推荐的工程目标函数，并非某篇论文原公式的复述。

**长沙裁决：优先研究，部分覆盖。**

特别需要防止一种语义错误：天心区的学区四至首先定义的是**学校招生范围**。只有公告进一步明确某社区与该范围的关系，才能将它作为社区范围证据。

学区公告可以验证文本转空间约束的算法是否可用，但不能直接当作社区真值。

---

### 方法族 3：遥感 / 影像 → 多边形

这个方向技术非常成熟，但必须特别警惕研究对象错位：**遥感能够观测物理边界，却不一定能够观测行政管理边界。**

| 代表文献 | 年份、出处 | 输入 → 输出及方法 | 局限 |
|---|---|---|---|
| [U-Net: Convolutional Networks for Biomedical Image Segmentation](https://arxiv.org/abs/1505.04597) · V | 2015，MICCAI | 图像与像素标签 → 分割掩膜；编码器、解码器、跳跃连接 | 基础分割架构，需要对应目标的训练标签 |
| [LoveDA: A Remote Sensing Land-Cover Dataset for Domain Adaptive Semantic Segmentation](https://zenodo.org/records/5706578) · V | 2021，NeurIPS Datasets and Benchmarks | 城乡遥感影像 → 土地覆盖分类；城乡跨域学习 | 土地覆盖类别并非行政区域类别 |
| [Advances on the Global Human Settlement Layer by joint assessment of Earth Observation and population survey data](https://doi.org/10.1080/17538947.2024.2390454) · V | 2024，International Journal of Digital Earth | 遥感、人口调查 → 全球建成区、人口空间分布 | 可辅助居民点分区，不能确定行政归属 |

<Cite refs={["turn205556academia134","turn205556search15","turn205556search7"]}/>

免费公开数据可以从以下入口补充：

- [GHSL 全球建成区、人口与聚落数据](https://human-settlement.emergency.copernicus.eu/datasets.php)
- [GHSL 数据下载工具](https://human-settlement.emergency.copernicus.eu/downloadWizard.php)

<card gap={2}>
  <svg viewBox="0 0 340 145" width="100%">
    {#each [0,1] as j}
      <rect x={j*174+2} y="2" width="162" height="119" rx="5" fill="#94a3b8" fillOpacity=".1" stroke="currentColor" strokeOpacity=".15"/>
      <path d={`M${j*174+10} 67 L${j*174+157} 58 M${j*174+91} 8 L${j*174+72} 113`} stroke="#94a3b8" strokeWidth="5"/>
      {#each [[19,15,23,15],[47,16,17,28],[20,40,38,14],[106,15,40,30],[15,85,20,21],[45,80,15,33],[96,78,28,14],[133,80,22,27],[100,98,25,15]] as a}
        <rect x={a[0]+j*174} y={a[1]} width={a[2]} height={a[3]} fill={j===0?"#64748b":"#64748b"} fillOpacity=".65" rx="1"/>
      {/each}
      {#if j===0}
        <path d="M13 9 H72 V55 H13 Z M99 9 H153 V51 H99 Z M9 74 H67 V117 H9 Z M88 70 H160 V117 H88 Z" stroke="#0d9488" strokeWidth="1.2" fill="#0d9488" fillOpacity=".13"/>
      {:else}
        <path d="M174 65 L253 64 L259 31 L338 35" stroke="#dc2626" strokeWidth="2" strokeDasharray="4 3" fill="none"/>
        <text x="267" y="53" fontSize="18" fill="#dc2626" fontWeight="bold">?</text>
      {/if}
    {/each}
    <text x="83" y="138" fontSize="11" textAnchor="middle" fill="currentColor">物理聚落边界：可观测</text>
    <text x="254" y="138" fontSize="11" textAnchor="middle" fill="currentColor">行政归属边界：未必可观测</text>
  </svg>
</card>

工程上可以训练或使用现成模型提取：

\[
\mathcal L=\mathcal L_{\mathrm{CE}}+
\lambda\mathcal L_{\mathrm{Dice}}
\]

输出建筑、水体、道路、绿地及居民点掩膜，将其作为社区分区的辅助特征。

还可以用多时相影像识别新增居民点、道路变化和城市扩张，发现可能已经过时的社区边界。

**长沙裁决：辅助路线可行，独立行政范围生成不可行。**

农村行政村的居民点可能相对独立，遥感的辅助价值较大；城区社区则经常共享连续建成区，即使把建筑物全部识别正确，也无法知道居委会的划分方式。

---

### 方法族 4：轨迹 / 人流 / 社会联系 → 多边形

| 代表文献 | 年份、出处 | 输入 → 输出及方法 | 局限 |
|---|---|---|---|
| [Redrawing the Map of Great Britain from a Network of Human Interactions](https://doi.org/10.1371/journal.pone.0014248) · V | 2010，PLOS ONE | 电话联系网络 → 社会联系区域；网络社区发现 | 得到社会互动区域，不是法定边界 |
| [Discovering Regions of Different Functions in a City Using Human Mobility and POIs](https://www.microsoft.com/en-us/research/publication/discovering-regions-of-different-functions-in-a-city-using-human-mobility-and-pois/) · V | 2012，ACM KDD | 出行记录、POI → 城市功能区；DRoF 主题模型 | 识别功能属性，不能直接识别社区身份 |
| [RoadRunner: Improving the Precision of Road Network Inference from GPS Trajectories](https://dspace.mit.edu/entities/publication/06fae416-fe73-4900-a35f-1954a0a59153) · V | 2018，ACM SIGSPATIAL | GPS 轨迹 → 道路网络；沿轨迹流重建连通关系 | 输出道路网络，并不直接输出区域面 |

<Cite refs={["turn369512search8","turn205556search2","turn369512search22"]}/>

一个典型实现是构建 OD 网络，以空间单元之间的人流量作为边权，最大化模块度：

\[
Q=\frac{1}{2m}\sum_{ij}
\left(A_{ij}-\frac{k_i k_j}{2m}\right)
\delta(c_i,c_j)
\]

<box border radius="lg" padding={3}>
  <svg viewBox="0 0 340 120" width="100%">
    <rect x="8" y="7" width="145" height="92" rx="6" fill="none" stroke="currentColor" strokeOpacity=".2"/>
    {#each [[25,20,60,35],[60,35,42,75],[25,20,42,75],[95,25,126,40],[126,40,112,78],[95,25,112,78],[60,35,95,25],[42,75,112,78]] as p,i}
      <path d={`M${p[0]} ${p[1]} L${p[2]} ${p[3]}`} stroke={i<3?"#0d9488":i<6?"#d97706":"#94a3b8"} strokeWidth={i<6?2.5:.7} fill="none"/>
    {/each}
    {#each [[25,20],[60,35],[42,75],[95,25],[126,40],[112,78]] as p,i}<circle cx={p[0]} cy={p[1]} r="5" fill={i<3?"#0d9488":"#d97706"}/>{/each}
    <path d="M159 53 H177 l-5 -4 m5 4 l-5 4" stroke="currentColor" fill="none"/>
    <path d="M189 8 H258 L247 98 H189 Z" fill="#0d9488" fillOpacity=".15" stroke="#0d9488"/>
    <path d="M258 8 H332 V98 H247 Z" fill="#d97706" fillOpacity=".15" stroke="#d97706"/>
    <text x="82" y="115" fontSize="11" fill="currentColor" textAnchor="middle">人流联系网络</text>
    <text x="260" y="115" fontSize="11" fill="currentColor" textAnchor="middle">功能联系分区</text>
  </svg>
</box>

**长沙裁决：当前 BLOCKED。**

你们没有手机信令、居民出行轨迹或社区工作人员巡查轨迹。普通 OSM 路网不包含实际人流量。

未来即使取得合法公开的出租车 OD 数据，它也更适合用来判断社区的功能联系和交通阻隔，不足以单独恢复居委会管辖范围。

如果数据本身是带社区 ID 的工作人员活动轨迹，则研究价值会显著提升，因为它直接包含归属语义。

---

### 方法族 5：图割 / 最优分区

这是现有数据下**最有把握完成全域空间分区**的方法族。

| 代表文献 | 年份、出处 | 输入 → 输出及方法 | 局限 |
|---|---|---|---|
| [Efficient regionalization techniques for socio-economic geographical units using minimum spanning trees](https://doi.org/10.1080/13658810600665111) · V | 2006，IJGIS | 相邻空间单元及特征 → SKATER 分区；最小生成树剪枝 | 分区由属性同质性决定 |
| [Regionalization with dynamically constrained agglomerative clustering and partitioning (REDCAP)](https://doi.org/10.1080/13658810701674970) · V | 2008，IJGIS | 空间邻接图与属性 → 连续空间分区；受约束层次聚类 | 无法自然获得行政身份 |
| [The Max-P-Regions Problem](https://doi.org/10.1111/j.1467-9787.2011.00743.x) · V | 2012，Journal of Regional Science | 空间单元、人口或面积阈值 → 最大数量的连续区域 | 区域数量由优化决定，不一定符合 D03 |
| [Fast Approximate Energy Minimization via Graph Cuts](https://dblp.uni-trier.de/rec/journals/pami/BoykovVZ01.html) · V（基本方法） | 2001，IEEE TPAMI | 节点标签代价及邻接代价 → 优化标签划分；图割与近似求解 | 普通图割不自动保证所有区域连通 |

<Cite refs={["turn205556search0","turn205556search1","turn205556search3","turn205556search5"]}/>

这里不应该直接对整个长沙画 Voronoi，而应先构造空间原子单元。

<card gap={2}>
  <svg viewBox="0 0 340 139" width="100%">
    {#each [0,1,2] as j}
      {#each Array.from({length:12},(_,i)=>i) as i}
        <rect x={j*114+5+(i%3)*33} y={6+Math.floor(i/3)*26} width="31" height="24" rx={j===0?1:3} stroke={j===2?([0,1,3,4].includes(i)?"#0d9488":[2,5,8].includes(i)?"#d97706":"#64748b"):"currentColor"} strokeOpacity={j===2?.9:.22} fill={j===2?([0,1,3,4].includes(i)?"#0d9488":[2,5,8].includes(i)?"#d97706":"#64748b"):"currentColor"} fillOpacity={j===2?.2:.035}/>
        {#if j===1}
          {#if i%3!==2}<path d={`M${j*114+20+(i%3)*33} ${18+Math.floor(i/3)*26} h33`} stroke="#64748b" strokeOpacity=".7"/>{/if}
          {#if i<9}<path d={`M${j*114+20+(i%3)*33} ${18+Math.floor(i/3)*26} v26`} stroke="#64748b" strokeOpacity=".7"/>{/if}
          <circle cx={j*114+





