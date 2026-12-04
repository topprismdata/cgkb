# WP3 北京回归门禁报告（2026-11-28）

**结论：PASS**（门禁已执行并通过，逐区一致）

## 门禁口径（与 frozen/beijing-baseline-v1/ 锚点一致）

参数化 `scripts/build_fence.py` 对北京重跑后，比对 `baseline-manifest.json` 的 anchor_metrics 与 16 区逐区数量。

## 输入校验

7/7 sha256 与 `frozen/beijing-baseline-v1/INPUT_SHA256SUMS` 一致：
`北京村界.shp`、`北京村界.dbf`、`D03/divisions.csv`、`D03/townships.csv`、`D03/villages_v1.json.gz`、`OSM t03-admin-boundaries.geojson`、`china-latest.osm.pbf`。
→ 输入与冻结基线同源；指标差异可归因于流水线。

## 结果（PASS）

| 指标 | frozen | new | 一致 |
|---|---|---|---|
| features_total | 8038 | 8038 | ✓ |
| level1 / level3 / level5 | 1 / 16 / 8021 | 1 / 16 / 8021 | ✓ |
| villages_valid / assignment | 100.0% / 100.0% | 100.0% / 100.0% | ✓ |
| overlaps | 0 | 0 | ✓ |
| villages_excluded (outside L1) | — | 0 | ✓ |
| fence_area_deg2 | 1.7350081732326912 | 1.7350081732326912 | ✓ byte-identical |
| village_area_deg2 | 1.7351500872480983 | 1.7351500872480983 | ✓ byte-identical |
| village_area_ratio_pct | 100.00817944362433 | 100.00817944362433 | ✓ byte-identical |
| 16 区逐区村数 | 8021 总计 | 8021 总计（逐区一致） | ✓ |

16/16 区逐区对齐：西城/东城/大兴/房山/朝阳/通州/密云/顺义/海淀/延庆/怀柔/昌平/石景山/平谷/门头沟/丰台 — 全部一致。

## 修复过程（门禁首测实际 FAIL → 根因 → 修复）

1. **bug：`load_osm_boundaries` 默认 `min_al=5`** —— 北京 AL=4（直辖市）被滤除 → `scope_l1=None` → stray cleanup 完全跳过 → 同名外 provinces 的 AL=6 区（通州区+0.194 deg² 来自云南、朝阳区+0.032 deg² 来自内蒙古、西城区+0.0115 deg² 来自河北安次/宝坻）全部进 fence。实测 fence 面积 1.9723 vs frozen 1.7350（+13.7%）。
2. **修复一：`min_al=5 → 4`**（含 AL=4）。
3. **修复二：scope_l1 用 main part（最大 part）构建**，与 `fix_bj_stray.py` 冻结约定一致（全 union 会保留河北 0.0115 deg² 残余部件）。
4. **修复三：村归属容差与 `fix_bj_stray.py` 对齐**——前一次用 `buffer(1e-5)`，冻结用 `buffer(1e-4)`；4 区 ±1-2 村差异即此来源，对齐后 16/16 区一致。

冻结基线未触碰。修复保留于参数化流水线 `build_fence.py`。

## 2026-11-28 后置

- 10 陕西市 fence 用修复后的流水线重建（pre-fix 备份在 `build-output/_pre-fix-20261128/`）：features/村数不变、0 overlaps/0 unassigned、面积比 99.2–101.0%；唯一面积变化西安 0.98695→0.98655（main-part cleanup 剔除小卫星部件，符合冻结约定）。
- D3 门禁前置（WP3 回归通过）**现已满足**。
