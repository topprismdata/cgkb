# ANCHOR_COLLISION_LEDGER（2026-12-03）

**产物**：`build-output/changsha-pilot-v1/anchor-collision-ledger-v1.json`（sha256 `87e7f0fb706cf32e1b3f95a2e354cfc490030df0aee4fbe3b48070528498d4ef`）
**决策依据**：GPT 2026-12-03 独立裁决（方案 iv：接受现状+标注不可见；保留冲突记录+隔离受影响标签；不自行修正；不采用方案 i/ii/iii）
**d10**：无人工真值集；证据等级上限 C（old/street 同源高德 POI）

## 摘要
- 10 双占单元（20 锚点）：10 被覆盖锚点（空槽）+ 10 存活锚点（图标签）
- 10 空槽（label 槽无单元）：48=荷晏社区、146=中岭社区、154=史家坡社区、172=彩霞社区、224=新雨社区、227=麻塘桥社区、231=井湾子社区、232=香樟路社区、236=井圭路社区、241=井湘社区
- 麻塘桥（unit 10785）同时是 PATH_STREET_MISMATCH：**双队列**（identity_verification: NOT_ESTABLISHED / administrative_path_verification: FAILED / release_status: HOLD）

## 逐条记录

| 单元 | 丢失锚点（社区/槽/src/等级） | 存活锚点（社区/槽/src/等级） | 冲突标记 |
|------|------------------------------|------------------------------|----------|
| 10652 | 荷晏社区 43010201421620000005 / slot 48 / old / D | 恒达社区 43010201421620000006 / slot 49 / old / C | overwritten_by_other_anchor_in_same_unit |
| 268 | 彩霞社区 43010502021620000002 / slot 172 / old / D | 霞凝港社区 43010502021620000005 / slot 174 / old / C | overwritten_by_other_anchor_in_same_unit |
| 4882 | 中岭社区 43010501521620000005 / slot 146 / old / D | 楚家湖社区 43010501521620000007 / slot 148 / old / C | overwritten_by_other_anchor_in_same_unit |
| 9970 | 史家坡社区 43010501621620000006 / slot 154 / old / D | 前进社区 43010501621620000008 / slot 156 / old / C | overwritten_by_other_anchor_in_same_unit |
| 11596 | 井湘社区 43011100821620000013 / slot 241 / old / D | 井巷社区 43011100821620000010 / slot 238 / street / C | overwritten_by_other_anchor_in_same_unit |
| 10120 | 香樟路社区 43011100821620000004 / slot 232 / street / D | 德馨园社区 43011100821620000001 / slot 230 / street / C | overwritten_by_other_anchor_in_same_unit |
| 10785 | 麻塘桥社区 43011100621620000005 / slot 227 / street / D | 雨花亭社区 43011100621620000014 / slot 229 / old / C | path_street_mismatch + overwritten_by_other_anchor_in_same_unit |
| 14148 | 井圭路社区 43011100821620000008 / slot 236 / old / D | 融城苑社区 43011100821620000011 / slot 239 / street / C | overwritten_by_other_anchor_in_same_unit |
| 14142 | 井湾子社区 43011100821620000003 / slot 231 / street / D | 冯家冲社区 43011100821620000005 / slot 233 / street / C | overwritten_by_other_anchor_in_same_unit |
| 5356 | 新雨社区 43011100521620000009 / slot 224 / street / D | 芙蓉南路社区 43011100521620000007 / slot 222 / street / C | overwritten_by_other_anchor_in_same_unit |

## 状态（每个丢失锚点）
- `anchor_assignment_status: CONFLICTED`
- `graph_supervision_status: UNREPRESENTED`
- `release_status: HOLD`
- `reason: SAME_SPATIAL_UNIT_MULTI_COMMUNITY_ANCHORS`
- 存活锚点：`graph_supervision_status: REPRESENTED`，`release_status: HOLD`，与丢失候选建立关联（未改）

## 不可用为正式依据的事实
- 10 空槽 = 10 丢失锚点：`anchors kept 246/246` 是标签口径，不是锚点身份口径
- 不得据此宣称 "10 社区有围栏"；10 社区 GEOMETRY_GENERATED 不成立
