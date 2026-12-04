# D3 4 省试点 — 构建与结构对照（2026-11-28）

**口径**：D3 门禁前置（WP3 回归 PASS）已满足后启动；bash+报告构建（同陕西模式，状态机未落地，后置硬化项）。

## 总览

| 省 | scope | T02 records | in-scope | excluded | unassigned | overlaps | fence area | area ratio | L3 |
|---|---|---|---|---|---|---|---|---|---|
| 上海市 | 310000000000 | 5,601 (1套) | 5,599 | 2 | 0 | 37（sliver-touch，总 5.9e-05 deg²） | 1.5342 deg² | 49.85%¹ | 16/16 |
| 天津市 | 120000000000 | 5,847 | 5,843 | 4 | 0 | 0 | 1.3353 deg² | 90.58%¹ | 16/16 |
| 海南省 | 460000000000 | 4,822 | 3,619 | 1,203 | 0 | 0 | 2.4671 deg² | 93.19% | 15/15 |
| 银川市 | 640100000000 | 2,947 | 361 | 2,586² | 0 | 0 | 0.6937 deg² | 100.44% | 6/6 |

¹ 沿海直辖市 OSM 区界含水（浦东/崇明/金山/奉贤/闵行/青浦/滨海/蓟州 边界横跨水域）——面积比口径不可比于北京 100.008%，需陆地掩膜/排除水域后另算
² 银川 excluded = 全省 T02 文件中其他 地级市（固原 909/中卫 782/吴忠 647/石嘴山 244）的村——符合 per-市 scope 行为，非 fence bug

## 逐市记录

### 上海市（shanghai-pilot-v1）
- **T02 候选 2 套**：1套（上海村社区界.shp, utf-8 clean, 5,601 街坊）vs 2套（上海村居边界WGS84.shp, GBK-mojibake header 但 record 区 utf-8, 7,255，标注"纠偏"）。**1套 为 canonical**——2套 fence 面积比 43.14%（更低），且 header 用 GBK 字节但 .cpg 声明 utf-8（data-quality 记录）。
- scope_l1_found=True（main part, 1.5342 deg²）→ stray cleanup 跑过；geojson 普陀区（0.00529 deg² ≈ 55 km²）/宝山区（0.03479 deg² ≈ 368 km²，vs 官方 ~271–352 km²，同量级）面积属正常范围，无同名泄漏
- 37 overlap 全是共边 sliver-touch（总 5.9e-05 deg²，等于 fence 的 0.004%）——数字化噪音，如实报、不裁剪、不放宽阈值
- **覆盖比 49.85% 归因：沿海直辖市 OSM 区界含水（浦东/崇明/金山/奉贤/闵行/青浦 边界横跨长江口/杭州湾/东海）**。fence 1.5342 deg² ≈ 16,200 km²（31°N 下），是上海官方 6,340 km² 的 ~2.5 倍；T02 村居并集 0.7648 deg² ≈ 8,080 km² 也已超官方陆地面积（本身含部分滩涂/水域）。**两边含水程度不同，比值与北京 100.008% 不可比（北京 = 0.01% 水域影响）。不把 49.85% 作为 T02 覆盖缺口的证据**——白皮书局限性段写「沿海直辖市 OSM 区界含水，面积比口径不可比，需陆地掩膜/排除水域后另算」。
- D03 上海 6,581 村 vs T02 5,601 in-scope（差 980）
- D03 L3 = 16 ✓，0 missing

### 天津市（tianjin-pilot-v1）
- scope_l1_found=True（main part, 1.3974 deg²）→ stray cleanup 跑过
- 0 overlaps / 0 unassigned / excluded 4
- area ratio 90.58%¹（北京 100.008% vs 天津 90.58%）——沿海水域口径不可比于北京，记录差距
- D03 天津 5,097 村 vs T02 5,843 in-scope（差 746）
- 16/16 L3 ✓

### 海南省 L2 补齐（haikou/sanya/sansha-pilot-v1，2026-11-28）

- 海口市（per-市 scope）：4/4 L3 ✓（秀英/龙华/琼山/美兰），scope_l1_found=True（main part 0.2198 deg²），0 overlaps，297 村，面积比 89.86%。**龙华区 0.02712 deg² ≈ 海口 ~300 km² @20°N**（非深圳龙华泄漏 — 对比 深圳龙华 ~176 km² ≈ 0.016 deg² 不叠加）
- 三亚市（per-市 scope）：4/4 L3 ✓（海棠/吉阳/天涯/崖州），scope_l1_found=True（main part 0.2113 deg²），0 overlaps，622 村，面积比 78.54%（略低）
- 三沙市：2/2 L3 ✓（西沙/南沙），scope_l1_found=False → stray cleanup 未跑；fence 2.65 deg²（海洋区域），**0 村 in-scope**——三沙为海洋群岛无 T02 村，fence 无实用意义，记录为边角 case
- 儋州市（儋州市 per-市 scope，2026-11-28 后续修复）：**l3_mode=self_as_unit**——D03 无 L3 子节点，按 L3=0 类处理：使用市自身 OSM AL=5 边界（area 0.3068 deg²）作为唯一 L3 单位（towns/streets by-design 不入 fence）。281 村 in-scope，0 unassigned，0 overlaps

