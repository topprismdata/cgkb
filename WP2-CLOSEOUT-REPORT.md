# WP2 收尾报告 — 实体标准化（2026-11-28, L-b）

**授权**：L-a 裁决 D1（全计划批准）+ 2026-11-28 "继续" 推进 WP2。
**门禁判定**：**PASS（限定范围）** — 实体映射交付完成；几何/实体匹配项列为待处理，不得静默修复。

## 交付物（GPT 方案 §7 WP2 四项 ✓ + 1 未完成项）

| 方案要求 | 落点 | 状态 |
|---|---|---|
| administrative-unit-schema.md | `administrative-unit-schema.md` | ✅ 完成（本次追加：特殊地形枚举 + town 主信源约束）|
| national-hierarchy.jsonl | `national-hierarchy.jsonl`（3,214 实体）| ✅ 完成 |
| village-township-mapping.jsonl | `village-township-mapping.jsonl`（604,626 条）| ✅ 完成 |
| mapping-conflicts.jsonl | `mapping-conflicts.jsonl`（3,287 条）| ✅ 完成 |
| 村级实体与 T02 几何匹配关系 | — | ❌ 未完成（需要独立几何匹配任务）|

## 关键事实验证（实测）

1. **34 个省级实体**（±台湾=33 进 T02）：直辖市 4（省下市辖逻辑区）、自治区 5、省 22、特别行政区 3
2. **333 个市级实体 + 2,847 县级实体**（应用于 T02 范围内）
3. **`code[:9] ≠ town` 20.0%（121,232/604,626）** — WP1 验证的诊断成立；WP2 以 town 为主
4. **`broken_town_unresolvable` 3,287 条**（绝大部分可定位 — 集中在山西/新疆/海南/西藏），列入 mapping-conflicts.jsonl
5. **特殊层级**：直辖市（16+16+16+37 下条 level-3）、新疆（14 level-2 + 13 level-3 特殊分布）、台湾/香港/澳门不属村界口径
6. **T02 ↔ D03 匹配未完成**：T02 几何（街坊编号 vs 名称）与 D03 编码层（name/town/type）天然不直接对应；WP2 不做静默强行匹配

## 待处理项（WP3 前必须处理）
- [ ] T02 ↔ D03 几何匹配关系（专人+专项）
- [ ] 新疆 level-2/3 结构核对
- [ ] 数量三角核对（2,847/2,827/2,840）
- [ ] 直辖市下 level-3：重庆 37 条结构核对（区+县+市级市在一起？）

## 移交 WP3（流水线全国化）
- village code 结构不可信；仅 town/name/county 信源
- GBK fallback 必须内置于 pipeline（T02 源）
- 直辖市/自治区/特别行政区的特殊形态需要 pipeline 分支处理
