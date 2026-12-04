"""长沙 + 北京东城 的锚密度门槛评估（主程序）。"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_density_gate import evaluate, render  # noqa: E402
from changsha_community import (CS_DISTRICTS, load_d03_communities,  # noqa: E402
                                 load_osm_districts, assign_district)

OUT = ROOT / 'build-output/changsha-pilot-v1'


def main():
    anchors_all = json.loads((OUT / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    dist_geoms = load_osm_districts()
    assign_district(anchors_all, dist_geoms)
    anchors_by_d = defaultdict(list)
    for a in anchors_all:
        if a.get('district'):
            anchors_by_d[a['district']].append(a)

    # 单元（T02 L5）按区归属
    fence = json.loads((OUT / '长沙市-five-level-fence.geojson').read_text(encoding='utf-8'))
    units_by_d = defaultdict(list)
    for f in fence['features']:
        p = f['properties']
        if p['level'] != 5:
            continue
        g = shape(f['geometry'])
        c = g.centroid
        hit = None
        for dname, dg in dist_geoms.items():
            if dg.contains(c):
                hit = dname
                break
        if hit:
            units_by_d[hit].append({'name': p['unit'], 'x': c.x, 'y': c.y})

    d03 = load_d03_communities()
    res = evaluate(anchors_by_d, d03, units_by_d, '长沙市（2026-12-01）')
    (OUT / 'anchor-density-gate.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print(render(res))

    # 北京东城回归对照（同一门槛应 PASS）
    dc_anchors = json.loads(Path('/tmp/dongcheng_anchors.json').read_text(encoding='utf-8'))
    dc_units = json.loads(Path('/tmp/dongcheng_units.json').read_text(encoding='utf-8'))
    with gzip.open(ROOT / 'data/t01/raw/D03/villages_v1.json.gz', 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    dc_comm = [v['name'] for v in (vg.get('110101000000') or {}).get('villages') or []
               if (v.get('type') or '') == '社区']
    dc_res = evaluate({'东城区': dc_anchors}, {'东城区': dc_comm}, {'东城区': dc_units},
                       '北京东城区（回归对照）')
    (OUT / 'anchor-density-gate-dongcheng.json').write_text(json.dumps(dc_res, ensure_ascii=False, indent=1), encoding='utf-8')
    print()
    print(render(dc_res))


if __name__ == '__main__':
    main()
