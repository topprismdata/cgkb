# /tmp → ~/cgkb 迁移记录（2026-11-28, L-b）

用户指令：项目资料**不得放在 /tmp**。2026-11-28 全量迁移完成。

## 目录映射

| 原路径（/tmp） | 新路径（~/cgkb） | 备注 |
|---|---|---|
| /tmp/cgkb-t02-dl/ | ~/cgkb/data/t02-dl/ | 33 个 T02 zip（7.8GB），SHA256SUMS.txt 内 |
| /tmp/cgkb-t02-raw/ | ~/cgkb/data/t02-raw/ | 33 省解压，git repo（e606641） |
| /tmp/cgkb-t01/ | ~/cgkb/data/t01/ | D03 原始（divisions/townships/villages 三表）+ OSM 源（china-latest.osm.pbf 1.65GB + t03-admin-boundaries.geojson 895MB）+ evidence + reports |
| /tmp/cgkb-bj/ | ~/cgkb/build-output/beijing-v1/ | 北京五级围栏工作产出（geojson/html/summary/report + gcj02 版） |
| /tmp/wp1-audit-raw.json | ~/cgkb/logs/wp1-audit-raw.json | WP1 审计原始记录 |
| /tmp/wp1-t02-audit.csv | ~/cgkb/logs/wp1-t02-audit.csv | WP1 审计 CSV |
| /tmp/t02_audit_missing_errors.log | ~/cgkb/logs/t02_audit_missing_errors.log | WP1 审计 GBK warn 日志 |

## 冻结基线的处理（重要）

- ~/cgkb/frozen/beijing-baseline-v1/ **未移动、未修改**（只读，哈希锚定）。
- 冻结脚本（build_bj_fence.py 等）内部仍引用 /tmp 路径——这是冻结物的既定状态（frozen 脚本不可编辑）。
  **WP3 全国化流水线不得复用它们的路径，必须实现参数化版本。**
- 北京 freeze 的 5 个产出在 ~/cgkb/frozen/beijing-baseline-v1/ 内（哈希锚定），build-output/beijing-v1 仅为工作副本。

## 仍可见的旧路径引用

冻结脚本中的 /tmp 路径是历史事实，不修复（frozen）。功能性代码全部在 WP3 新脚本中——见 ~/cgkb/scripts/。
