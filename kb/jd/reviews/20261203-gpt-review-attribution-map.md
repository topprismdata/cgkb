# GPT 复核裁决 · 空间归属稳定性地图(2026-12-03)

**日期** 2026-12-03
**线程** CGKB Round 2 线程(第四投送,同线程)
**投送包** 空间归属稳定性地图(P0-1,R03 验收合同 v2 G08)
**裁决** ACCEPTED_WITH_AMENDMENTS

## 一、总体裁决
研究交付接受;统计口径需补正。上一轮只能知道六个 seed 产生不同社区面,本轮有了 15,161 个空间单元的六次归属记录,从单纯社区面积波动转向整个研究区域的空间归属不确定性。

核心判断:锚点可以保持稳定,但不能保证锚点之间的土地归属稳定。这不是 E3 IoU 问题的重复,而是独立新发现。

## 二、必须先处理的数据口径问题(统计账本)
1. 四类分类定义需要补充:6-0=UNANIMOUS;5-1=CONTESTED_MAJORITY;4-2=CONTESTED_MAJORITY;3-3=CONTESTED_TIE(新增);3-2-1/2-2-2/2-2-1-1=CONTESTED_PLURALITY;1-1-1-1-1-1=SPLIT_ALL_DISTINCT。
2. 未赋值不能自动算作社区类别一致性;六次都未赋值 → UNASSIGNED_STABLE(独立类别);5次未赋值、1次有标签 → 单独分类。
3. 统计账本冲突:9359+5377+425=15161 已覆盖全部单元,而未赋值 175 又单独报告 → 已修正(勘误第 7 块)。
4. 面积口径:同时报告已赋值分母(14,986 单元 / 263.839 km²)与完整研究区分母(15,161 单元 / 270.881 km²)。
5. 类别数量和面积占比不混用;每个类别同时报告单元数、面积、占已赋值面积比例、占完整研究区面积比例。
6. 裁决:分类框架 CONDITIONAL PASS;统计闭合性 PARTIAL。

## 三、37.97% 争议面积与 246/246 锚点保持构成什么新证据
构成独立的新证据,是本轮最重要的研究发现:模型可以稳定识别锚点自身类别,但锚点之间的空间单元分配仍有相当随机敏感性。这不是单一社区偶发案例,而是整个研究区可测量的结构性现象。

但限制:37.97% 不是 37.97% 的真实边界错误率;它表示六次独立训练中已赋值单元未获得六次一致标签的面积比例。62.03%(原始)/ 59.43%(修正后)的完全一致区域也不能直接称为正确区域。

引入两个术语:
- 归属稳定性(Attribution Stability):不同训练运行中空间单元的社区标签一致程度
- 归属真实性(Attribution Validity):空间单元被分配给的社区是否符合真实管辖关系(本轮未建立)

新问题:175 个未赋值单元六次完全相同 → 未赋值可能来自数据覆盖/图构建/空间规则,而非训练随机性。三种状态:稳定归属 / 随机争议 / 稳定缺失(第三类尤其值得单独研究)。

## 四、R03 验收合同 v2 · G08 改判
G08 从 PENDING 改为 MEASUREMENT COMPLETE WITH SCOPE LIMIT。

- 六次标签数据:PASS
- 15,161 单元稳定性分类:统计口径待修正
- 争议面积测量:PASS WITH SCOPE LIMIT
- 锚点保持测量:PASS
- 真实归属正确性:NOT ESTABLISHED

G08 可关闭测量任务,不能关闭生产发布。G08 定义正式更新为(见报告):
- status: MEASUREMENT_COMPLETE_WITH_SCOPE_LIMIT
- pending: category_accounting_reconciliation / vote_pattern_exhaustiveness / pairwise_geometry_stability
- prohibited: majority_vote_boundary_release / interpreting_stability_as_accuracy / deriving_production_thresholds_from_six_seeds

λ=0.0 与 λ=1.0 必须使用相同单元和面积加权定义进行正式比较(已修正)。

## 五、下一步 P0 任务排序(调整)
01 锚点独立核验 + CRS 门禁(最高优先级)
02 1,476 个面实例拓扑与互斥检查(第二优先级)
03 3,690 组两两几何 IoU(第三优先级)

3,690 组对照应额外输出:Pairwise IoU median / min / Symmetric Difference Area / Area CV / Boundary Distance / Anchor Preservation / Consensus Core Ratio(六次输出面的交集为稳定核心,并集为观察范围,R=Area(C)/Area(U))。

## 六、研究资产建议(P1,暂不执行)
1. SpatialUnit 归属不确定性资产(unit_id / geometry / area / attribution per seed / vote_signature / stability_score / evidence)
2. 社区竞争关系图(无向加权图,节点=社区,边=竞争对,边权=争议面积;验证不确定性是否集中于少数团簇)
3. 不确定性与输入证据的关系(Anchor Density / Distance / HMO / Graph Structure;只做关联分析,不宣称因果)

## 七、正式裁决与下一轮执行指令
R03 · Attribution Stability Milestone:研究交付接受。
- 已完成:六个 seed 空间单元标签归档;15,161 单元归属稳定性地图;246 锚点跨 seed 保持检查;争议单元及争议面积统计;重点社区和竞争社区对识别;禁止多数投票直接发布的治理声明
- 待完成:分类账本与未赋值单元对账(已修正);CRS 及锚点独立核验;1,476 几何实例拓扑检查;3,690 几何稳定性对照;竞争关系图和不确定性来源分析

执行指令(P0-2):
一、接受成果(六个 seed λ=1.0 15,161 单元归属稳定性研究;246/246 锚点保持;37.97% 争议面积为描述性统计,禁止解释为真实边界错误率;共识标签仅用于诊断)
二、必须先修正的统计口径(已修正:账本 / UNASSIGNED_STABLE / 3-3 平局 / 两分母 / 相对跨度公式与 p90 解释 / 73/246 面积 vs 79/246 单元分开报告 / λ=0 与 λ=1 同分母)
三、P0 执行顺序:P0-A CRS 门禁与锚点独立核验 → P0-B 1,476 面实例拓扑及互斥检查 → P0-C 246 社区 × 15 组 = 3,690 组
四、P1:SpatialUnit 归属不确定性资产;社区竞争关系图;不确定性与锚点密度/距离/HMO/图结构关系(只做关联)
五、验收原则:研究测量完成 ≠ 生产门禁通过;归属稳定 ≠ 归属正确;锚点保持 ≠ 锚点身份正确;六次观测范围 ≠ 统计置信区间;所有指标保留 seed/run_id/输入哈希/计算口径

本轮 G08:MEASUREMENT COMPLETE WITH SCOPE LIMIT。生产发布继续 HOLD。

## 八、最后一个研究判断
锚点全部保持、全局类别数量完全稳定,但仍有接近 38% 的已赋值面积在六次训练中发生归属变化。这说明问题可能不只是锚点数量不够,还涉及空间归属是否可识别、不同社区之间是否存在足够强的区分证据、模型是否具有稳定的空间决策机制。

不建议现在更换 GCN,不建议直接引入更复杂的模型。先完成三个 P0。