### 海南省（hainan-pilot-v1）
- **OSM 未找到 AL=4/5 "海南省"** → scope_l1_found=False → stray cleanup 未跑（honest 记录；不影响 in-scope 验证，但 stray 边界未做清理——留作已登记待办）
- **D03 L2 结构缺口**：D03 海南下 level-2 = 海口市(4601, 4 区）/三亚市(4602, 4 区）/三沙市(4603)/儋州市(4604, 不设区级子节点），**不在本 scope 的 15 个直管市县里**。fence 只覆盖 15 直管市县 ≈ 28,700 km²（海南岛 ≈ 81%）；**excluded 1,203 = 海口/三亚/儋州 的村**
- **结论**：15 直管市县 = 15/15 PASS；海口/三亚/三沙/儋州 均已 per-市 scope 覆盖（海口/三亚 L2 普通，三沙 边角，儋州 self_as_unit）
- 0 unassigned / 0 overlaps
- D03 直管市县 2,262 村 vs T02 3,619 in-scope（差 1,357）——未核验来源，保持 UNVERIFIED

### 银川市（yinchuan-pilot-v1）—— D03 L2/L3 shape
- 宁夏回族自治区 D03 无 L3 直接挂 L1；分为 5 个地级市级 L2（银川/石嘴山/吴忠/固原/中卫）。**region scope 用当前 build_fence.py 跑不通**（0 L3 → union of empty → 异常），改为 **per-市 scope**（银川市 scope，与陕西市同形）
- 银川 L3 = 6 （兴庆/西夏/金凤/永宁/贺兰/灵武） 全部找到
- excluded 2,586 / 2,947（其他 地级市/区外 village，符合预期范围过滤行为）——银川 T02 自带 市名 字段，数 市名==银川市 的记录 = **365** vs 几何 in-scope **361**，差值 4 村（OSM 区界边界偏差/sliver，非区界泄漏）——**银川 6 区 OSM 完整性无重大缺口**
- D03 银川 591 村 vs T02 in-scope 361（T02 in-scope < D03）——未核验来源，保持 UNVERIFIED
- 0 overlaps / 0 unassigned / area ratio 100.44%

## 结构性结论

1. **流水线迁移成功**：沪/津/琼/银川 per-市 全跑通，0 unassigned / 3 scope（津/琼/银川）0 overlaps / 上海 37 sliver-touch
2. **D03 L2/L3 shape 不在当前 pipeline 范围**：宁夏 region scope 不支持（D03 只有 L2）——per-市 scope 是当前正确做法
3. **上海 T02 候选 2 套择**：1套 canonical；2套 数据质量更差（GBK-header 字节 + 49.85% → 43.14% 覆盖更低）
4. **覆盖/区比是诚实信号**：上海 49.85% 远低于北京 100.008%，天津 90.58%；**不静默修复**，如实写入
5. 状态机未落地（bash+报告，后置硬化项）；北京回归 PASS 仍是 D3 前置锚
6. **L3=0 类按类处理**（儋州/东莞/中山/嘉峪关 同构）：per-市 scope L3=0 → 使用市自身 OSM AL=5 边界作为唯一 L3 单位（self_as_unit），summary.json 标 l3_mode=self_as_unit。**不再单独一次性修补每个 L3=0 城市**

## 待办

- [ ] 是否用 per-市 scope 代替 region scope 作为宁夏/新疆等 D03 L2/L3 shape 的 pilot 做法——L-a decision（本报告不裁定）
- [ ] 海南/天津/银川 MATCH-DETAIL 未做（build_fence 仅产 geojson + summary，无 match 步骤）；如需，后续用 match_all.py 或类似逻辑逐市跑
- [ ] 三沙 scope 仍是边角 case（无村 in-scope，scope_l1=False）——若需做可填充 三沙-style 海洋区结构
- [ ] T02↔D03 匹配 UNVERIFIED 维持（WP2.5）

## 海南 L2 补齐结果对账

| scope | L3 | 村 in-scope | excluded | unassigned | overlaps | fence area | ratio | scope_l1 |
|---|---|---|---|---|---|---|---|---|
| 海口市 | 4/4 | 297 | 4525 | 0 | 0 | 0.2198 deg² | 89.86% | ✓ (0.2198) |
| 三亚市 | 4/4 | 622 | 4200 | 0 | 0 | 0.2113 deg² | 78.54% | ✓ (0.2113) |
| 三沙市 | 2/2 | 0 | 4822 | 0 | 0 | 2.65 deg² | 0% | ✗ False |
| 儋州市 | self_as_unit (AL=5) | 281 | 4541 | 0 | 0 | 0.3059 deg² | 95.02% | ✓ (0.3059) |
