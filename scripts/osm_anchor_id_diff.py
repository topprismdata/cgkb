#!/usr/bin/env python3
"""诊断：两个 OSM PBF 输入下的 place 锚点 OSM ID 差异（R03-06 对账用）。

背景
----
`anchor_analysis.load_anchors` 从**全国 PBF**（data/t01/sources/OSM_raw/china-latest.osm.pbf，
检索式 n/place=quarter + n/place=neighbourhood，只取 Point）取锚点 → 长沙 9 区合计 149 个；
`anchor_supply_inventory` 从**长沙 bbox PBF**（data/t02/changsha-bbox.osm.pbf，同一检索式）
取候选 → 长沙域内 148 个。

两者差 1 个。此前被归因为「way/relation 覆盖差异」，**该归因未经证据**（两个脚本都只取 node+Point）。
本脚本按 OSM ID 逐个比对，给出真实差异（新增/缺失/同名不同 ID），并核查同名锚点。

用法：python3 scripts/osm_anchor_id_diff.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

NATIONAL_PBF = ROOT / 'data/t01/sources/OSM_raw/china-latest.osm.pbf'
BBOX_PBF = ROOT / 'data/t02/changsha-bbox.osm.pbf'
EXPRS = ['n/place=quarter', 'n/place=neighbourhood']
OUT = ROOT / 'build-output/changsha-pilot-v1/osm-anchor-id-diff.json'


def extract(pbf):
    """返回 [{'id','name','place','x','y'}]（node only，与 load_anchors 同一路径）。"""
    with tempfile.TemporaryDirectory() as td:
        pf = Path(td) / 'a.pbf'
        subprocess.run(['osmium', 'tags-filter', str(pbf), *EXPRS, '-o', str(pf),
                        '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        gj = Path(td) / 'a.geojson'
        subprocess.run(['osmium', 'export', str(pf), '-f', 'json', '-u', 'type_id',
                        '-o', str(gj), '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        data = json.loads(gj.read_text(encoding='utf-8'))
    out = []
    for feat in data.get('features', []):
        props = feat.get('properties') or {}
        geom = feat.get('geometry') or {}
        name = (props.get('name') or '').strip()
        if not name or geom.get('type') != 'Point':
            continue
        out.append({'id': feat.get('id') or props.get('@id') or props.get('id') or '',
                    'name': name, 'place': props.get('place'),
                    'x': geom['coordinates'][0], 'y': geom['coordinates'][1]})
    return out


def main():
    nat = extract(NATIONAL_PBF)
    box = extract(BBOX_PBF)
    nat_by_id = {a['id']: a for a in nat}
    box_by_id = {a['id']: a for a in box}
    only_nat = sorted(set(nat_by_id) - set(box_by_id))
    only_box = sorted(set(box_by_id) - set(nat_by_id))
    both = set(nat_by_id) & set(box_by_id)
    name_diff = [{'id': i, 'national_name': nat_by_id[i]['name'], 'bbox_name': box_by_id[i]['name']}
                 for i in sorted(both) if nat_by_id[i]['name'] != box_by_id[i]['name']]
    payload = {
        'inputs': {
            'national_pbf': {'path': str(NATIONAL_PBF), 'mtime': NATIONAL_PBF.stat().st_mtime,
                             'bytes': NATIONAL_PBF.stat().st_size,
                             'n_nodes_named_total': len(nat)},
            'bbox_pbf': {'path': str(BBOX_PBF), 'mtime': BBOX_PBF.stat().st_mtime,
                         'bytes': BBOX_PBF.stat().st_size,
                         'n_nodes_named_total': len(box)},
        },
        'exprs': EXPRS,
        'filter': 'node only (n/) + Point + has name（与 load_anchors 一致）',
        'only_in_national': [{'id': i, 'name': nat_by_id[i]['name'], 'place': nat_by_id[i]['place'],
                              'x': nat_by_id[i]['x'], 'y': nat_by_id[i]['y']} for i in only_nat],
        'only_in_bbox': [{'id': i, 'name': box_by_id[i]['name'], 'place': box_by_id[i]['place'],
                          'x': box_by_id[i]['x'], 'y': box_by_id[i]['y']} for i in only_box],
        'n_common': len(both),
        'name_mismatch_on_common_ids': name_diff,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in payload.items() if k != 'inputs'}, ensure_ascii=False, indent=1))
    print('WROTE', OUT)


if __name__ == '__main__':
    main()
