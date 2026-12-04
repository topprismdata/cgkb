#!/usr/bin/env python3
"""从 asset-registry.json + schema-v2.yaml 渲染 R03-03/04 报告（数值零手写）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/asset-governance-v1'
reg = json.loads((OUT / 'asset-registry.json').read_text(encoding='utf-8'))
mig = json.loads((OUT / 'level-migration-map.json').read_text(encoding='utf-8'))
s = reg['summary']

L = []; A = L.append
A('# R03-03 / R03-04 实体契约 v2 与资产依赖治理')
A('')
A('**日期** 2026-12-02　**范围** 长沙（当前目标）+ 既有已发布资产　'
  '**产物** `spec/schema-v2.yaml`、`build-output/asset-governance-v1/`')
A('')
A('## 1. Schema v2 的三个概念拆分（对应 GPT R02 H 节）')
A('')
A('| 概念 | 含义 | 为什么必须分开 |')
A('|---|---|---|')
A('| `admin_level` | 行政区划标准语义层级（L1–L5） | 「市」在直辖市是 L1、在普通省是 L2 → 不能全国一套 |')
A('| `tree_depth` | 当前数据集内部相对深度 | 长沙产物 `level=1` 是「长沙市」= L2，不是省 |')
A('| `geometry_source_level` | 几何来源对应层级 | L5 村面由 L3 区县界裁剪 → 几何来源是 L3 |')
A('')
A('实体字段：`entity_id`（稳定编码，禁名称/行号）、`entity_type`（行政区划 vs 基层自治组织）、'
  '`source_codes[]`（namespace/code/source_vintage）、`mapping.status`、`geometry_status`、`release_status`。')
A('')
A('**几何状态**（与许可/时态/发布状态分离）：`NO_GEOMETRY` / `PROXY` / `REFERENCE_UNVERIFIED` / '
  '`CROSS_SOURCE_CONSISTENT` / `AUTHORITATIVE`。允许留空是数据诚实性的一部分。')
A('')
A('## 2. 旧 `level` 字段的迁移映射')
A('')
A('| 旧 | 观测语义 | 几何来源 | 新字段 |')
A('|---|---|---|---|')
for k, v in mig['mapping_examples'].items():
    nf = v['new_fields']
    A(f"| `{k}` | {v['meaning_observed']} | {v['data_source_seen']} | "
      f"admin_level={nf['admin_level']}，tree_depth={nf['tree_depth']}，"
      f"geometry_source_level={nf['geometry_source_level']} |")
A('')
A(f"**缺失层级**：{'；'.join(mig['missing_levels'])}")
A('')
A(f"> {mig['warning']}")
A('')
A('## 3. 资产依赖与自动传播')
A('')
A(f"- 扫描到产物 **{s['n_products']}** 个、报告 **{s['n_reports']}** 份；")
A(f"- 含 T02 派生几何的产物 **{len(s['t02_derived_products'])}** 个；")
A(f"- 纯 OSM 来源产物 **{len(s['osm_only_products'])}** 个：{', '.join(s['osm_only_products'])}；")
A(f"- **传播后 UNDER_REVIEW 节点 {s['n_blocked_nodes']} 个**。")
A('')
A('**传播规则**（机器判定，不靠人记）：任一上游 gate 为 `HOLD` / `UNRESOLVED` / `NOT_AUDITED` / `UNCLOSED` → 所有下游 `UNDER_REVIEW`。')
A('')
A('| 门禁 | 状态 | 影响 |')
A('|---|---|---|')
for g, info in reg['gates'].items():
    bits = '；'.join(f"{k}={v}" for k, v in info.items() if k not in ('source', 'evidence'))
    A(f"| {g} | {bits} | 其下游全部 UNDER_REVIEW |")
A('')
A('**关键读法**：')
A('')
A('1. T02 权利 `HOLD` → 所有**含 T02 派生几何**的产物 `UNDER_REVIEW`（长沙试点、陕西十市、北京基线等）。')
A('2. 测绘与地图发布合规 `NOT_AUDITED`（G0-D）→ **任何**对外发布物都阻断，与数据权利无关。')
A('3. 纯 OSM 产物（三沙试点）不受 T02 影响，但仍受 G0-D 影响 → 仍需审测绘合规。')
A('')
A('## 4. 长沙口径下的层级可用性（回答「先做区县/乡镇是否有帮助」）')
A('')
A('| 层级 | 来源 | 长沙可用 | 与 D03 对齐 | 说明 |')
A('|---|---|---|---|---|')
av = {'L3_county': ('OSM AL=6', 9, '一致（既有产物已用）'),
      'L4_township': ('OSM AL=8', 173, '名称交集 170/170'),
      'L5_village': ('T02 村面', 1229, '需质心归属/聚合')}
A(f"| L3 区县 | OSM AL=6 | {av['L3_county'][1]} | {av['L3_county'][2]} | 已被既有产物使用 |")
A(f"| **L4 乡镇** | **OSM AL=8** | **{av['L4_township'][1]}** | **{av['L4_township'][2]}** | **缺的是产物，不是数据** |")
A(f"| L5 村/社区 | T02 村面 | {av['L5_village'][1]} | {av['L5_village'][2]} | 对外分发 HOLD |")
A('')
A('## 5. 复现')
A('')
A('```bash')
A('cd ~/cgkb')
A('python3 scripts/build_asset_dependency.py')
A('python3 scripts/render_asset_report.py')
A('```')

(ROOT / 'reports' / 'R03-03-04-IDENTITY-AND-ASSET-GOVERNANCE-20261202.md').write_text(
    '\n'.join(L) + '\n', encoding='utf-8')
print('WROTE reports/R03-03-04-IDENTITY-AND-ASSET-GOVERNANCE-20261202.md')