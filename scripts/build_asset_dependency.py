#!/usr/bin/env python3
"""R03-04：资产依赖图 + 发布状态清单 + 风险自动传播。

扫描仓库真实资产（不靠手写清单），建立：
    T02 原始数据 → 村级几何标准化 → 乡镇/区县/城市聚合面 → 已发布围栏 → 报告/白皮书引用

**传播规则（机器判定）**：任一上游门禁为 HOLD / UNRESOLVED → 所有下游资产自动 `UNDER_REVIEW`。

产物：
  build-output/asset-governance-v1/asset-registry.json
  build-output/asset-governance-v1/release-status.csv
  build-output/asset-governance-v1/level-migration-map.json
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/asset-governance-v1'

# ---------------- 上游门禁（来自 R02 裁决与 R03 产物；这是"事实输入"，不是人脑记忆） ----------------
GATES = {
    'T02_village_geometry': {
        'source': 'data/t02-raw/*（村界 shp）',
        'rights': 'HOLD',            # 对外分发 HOLD（整理者无法确认原始权利人）
        'internal_rights': 'UNRESOLVED',
        'temporal': 'UNCLOSED',      # G0-G 未闭合（2010–2022，多数约 2016）
        'crs': 'LOCAL_RELATIVE_ALIGNMENT_ONLY',  # 全国绝对 CRS 未证实
        'evidence': ['reports/G0-LICENSE-AND-CRS-AUDIT-20261202.md',
                     'reports/R03-01-COVERAGE-AUDIT-20261202.md'],
    },
    'OSM_admin_boundaries': {
        'source': 'data/t01/sources/OSM_raw/t03-admin-boundaries.geojson',
        'rights': 'OK_WITH_ODBL',    # 署名 + 派生库同 ODbL
        'temporal': 'OPEN',
        'crs': 'WGS84_DECLARED',
        'evidence': ['reports/G0-LICENSE-AND-CRS-AUDIT-20261202.md'],
    },
    'D03_catalog': {
        'source': 'data/t01/raw/D03/*',
        'rights': 'OK_WITH_CC_BY',    # 署名
        'temporal': 'VERSIONED_v0.3.0',
        'crs': 'N/A',
        'evidence': ['reports/G0-LICENSE-AND-CRS-AUDIT-20261202.md'],
    },
    'G0_D_survey_compliance': {      # 测绘与地图发布合规
        'rights': 'NOT_AUDITED',
        'temporal': 'N/A',
        'crs': 'N/A',
        'evidence': ['reports/G0-LICENSE-AND-CRS-AUDIT-20261202.md'],
    },
}

# ---------------- 扫描真实资产 ----------------
def scan_products():
    """扫描 build-output/*/ 下的产物，识别其层级与来源（从 geojson properties 读，不猜）。"""
    prods = []
    for d in sorted((ROOT / 'build-output').iterdir()):
        if not d.is_dir() or d.name.startswith('_'):
            continue
        gj = sorted(d.glob('*five-level-fence.geojson'))
        if not gj:
            continue
        p = gj[0]
        levels = {}
        sources = set()
        n = 0
        with open(p, encoding='utf-8') as f:
            data = json.load(f)
        for feat in data.get('features', []):
            pr = feat.get('properties') or {}
            lv = pr.get('level')
            levels[str(lv)] = levels.get(str(lv), 0) + 1
            src = str(pr.get('data_source') or '')
            if 'T02' in src:
                sources.add('T02_village_geometry')
            elif 'OSM' in src:
                sources.add('OSM_admin_boundaries')
            n += 1
        prods.append({'dir': str(d.relative_to(ROOT)), 'file': str(p.relative_to(ROOT)),
                      'bytes': p.stat().st_size, 'n_features': n,
                      'levels': levels, 'upstream': sorted(sources)})
    return prods


def scan_reports():
    rep = []
    for p in sorted((ROOT / 'reports').glob('*.md')):
        txt = p.read_text(encoding='utf-8', errors='ignore')
        deps = []
        if 'T02' in txt:
            deps.append('T02_village_geometry')
        if 'OSM' in txt:
            deps.append('OSM_admin_boundaries')
        if 'D03' in txt:
            deps.append('D03_catalog')
        rep.append({'path': str(p.relative_to(ROOT)),
                    'bytes': p.stat().st_size, 'upstream': sorted(set(deps))})
    return rep


# ---------------- 传播 ----------------
BLOCKING = {'HOLD', 'UNRESOLVED', 'NOT_AUDITED', 'UNCLOSED'}


def propagate(node_states, edges):
    """任一上游被阻断 → 下游 UNDER_REVIEW（迭代到不动点）。"""
    blocked = {k for k, v in node_states.items() if v == 'BLOCKED'}
    changed = True
    while changed:
        changed = False
        for up, down in edges:
            if up in blocked and down not in blocked:
                blocked.add(down)
                changed = True
    return blocked


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prods = scan_products()
    reps = scan_reports()

    # 节点：上游门禁 + 产物 + 报告
    nodes = {}
    for g, info in GATES.items():
        blocked = any(info.get(k) in BLOCKING for k in ('rights', 'internal_rights', 'temporal')
                      if k in info) or info.get('rights') in BLOCKING
        nodes[g] = {'kind': 'gate', 'blocked': bool(blocked), **info}
    for p in prods:
        # 产物是否含 T02 派生几何
        nodes[p['dir']] = {'kind': 'product', 'blocked': 'T02_village_geometry' in p['upstream'],
                           'upstream': p['upstream'], 'levels': p['levels'],
                           'file': p['file'], 'bytes': p['bytes'], 'n_features': p['n_features']}
    for r in reps:
        nodes[r['path']] = {'kind': 'report', 'blocked': False, 'upstream': r['upstream'],
                            'bytes': r['bytes']}

    edges = []
    for p in prods:
        for up in p['upstream']:
            edges.append((up, p['dir']))
        # 测绘与地图发布合规对**任何**对外发布物都成立（G0-D 未审 → 一律阻断对外发布）
        edges.append(('G0_D_survey_compliance', p['dir']))
    for r in reps:
        for up in r['upstream']:
            edges.append((up, r['path']))

    blocked = propagate({k: ('BLOCKED' if v.get('blocked') else 'OPEN') for k, v in nodes.items()},
                        edges)
    for k, v in nodes.items():
        v['release_status'] = 'UNDER_REVIEW' if k in blocked else 'INTERNAL_OK'

    # 迁移映射：旧 level → 新语义（以陕西/长沙普通地级市产物为例）
    migration = {
        'deprecated_field': 'level',
        'mapping_examples': {
            'level=1': {'meaning_observed': '地级市（L2）', 'data_source_seen': 'OSM union of district geoms',
                        'new_fields': {'admin_level': 'L2_PREFECTURE', 'tree_depth': 1,
                                       'geometry_source_level': 'L3_COUNTY'}},
            'level=3': {'meaning_observed': '区县（L3）', 'data_source_seen': 'OSM AL=6',
                        'new_fields': {'admin_level': 'L3_COUNTY', 'tree_depth': 3,
                                       'geometry_source_level': 'L3_COUNTY'}},
            'level=5': {'meaning_observed': '村/社区（L5）', 'data_source_seen': 'T02 村面',
                        'new_fields': {'admin_level': 'L5_VILLAGE_COMMUNITY', 'tree_depth': 5,
                                       'geometry_source_level': 'L5_VILLAGE_COMMUNITY'}},
        },
        'missing_levels': ['L1_PROVINCE（省，无产物）', 'L4_TOWNSHIP（乡镇，无产物；OSM AL=8 可补）'],
        'warning': '该映射以普通地级市数据集为例，不得机械推广到直辖市/省直辖县级单位/撤并地级市',
        'per_asset_level_counts': {p['dir']: p['levels'] for p in prods},
    }

    registry = {'product': 'asset_registry', 'version': 'v1',
                'gates': GATES, 'nodes': nodes,
                'edges': [{'upstream': a, 'downstream': b} for a, b in edges],
                'propagation_rule': '任一上游 gate 为 HOLD/UNRESOLVED/NOT_AUDITED/UNCLOSED → 下游 UNDER_REVIEW',
                'summary': {
                    'n_products': len(prods),
                    'n_reports': len(reps),
                    'n_blocked_nodes': len(blocked),
                    't02_derived_products': [p['dir'] for p in prods
                                             if 'T02_village_geometry' in p['upstream']],
                    'osm_only_products': [p['dir'] for p in prods
                                          if p['upstream'] and 'T02_village_geometry' not in p['upstream']],
                }}
    (OUT / 'asset-registry.json').write_text(json.dumps(registry, ensure_ascii=False, indent=1),
                                             encoding='utf-8')
    (OUT / 'level-migration-map.json').write_text(json.dumps(migration, ensure_ascii=False, indent=1),
                                                  encoding='utf-8')

    with open(OUT / 'release-status.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['node', 'kind', 'release_status', 'upstream', 'notes'])
        for k, v in sorted(nodes.items()):
            w.writerow([k, v['kind'], v.get('release_status'),
                        '|'.join(v.get('upstream', []) or []),
                        str(v.get('levels') or v.get('rights') or '')[:80]])

    print(json.dumps(registry['summary'], ensure_ascii=False, indent=1))
    print('\n阻断节点（前 20）:')
    for k in sorted(blocked)[:20]:
        print('  ', k)
    print('\nWROTE', OUT / 'asset-registry.json', '+ release-status.csv + level-migration-map.json')


if __name__ == '__main__':
    main()