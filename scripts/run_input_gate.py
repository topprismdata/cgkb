"""输入可用性筛选门槛运行器（长沙）。

用修正后的口径跑门槛：投影 km 距离 + 区内约束 + 单元分域。
输出 `build-output/changsha-pilot-v1/input-availability-gate.json`。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_analysis import LocalProjection, classify_unit_type  # noqa: E402
from anchor_density_gate import evaluate, render  # noqa: E402
from changsha_community import (CS_DISTRICTS, PROJ, load_d03_communities,  # noqa: E402
                                load_osm_districts)

OUT_DIR = ROOT / 'build-output/changsha-pilot-v1'


def main():
    anchors = json.loads((OUT_DIR / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    dist_geoms = load_osm_districts()
    names = list(dist_geoms)
    tree = STRtree([dist_geoms[n] for n in names])

    def district_of(x, y):
        pt = shape({'type': 'Point', 'coordinates': [x, y]})
        for idx in tree.query(pt):
            if dist_geoms[names[idx]].contains(pt):
                return names[idx]
        return None

    for a in anchors:
        a['district'] = district_of(a['x'], a['y'])
    anchors_km = PROJ.project_items(anchors)
    anchors_by_d = defaultdict(list)
    for a in anchors_km:
        if a['district']:
            anchors_by_d[a['district']].append(a)

    fence = json.loads((OUT_DIR / '长沙市-five-level-fence.geojson').read_text(encoding='utf-8'))
    units_all, units_community = [], []
    for f in fence['features']:
        p = f['properties']
        if p['level'] != 5:
            continue
        g = shape(f['geometry'])
        c = g.centroid
        d = district_of(c.x, c.y)
        u = {'name': p['unit'], 'x': c.x, 'y': c.y, 'district': d,
             'unit_type': classify_unit_type(p['unit'])}
        u['x_km'], u['y_km'] = PROJ.to_km(c.x, c.y)
        units_all.append(u)
        if u['unit_type'] == '社区':
            units_community.append(u)

    d03_comm = load_d03_communities()
    units_by_d_all = defaultdict(list)
    units_by_d_comm = defaultdict(list)
    for u in units_all:
        if u['district']:
            units_by_d_all[u['district']].append(u)
    for u in units_community:
        if u['district']:
            units_by_d_comm[u['district']].append(u)

    out = {}
    for label, ubd in (('community_units', units_by_d_comm), ('all_units', units_by_d_all)):
        res = evaluate(anchors_by_d, d03_comm, ubd, f'长沙市 / {label}')
        out[label] = res
        print(f'--- {label} ---')
        print(render(res))
        print()

    (OUT_DIR / 'input-availability-gate.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    md = ['# 输入可用性筛选门槛（长沙，2026-12-01 修正口径）', '',
          '> 本判定**不是社区围栏发布条件**，不含几何精度结论。门槛参数为工程假设。', '']
    for label, res in out.items():
        md.append(render(res))
        md.append('')
    (ROOT / 'reports/WP1-INPUT-AVAILABILITY-GATE-20261201.md').write_text(
        '\n'.join(md), encoding='utf-8')
    print('WROTE input-availability-gate.json + WP1-INPUT-AVAILABILITY-GATE-20261201.md')


if __name__ == '__main__':
    main()
