# R03-03 / R03-04 实体契约 v2 与资产依赖治理

**日期** 2026-12-02　**范围** 长沙（当前目标）+ 既有已发布资产　**产物** `spec/schema-v2.yaml`、`build-output/asset-governance-v1/`

## 1. Schema v2 的三个概念拆分（对应 GPT R02 H 节）

| 概念 | 含义 | 为什么必须分开 |
|---|---|---|
| `admin_level` | 行政区划标准语义层级（L1–L5） | 「市」在直辖市是 L1、在普通省是 L2 → 不能全国一套 |
| `tree_depth` | 当前数据集内部相对深度 | 长沙产物 `level=1` 是「长沙市」= L2，不是省 |
| `geometry_source_level` | 几何来源对应层级 | L5 村面由 L3 区县界裁剪 → 几何来源是 L3 |

实体字段：`entity_id`（稳定编码，禁名称/行号）、`entity_type`（行政区划 vs 基层自治组织）、`source_codes[]`（namespace/code/source_vintage）、`mapping.status`、`geometry_status`、`release_status`。

**几何状态**（与许可/时态/发布状态分离）：`NO_GEOMETRY` / `PROXY` / `REFERENCE_UNVERIFIED` / `CROSS_SOURCE_CONSISTENT` / `AUTHORITATIVE`。允许留空是数据诚实性的一部分。

## 2. 旧 `level` 字段的迁移映射

| 旧 | 观测语义 | 几何来源 | 新字段 |
|---|---|---|---|
| `level=1` | 地级市（L2） | OSM union of district geoms | admin_level=L2_PREFECTURE，tree_depth=1，geometry_source_level=L3_COUNTY |
| `level=3` | 区县（L3） | OSM AL=6 | admin_level=L3_COUNTY，tree_depth=3，geometry_source_level=L3_COUNTY |
| `level=5` | 村/社区（L5） | T02 村面 | admin_level=L5_VILLAGE_COMMUNITY，tree_depth=5，geometry_source_level=L5_VILLAGE_COMMUNITY |

**缺失层级**：L1_PROVINCE（省，无产物）；L4_TOWNSHIP（乡镇，无产物；OSM AL=8 可补）

> 该映射以普通地级市数据集为例，不得机械推广到直辖市/省直辖县级单位/撤并地级市

## 3. 资产依赖与自动传播

- 扫描到产物 **23** 个、报告 **22** 份；
- 含 T02 派生几何的产物 **22** 个；
- 纯 OSM 来源产物 **1** 个：build-output/sansha-pilot-v1；
- **传播后 UNDER_REVIEW 节点 42 个**。

**传播规则**（机器判定，不靠人记）：任一上游 gate 为 `HOLD` / `UNRESOLVED` / `NOT_AUDITED` / `UNCLOSED` → 所有下游 `UNDER_REVIEW`。

| 门禁 | 状态 | 影响 |
|---|---|---|
| T02_village_geometry | rights=HOLD；internal_rights=UNRESOLVED；temporal=UNCLOSED；crs=LOCAL_RELATIVE_ALIGNMENT_ONLY | 其下游全部 UNDER_REVIEW |
| OSM_admin_boundaries | rights=OK_WITH_ODBL；temporal=OPEN；crs=WGS84_DECLARED | 其下游全部 UNDER_REVIEW |
| D03_catalog | rights=OK_WITH_CC_BY；temporal=VERSIONED_v0.3.0；crs=N/A | 其下游全部 UNDER_REVIEW |
| G0_D_survey_compliance | rights=NOT_AUDITED；temporal=N/A；crs=N/A | 其下游全部 UNDER_REVIEW |

**关键读法**：

1. T02 权利 `HOLD` → 所有**含 T02 派生几何**的产物 `UNDER_REVIEW`（长沙试点、陕西十市、北京基线等）。
2. 测绘与地图发布合规 `NOT_AUDITED`（G0-D）→ **任何**对外发布物都阻断，与数据权利无关。
3. 纯 OSM 产物（三沙试点）不受 T02 影响，但仍受 G0-D 影响 → 仍需审测绘合规。

## 4. 长沙口径下的层级可用性（回答「先做区县/乡镇是否有帮助」）

| 层级 | 来源 | 长沙可用 | 与 D03 对齐 | 说明 |
|---|---|---|---|---|
| L3 区县 | OSM AL=6 | 9 | 一致（既有产物已用） | 已被既有产物使用 |
| **L4 乡镇** | **OSM AL=8** | **173** | **名称交集 170/170** | **缺的是产物，不是数据** |
| L5 村/社区 | T02 村面 | 1229 | 需质心归属/聚合 | 对外分发 HOLD |

## 5. 复现

```bash
cd ~/cgkb
python3 scripts/build_asset_dependency.py
python3 scripts/render_asset_report.py
```
