### 方法族 6：层级约束传播

- [Regionalization with Dynamically Constrained Agglomerative Clustering and Partitioning (REDCAP)](https://doi.org/10.1080/13658810701674970)｜2008，IJGIS｜空间单元＋邻接关系→层次化连续分区｜不能确定真实社区归属。
- [The Max-p-Regions Problem](https://doi.org/10.1111/j.1467-9787.2011.00743.x)｜2012，Journal of Regional Science｜空间单元＋人口/面积阈值→约束分区｜原算法不保证指定社区数量及身份。
- [Spatial Interpolation Using Areal Features](https://doi.org/10.1111/gec3.12465)｜2019，Geography Compass｜父级统计量＋路网/建筑→细粒度空间分配｜只能提供分区权重，不能恢复行政边界。

### 方法族 7：多源代理分区融合

- [Areal Interpolation and Dasymetric Mapping Methods Using Local Ancillary Data Sources](https://doi.org/10.1559/152304010792194976)｜2010，Cartography and Geographic Information Science｜多个辅助空间数据源→空间属性重分配｜代理区与行政区不等价。
- [An Evaluation of Small Area Population Estimation Techniques Using Open Access Ancillary Data](https://doi.org/10.1111/gean.12012)｜2013，Geographical Analysis｜公开建筑等辅助数据→小区域人口估计｜只能提供人口约束。
- [Snorkel: Rapid Training Data Creation with Weak Supervision](https://doi.org/10.1007/s00778-019-00552-1)｜2019，VLDB Journal｜多个冲突弱标签→概率标签｜可迁移至学区、网格、服务区融合，但不是社区边界直接实证。

### 方法族 8：跨城市迁移 / 少样本 / 合成真值

- [Cross-city Landuse Classification of Remote Sensing Images via Deep Transfer Learning](https://www.sciencedirect.com/science/article/pii/S1569843223001826)｜2023，JAG｜源城市标签＋目标城市影像→目标城市分类｜土地利用可迁移，行政归属未必可迁移。
- [LoveDA: A Remote Sensing Land-Cover Dataset for Domain Adaptive Semantic Segmentation](https://arxiv.org/abs/2110.08733)｜2021，NeurIPS｜城乡双域数据→无监督域适应｜支持城乡迁移实验设计，不提供行政边界真值。
- [Cross-city Matters](https://www.sciencedirect.com/science/article/pii/S0034425723004078)｜2023，Remote Sensing of Environment｜跨城市多模态数据→语义分割｜可借鉴迁移框架，但不能消除行政边界标签缺失。

### 方法族 9：地名 / 知识图谱 / 政策文本

- [GeoTxt: A Scalable Geoparsing System for Unstructured Text Geolocation](https://doi.org/10.1111/tgis.12510)｜2019，Transactions in GIS｜非结构化文本→地名识别与定位｜主要解决位置而非边界。
- [Extracting Geographic Relations from Large Social Media Text Data](https://doi.org/10.1080/13658816.2025.2510419)｜2025，IJGIS｜文本→包含、隶属及空间关系｜关系正确不代表几何正确。
- [GeospatRE: Extraction and Geocoding of Spatial Relation Entities in Textual Documents](https://doi.org/10.1080/15230406.2023.2264753)｜2023，Cartography and Geographic Information Science｜地名＋空间关系→多边形区域｜依赖文本描述完整性和底图质量。

### 方法族 10：其他方向

- **多模型概率分割融合**：[STAPLE，2004](https://doi.org/10.1109/TMI.2004.828354)｜多个候选分割→概率边界｜共同系统性偏差无法消除。
- **遥感物理屏障识别**：[LoveDA](https://arxiv.org/abs/2110.08733)｜影像→道路、水体、建筑及土地覆盖｜只能识别物理边界候选。
- **时态地理知识推理**：[GeoNames Ontology](https://www.geonames.org/ontology/documentation.html)＋[地理文本研究综述，2026](https://doi.org/10.1080/13658816.2026.2629948)｜行政层级、历史地名及变更记录→继承与变更关系｜缺少历史几何时不能完整恢复边界。

## 表 A：方向 × 可行性

以长沙841个社区、现有数据、零采购、全自动为判定条件；未能找回上一条方法族1–4的准确标题，以下按技术方向暂归类。

| 方向 | 能否全量 | 能否部分 | 需要的新数据 | 能否自动评估 | 权利风险 | 优先级 |
|---|---|---|---|---|---|---|
| 1. 已有几何源整合 | 否 | 是 | 合法村/社区面 | 一致性 | 高 | P0 |
| 2. 四至文本重建 | 否 | 是 | 社区四至公告 | 文本约束 | 中 | P0 |
| 3. Voronoi/空间影响区 | 否 | 是 | 社区锚点 | 代理指标 | 低* | P1 |
| 4. GCN/空间分类 | 否 | 有条件 | 归属标签、参考面 | 参考面精度 | 中高 | P2 |
| 5. 图割/最优分区 | 仅代理面 | 是 | 身份锚点、约束 | 优化目标 | 低* | P1 |
| 6. 层级约束传播 | 仅代理面 | 是 | 可选人口数据 | 拓扑完整性 | 低* | P1 |
| 7. 多源代理融合 | 否 | 有条件 | 学区、网格等 | 来源一致性 | 中高 | P1 |
| 8. 迁移/合成真值 | 否 | 有条件 | 合法源域参考面 | 迁移实验 | 高 | P2 |
| 9. 地名/知识图谱 | 仅名录关系 | 是 | 公开政策文本 | 关系一致性 | 中 | P0 |
| 10. 其他辅助方法 | 否 | 是 | 影像、历史记录 | 稳定性 | 中 | P3 |

注：自动评估不等于真实边界精度验证；低*指算法新增权利风险较低，仍需审查底图许可、地图合规；T02维持对外分发 HOLD。

## 表 B：推荐组合

| 组合 | 覆盖层级 | 方法链 | 长沙最小实验 | 预期产出 | 天花板 |
|---|---|---|---|---|---|
| **A：证据驱动** P0 | 一级至五级 | 几何源＋政策文本＋知识图谱＋四至重建 | 9区县、170乡镇、一个街道公告 | 有证据的边界与归属图谱 | 公开证据覆盖率 |
| **B：约束推断** P1 | 五级 | 父级面＋路网/AOI＋锚点＋图割＋代理融合 | 112个有锚点社区，按父级分组 | 部分社区候选面、无锚点待定区 | 真实归属不可辨识 |
| **C：迁移学习** P2 | 五级 | T02参考面＋合成稀疏锚点＋GCN＋空间隔离测试 | 权利核准后，对匹配行政村做折外重建 | 输入密度—重建性能曲线 | 行政村向社区迁移未经证实 |

**一句总结：** 除寻找现成几何源外，实质上有五条技术路线——文本重建（受公告覆盖限制）、空间约束分区（受身份不可辨识限制）、多源代理融合（受代理偏差限制）、监督与迁移学习（受真值缺失限制）、知识图谱推理（受几何信息缺失限制）；没有任何一条已被证实能在长沙现有数据条件下全自动恢复841个社区的真实管辖边界。