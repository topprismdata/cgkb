# 北京回归基线冻结清单 (beijing-baseline-v1)

- **冻结时间**: 2026-11-27
- **冻结人**: L-b（执行负责人）
- **授权**: L-a 指示「先冻结北京回归基线」（2026-11-27），对应 CGKB-NATIONAL-5LEVEL-01 §1.3「北京试点作为冻结回归基线」前置项
- **冻结规则**: 本目录 append-only。任何文件不得修改；后续修订只能新增版本目录（beijing-baseline-v2…）。完整性以 `SHA256SUMS` 为锚。

## 内容

| 文件 | 说明 |
|---|---|
| `outputs/北京-five-level-fence.geojson` | 五级围栏主产物（WGS84）：1 省 + 16 区 + 8,021 村/社区 = 8,038 features |
| `outputs/北京-five-level-fence-gcj02.geojson` | GCJ-02 交付版本（同结构 8,038 features，公开算法 xyconvert 口径） |
| `outputs/北京-five-level-fence.html` | 独立无外链 SVG 地图（15.6MB） |
| `outputs/北京-five-level-fence.summary.json` | 面积/归属统计（北京 1.7350 deg² ≈ 16,325 km²；村面积比 100.008%） |
| `outputs/北京-five-level-fence-report.md` | 验证报告（几何结论 + 覆盖率 + 乡镇层限制说明） |
| `scripts/build_bj_fence.py` | 初版围栏构建（D03+T02+OSM 装载、质心归属） |
| `scripts/fix_bj_stray.py` | **残余部件清理（最终产物的事实来源）**：北京/西城区/白纸坊混入河北部件剔除，fence=16 区并集 |
| `scripts/build_bj_map.py` | 独立 HTML 地图构建 |
| `scripts/to_gcj02.py` | WGS84→GCJ-02 批量转换（公开标准算法） |
| `scripts/t02_dbf.py` | T02 DBF 读取助手（NaN 安全） |
| `SHA256SUMS` | 上列 10 文件的 SHA256（冻结锚） |
| `INPUT_SHA256SUMS` | 输入数据溯源哈希（不复制，原位封存） |

## 回归基线数值（验收锚，变更必须可解释）

| 指标 | 值 |
|---|---|
| features 总数 | 8,038 = 1(L1) + 16(L3) + 8,021(L5) |
| 村/社区构成 | 4,342 行政村 + 3,679 社区 |
| 村/社区有效率 | 8,021/8,021 = 100% |
| 村→区几何归属 | 8,021/8,021 = 100%（0 未归属） |
| 区内村重叠 | 0（STRtree 两两） |
| 16 区包含于市 fence | 16/16 = 100% |
| 北京市 fence 面积 | 1.7350 deg² ≈ 16,325 km²（16 区并集，已剔河北残余部件 0.0115 deg²） |
| 村总面积/fence | 100.008%（T02/OSM 平滑差异，可接受） |
| 乡镇层(L4) | **不在围栏内**：OSM AL=8 与 T02 村界不嵌套（昌平抽样 9.7% 完全落入单镇）；归属走 D03 编码派生 |
| 坐标系 | WGS84 主版本 + GCJ-02 公开算法版本（近似转换，非官方算子） |

## 输入溯源（INPUT_SHA256SUMS，原位封存于 /tmp，迁移时以哈希校验）

| 输入 | 角色 |
|---|---|
| `T02:北京村界.shp/.dbf` (8ff797…, f58a7d…) | L5 村/社区边界唯一来源（8,021 POLYGONZ WGS84；研究用途，非官方口径） |
| `D03:divisions.csv` (76dc63…) | 行政区划编码/名称（区级码与命名） |
| `D03:townships.csv` (8df997…) | 乡镇编码（L4 归属派生用） |
| `D03:villages_v1.json.gz` (70147c…) | 村级编码+town+type（L4/L5 属性派生） |
| `OSM:t03-admin-boundaries.geojson` (cc9190…) | L1/L3 边界（178,693 特征，AL=4/6/8/10，自 china-latest.osm.pbf 提取） |
| `OSM:china-latest.osm.pbf` (50e83c…) | OSM 上游原件（1.65GB） |

## 复现链（回归验证命令）

```bash
# 1) 初版构建（含内嵌校验打印）
python3 /tmp/build_bj_fence.py
# 2) 残余部件清理 + 摘要（最终 geojson 的事实来源；原地重写）
python3 /tmp/fix_bj_stray.py
# 3) 地图
python3 /tmp/build_bj_map.py
# 4) GCJ-02
python3 /tmp/to_gcj02.py
# 5) 与冻结基线比对（必须逐字节一致）
shasum -a 256 -c ~/cgkb/frozen/beijing-baseline-v1/SHA256SUMS
```

环境: Python 3.9.6, shapely 2.0.7, pyshp 3.1.9 (shapefile), macOS arm64。

## 已知限制（诚实登记）

1. L5 语义=包含判定；村界为 T02 研究口径，**不得声称国家统计局官方口径**。
2. GCJ-02 为公开近似算法，精度边界百米量级，不承诺官方算子一致性。
3. 乡镇层不做几何围栏承诺（数据不支持），仅提供 D03 编码归属关系。
4. OSM 残余部件问题为数据质量通病，全国流水线必须内建同类清理（GPT 方案 §4.2 已纳入）。
5. HTML 地图未做人工目视验收（DOM 验证通过：8,038 path、17 label）；几何正确性以 GeoJSON+验证数字为准。
