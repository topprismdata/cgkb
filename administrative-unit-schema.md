# 统一实体 Schema v1（WP2, 2026-11-28）

基于 GPT 方案 §7 WP2 + WP1 审计实测结果。**不可为省时静默修复冲突**——所有冲突单列。

## 实体类型与层级

| level | 类型 | 字段 | 说明 |
|---|---|---|---|
| 1 | 省/直辖市/自治区/特别行政区 | `code/name/parent_code=null/special_class/in_scope_t02` | 34 个实体（±台湾） |
| 2 | 市级（普通省份） | `code/name/parent_code/special_class=null/in_scope_t02` | 333 个实体（特省/直辖市下的 市 或 州）|
| 3 | 县级 | `code/name/parent_code` | 2,847 个实体（含直辖市下的市辖区）|
| 4 | 乡镇 | `code(9-char)/name/county_code` | 38,749 个（D03）；**派生层**，非几何围栏 |
| 5 | 村/社区 | `code(20-char)/name/type/town_code/county_code` | 604,626 个（D03），与 T02 几何的匹配待正式处理 |

## 关键约束

### 1. 归属必须以 `town` 字段为主，`code[:9]` 不作归属依据
- 实测：`code[:9] == town` 的记录为 483,394/604,626（80.0%）；`code[:9] != town` 为 121,232（20.0%，多数在海南/广西/四川/云南等省）
- town 字段能解析到 townships.csv 的为 601,338（99.5%）；未解析的 3,287 个需单列（见 mapping-conflicts.jsonl）

### 2. 特殊地图形态（枚举为先，生产后）
| special_class | 数量 | 省级下的 level 2 | 示例 |
|---|---|---|---|
| 直辖市 | 4 | 无（省下市辖逻辑） | 北京 16、天津 16、上海 16、重庆 37 个 level-3 |
| 自治区 | 5 | 有（地级市+自治州） | 新疆 14 level-2 + 13 level-3（特殊分布，结构待核对）|
| 省 | 22 | 有 | 内蒙 12、广西 14、西藏 7、宁夏 5 等 |
| 特别行政区 | 3 | —（T02 口径异常） | 台湾 / 香港（选区统计区）/ 澳门（堂区统计区）——不在 T02 村界口径 |

### 3. 数据源分工
| 层级 | 唯一权威源 | 备注 |
|---|---|---|
| L1/L2/L3 | D03 divisions.csv | 编码层（无几何；几何用 OSM/T02）|
| L4 | D03 townships.csv + villages_v1.json.gz 的 town 字段 | **派生层，不建几何围栏**；L-a 裁决 D4：衍生输出必须 `derivation=code-based` |
| L5 | D03 villages_v1.json.gz | 编码层（name/town/type）；几何级对应 T02 |
| 几何 | T02（村界）/ OSM（省/区）/ D03 不提供几何 | 本层不以 D03 几何为准 |

### 4. T02 ↔ D03 匹配（WP2 的独立项，未完成）
- 两者天然不同源：T02 是 shapefile（街坊编号 vs 名称），D03 是编码层；**不支持 name 匹配**（WP1 实测过北京样本）
- T02 几何匹配（精确匹配）：需要额外的几何对接脚本——WP2 未完成该项；映射文件以 D03 编码层为权威，T02 匹配标记为 `UNVERIFIED`

## 映射状态判定（WP2 实测）

| status | 定义 | 数量 |
|---|---|---|
| `valid` | town 解析到 townships.csv 的乡镇 | 601,338 |
| `valid_town_missing_code` | town 解析成功，village `code=None` | 1 |
| `broken_town_unresolvable` | town 不在 townships.csv（结构错误/过时编码） | 3,287 |
| `broken_town` | town=None（占位） | 0 |

`mapping-conflicts.jsonl` 含 3,287 个 `broken_town_unresolvable` 记录（不含 `valid_town_missing_code` 1 条）。

## 待处理（WP2 收尾签字前）
- [x] national-hierarchy.jsonl（3,214 实体）
- [x] village-township-mapping.jsonl（604,626 条）
- [x] mapping-conflicts.jsonl（3,287 条）
- [x] administrative-unit-schema.md（本文件）
- [ ] T02 村界 ↔ D03 村/社区 几何匹配关系（待独立匹配任务）
- [ ] 新疆 level-2/3 结构核对（特殊分布）
- [ ] 数量三角核对（divisions 2,847 vs townships 2,827 vs villages 2,840）
- [ ] 直辖市下 level-3 重庆市 37 条结构核对（可能含县级市）
