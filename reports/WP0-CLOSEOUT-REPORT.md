# WP0 收尾报告 — 全国项目基线冻结

- **日期**: 2026-11-27　**执行**: L-b　**授权**: L-a 裁决 D2（决策日志 D1–D5 同日生效）
- **门禁判定**: **PASS**（三项门禁逐条核验见下）

## 门禁核验

| 方案门禁（GPT 方案 §7 WP0） | 结果 | 证据 |
|---|---|---|
| 全部原始输入有哈希 | ✅ PASS | source-inventory.json：T02 33 zip（SHA256SUMS.txt 锚，33/33 复算 OK，49.7s）、D03 三表、OSM pbf+提取件全部带 SHA256 |
| 北京结果可复核 | ✅ PASS | frozen/beijing-baseline-v1/：SHA256SUMS 10/10 校验通过；baseline-manifest.json 含复现链（5 步）与回归锚数值 |
| 不修改 CGKB V1.0 及 G01–G10 | ✅ PASS | 本轮零改动冻结区；全部产物在 ~/cgkb 新增（append-only） |

## 交付物（GPT 方案 WP0 五项 → 实际落点）

| 方案要求 | 落点 | 说明 |
|---|---|---|
| baseline-manifest.json | `frozen/beijing-baseline-v1/baseline-manifest.json` | 10 文件哈希 + 7 输入哈希 + 回归锚 + 复现链 + 环境 |
| source-inventory.json | `source-inventory.json` | 5 源（T02/D03/OSM/JD-KB/基线）；T02 含 33 zip 逐项 + raw 检出 git commit `e606641b` |
| beijing-regression-baseline.json | 由 baseline-manifest.json 承担（同一事实，未造重复文件） | — |
| script-reuse-registry.json | `script-reuse-registry.json` | 5 脚本→全国化组件映射 + 3 类 Schema Adapter 需求 + L4 派生标签令 |
| national-project-plan.md | 方案正文即计划：`reports/source/GPT_REPLY_NATIONAL-PLAN_20261127.md` + 裁决日志 | 未造重复 |

## 关键事实（本轮实测）

1. **T02 33/33 zip SHA256 复算通过**（下载 7.8GB，完整无损）。
2. **raw 解压区是 git 检出**（commit `e606641bc0d6cc1c41588f14610550ec40a0563e`），33 省目录齐 + LICENSE/SCHEMA_MAPPING/metadata.json —— 溯源从「下载文件」升级到「上游 commit」。
3. D03: 3,215 divisions / 38,750 townships / 604,626 villages（2,840 县）。
4. 乡镇层令（D4）已固化进 script-reuse-registry：`derivation=code-based` 强制标签。

## 遗留与移交

- **未做（属 WP1，非 WP0）**: 33 省逐包解压审计（记录数/CRS/schema 普查）；WP0 只做了完整性（哈希）冻结。
- **下一步（按裁决顺序）**: WP1 数据审计（可开工）→ WP2 实体标准化 → WP3 流水线全国化（回归门禁=基线）→ **沪/津/宁/琼 4 省试点**（D3 门禁）→ 全量 33 省。
- 风险提示不变：T02 非官方口径；各省数据质量未知；OSM 残余部件他省大概率复现。
