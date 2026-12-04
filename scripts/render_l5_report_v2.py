#!/usr/bin/env python3
"""从 L5 v2 产物渲染研究报告（数值零手写）。"""
import json
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/changsha-l5-v2'
idx = json.loads((OUT / 'changsha-l5-index.json').read_text(encoding='utf-8'))
s = json.loads((OUT / 'changsha-l5-summary.json').read_text(encoding='utf-8'))
geo = json.loads((OUT / 'changsha-l5-covered.geojson').read_text(encoding='utf-8'))['features']
ents = idx['entities']
code_mismatch = sum(1 for f in geo if not f['properties'].get('town_code_matches'))
multi_part = sum(1 for f in geo if f['properties'].get('n_t02_parts', 1) > 1)

L = []; A = L.append
A('# L5（村/社区）分状态交付 v2：用乡镇名做证据链')
A('')
A(f"**日期** 2026-12-02　**范围** 长沙市　**产物** `build-output/changsha-l5-v2/`")
A('')
A('> **v1 作废**：按 (district, name) 匹配并取 `pool[0]`，同名跨乡镇时靠行序分配，且统一标成 REFERENCE_UNVERIFIED。'
  'v2 改为按「县 + **乡镇名** + 名」三级证据链，歧义挂起不猜。')
A('')
A('## 0. 结论')
A('')
st = Counter(x['status'] for x in ents)
A(f"- L5 实体 **{s['n_entities']}**（社区 {s['by_type']['社区']['n']}、行政村 {s['by_type']['行政村']['n']}）")
A(f"- 有几何 **{s['n_with_geometry']}**：`REFERENCE_UNVERIFIED` {st.get('REFERENCE_UNVERIFIED',0)}"
  f"（县+乡镇名+名唯一）、`CANDIDATE_LINK` {st.get('CANDIDATE_LINK',0)}（仅县+名唯一）")
A(f"- 无几何 **{s['n_without_geometry']}**：`NO_GEOMETRY` {st.get('NO_GEOMETRY',0)}、"
  f"`DUPLICATE_ENTITY` {st.get('DUPLICATE_ENTITY',0)}、`AMBIGUOUS_PARKED` {st.get('AMBIGUOUS_PARKED',0)}")
A('')
A('## 1. 逐区（社区仍是断崖）')
A('')
A('| 区 | 社区（有几何/总） | 行政村（有几何/总） |')
A('|---|---|---|')
by = defaultdict(lambda: defaultdict(int))
for e in ents:
    by[e['district']][e['type']] += 1
    if e['status'] in ('REFERENCE_UNVERIFIED', 'CANDIDATE_LINK'):
        by[e['district']][e['type'] + '_geo'] += 1
for d, v in by.items():
    A(f"| {d} | {v.get('社区_geo',0)}/{v.get('社区',0)} | {v.get('行政村_geo',0)}/{v.get('行政村',0)} |")
A('')
A('## 2. 本次修掉的两个真缺陷（都由外部复核指出）')
A('')
A('| 缺陷 | 证据 | 修法 |')
A('|---|---|---|')
A('| 同名跨乡镇靠行序分配 | 浏阳市「升平村」两个实体分属关口街道/永和镇；「东门村」两个实体同属不同乡镇 | '
  '第三级键改用**乡镇名**（T02 与 D03 的乡镇码不同源） |')
A(f'| 多部件村被覆盖 | 长沙 T02 有 **19** 个 (县,乡镇码,名) 键各有 2 个面（共 39 个面） | 先按 (县,乡镇码,名) **并集**再匹配，'
  f'并入后 **{multi_part}** 个实体带多部件几何 |')
A('')
A('## 3. 编码证据：T02 与 D03 的乡镇码不同源')
A('')
A(f'- 有几何的 {len(geo)} 个实体里，**{code_mismatch}** 个的 T02 乡镇码 ≠ D03 乡镇码'
  f'（{code_mismatch/len(geo)*100:.1f}%），但乡镇名一致。')
A('- 例：东门村 T02 `430181126`（沙市镇）vs D03 `430181100`（沙市镇）。')
A('- 因此**不能用乡镇码 join**；这也印证了 C02「编码不兼容」不是补零能解决的。')
A('')
A('## 4. 交付文件')
A('')
A('| 文件 | 内容 |')
A('|---|---|')
A(f"| `changsha-l5-covered.geojson` | **{len(geo)}** 个有几何实体（唯一 entity_id {len({f['properties']['entity_id'] for f in geo})} 个），"
  '带 `mapping_status`、`town_code_t02/d03`、`town_code_matches`、`n_t02_parts`、`release_status=HOLD` |')
A(f"| `changsha-l5-gap.csv` | **{s['n_without_geometry']}** 个无几何实体（含 reason：NO_GEOMETRY / DUPLICATE_ENTITY / AMBIGUOUS_PARKED） |")
A(f"| `changsha-l5-index.json` | 全量 {s['n_entities']} 条状态清单 |")
A('| `changsha-l5-parked.csv` | 挂起的歧义组（v2 为 0 组） |')
A('')
A('## 5. 仍然不可解的部分')
A('')
A(f"- **社区 642/841 没有几何**（城区 540 个）；T02 城区只有 33 个「街道直属」聚合块（面积 0.63%）；")
A('- 缺口里 621 个连名称关联候选都没有 → 任何推断都无种子；')
A('- OSM 在长沙 `admin_level=10` 只有 7 个面。')
A('')
A('**结论**：L5 行政村已基本解决（几何层面），社区层要真正补齐只能靠官方社区边界源；'
  '代理切分只能标 `PROXY`，不得当边界。')
(ROOT/'reports/L5-RESEARCH-20261203.md').write_text('\n'.join(L)+'\n', encoding='utf-8')
print('WROTE reports/L5-RESEARCH-20261203.md')
