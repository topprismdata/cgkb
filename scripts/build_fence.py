#!/usr/bin/env python3
"""Parameterized five-level fence builder (WP3, per-scope).

Usage:
    python3 build_fence.py --scope 西安市 --parent-code 610100000000 \
        --t02 data/t02-raw/陕西村界/陕西省村界/C_陕西省.shp \
        --output-dir build-output/xian-v1

Scope  = one 管理单位 （省市区 block); --parent-code identifies it in D03.
L1 = union of cleaned district geoms (same convention as Beijing: NOT the OSM AL4 boundary)
L3 = D03 L3 districts matched by name to OSM AL=6 features (duplicates unioned)
L5 = T02 villages assigned to L3 by centroid containment

L4 (乡镇层） is NOT built geometrically — code-based derivation only (D4).
"""
import argparse
import csv
import gzip
import json
import math
import sys
from collections import Counter
from pathlib import Path

import shapefile
from shapely.geometry import shape, mapping, box, MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).parent))
import t02_dbf_v2


def load_osm_boundaries(path, min_al=4, max_al=7):
    """Load OSM admin boundaries; yield dicts with name/al/geom."""
    with open(path) as f:
        gj = json.load(f)
    out = []
    for f in gj['features']:
        props = f.get('properties') or {}
        al = props.get('admin_level')
        try:
            al_i = int(al) if al is not None else None
        except ValueError:
            continue
        if al_i is None or not (min_al <= al_i <= max_al):
            continue
        name = props.get('name')
        if not name:
            continue
        try:
            g = shape(f['geometry'])
        except Exception:
            continue
        if g is None or g.is_empty:
            continue
        out.append({'name': name, 'al': al_i, 'geom': g, 'ref': props.get('ref:admin:CN')})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scope', required=True, help='scope name, e.g. 西安市')
    ap.add_argument('--parent-code', required=True, help='D03 code of the scope')
    ap.add_argument('--t02', required=True, help='path to canonical T02 .shp')
    ap.add_argument('--data-dir', default=str(Path.home() / 'cgkb' / 'data'))
    ap.add_argument('--output-dir', required=True)
    ap.add_argument('--osm', default=None, help='OSM boundaries geojson')
    ap.add_argument('--d03', default=None, help='D03 divisions csv')
    ap.add_argument('--villages-gz', default=None, help='D03 villages_v1.json.gz')
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    osm_path = args.osm or str(data_dir / 't01' / 'sources' / 'OSM_raw' / 't03-admin-boundaries.geojson')
    d03_path = args.d03 or str(data_dir / 't01' / 'raw' / 'D03' / 'divisions.csv')
    villages_path = args.villages_gz or str(data_dir / 't01' / 'raw' / 'D03' / 'villages_v1.json.gz')

    # ---- D03 ----
    with open(d03_path, encoding='utf-8-sig') as f:
        divisions = list(csv.DictReader(f))
    scope_l3 = [r for r in divisions if r['parent_code'] == args.parent_code and r['level'] == '3']
    print('D03 scope:', args.scope, '| L3 districts:', len(scope_l3))
    district_names = [r['name'] for r in scope_l3]
    district_codes = {r['name']: r['code'] for r in scope_l3}

    # ---- OSM ----
    print('Loading OSM boundaries ...')
    osm_feats = load_osm_boundaries(osm_path)

    district_geoms_override = None
    # ---- L3=0 case （儋州/东莞/中山/嘉峪关 型）: use city's own AL=6 boundary as the only L3 unit
    l3_mode = 'normal'
    if not district_names:
        # L3=0 cities (儋州/东莞/中山/嘉峪关 型）: D03 has no L3 children;
        # OSM boundary for such a city is AL=5 (prefecture-level city), not AL=6
        self_cands = [f for f in osm_feats if f['al'] in (4, 5, 6) and f['name'] == args.scope]
        if self_cands:
            # pick the one with the largest area (the main municipal boundary)
            best = max(self_cands, key=lambda f: f['geom'].area)
            district_names = [args.scope]
            district_codes = {args.scope: args.parent_code}
            self_geom = best['geom']
            l3_mode = 'self_as_unit'
            print(f'L3=0: self_as_unit — using city OSM AL={best["al"]} boundary as the only L3 unit (towns/streets by-design NOT in fence); area={self_geom.area:.5f} deg²')
            # bypass normal L3 match below — inject self_geom directly
            district_geoms_override = {args.scope: self_geom}
        else:
            print('ERROR: L3=0 and no self OSM boundary found for', args.scope)
            sys.exit(1)

    # scope L1 geom: prefer AL=5/AL=4 feature matching scope name
    scope_l1_cands = [f for f in osm_feats if f['al'] in (4, 5) and f['name'] == args.scope]
    if scope_l1_cands:
        all_parts = [p for f in scope_l1_cands for p in (list(f['geom'].geoms) if hasattr(f['geom'], 'geoms') else [f['geom']])]
        # frozen Beijing convention (fix_bj_stray.py): cleanup filter = MAIN PART only
        scope_l1 = max(all_parts, key=lambda p: p.area)
        print('Scope L1: found OSM boundary (main part), area %.5f deg²' % scope_l1.area)
    else:
        print('Scope L1: no OSM boundary found by name — will use district union')
        scope_l1 = None

    # L3 geoms: union all AL=6 features whose name matches (or use self_as_unit boundary)
    district_geoms = district_geoms_override if district_geoms_override is not None else {}
    missing_districts = []
    if not district_geoms:
        for name in district_names:
            cands = [f for f in osm_feats if f['al'] == 6 and f['name'] == name]
            # prefer AL=6 features whose centroid/overlap intersects the scope L1 if exists
            if not cands:
                missing_districts.append(name)
                continue
            district_geoms[name] = unary_union([f['geom'] for f in cands])
    found_districts = set(district_geoms)
    print('OSM AL=6 district geoms:', len(found_districts), '/', len(district_names))
    if missing_districts:
        print('MISSING districts:', missing_districts)

    # ---- stray cleanup (mirror Beijing): keep parts whose centroid is inside L1 fence
    if scope_l1 is not None:
        cleaned = {}
        for name, g in district_geoms.items():
            parts = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
            keep = [p for p in parts if p.buffer(0).intersects(scope_l1) and scope_l1.contains(p.centroid)]
            if not keep:
                keep = [max(parts, key=lambda p: p.area)]
            cleaned[name] = unary_union(keep) if len(keep) > 1 else keep[0]
        district_geoms = cleaned
        print('Stray-part cleanup applied (kept parts inside scope L1)')

    # L1 fence = union of cleaned districts (Beijing frozen convention)
    fence = unary_union(list(district_geoms.values()))
    print('Fence = union of district geoms: area %.5f deg²' % fence.area)

    # ---- T02 ----
    print('Loading T02 ...')
    shp_path = args.t02
    dbf_path = str(Path(shp_path).with_suffix('.dbf'))
    recs, fields, enc = t02_dbf_v2.read_dbf(dbf_path)
    try:
        r = shapefile.Reader(shp_path)
        shapes = r.shapes()
    except Exception as e_strict:
        # .cpg can lie (天津/上海-第二套 header bytes are GBK while .cpg says UTF-8);
        # fall back to GBK with replace — strict-decode-record-region convention
        # is for t02_dbf_v2; geometry only needs a decode, tolerance is replace
        print('  strict utf-8 geometry load failed (%s); retrying with gbk/replace' % str(e_strict)[:120])
        r = shapefile.Reader(shp_path, encoding='gbk', encodingErrors='replace')
        shapes = r.shapes()
    print('T02:', len(recs), 'records | encoding:', enc, '| shapes:', len(shapes))

    villages = []
    for i, (rec, s) in enumerate(zip(recs, shapes)):
        try:
            g = shape(s.__geo_interface__)
        except Exception as e:
            print('  geometry error (skipped):', rec.get('XZQMC'), e)
            continue
        if g.is_empty or not g.is_valid:
            try:
                g2 = g.buffer(0)
                if g2.is_valid and not g2.is_empty:
                    g = g2
            except Exception:
                pass
        if g.is_empty:
            continue
        name = str(rec.get('XZQMC') or rec.get('name') or rec.get('村名') or rec.get('CJDCQMC') or rec.get('BLOCK_NAME') or rec.get('comname') or '').strip()
        villages.append({'name': name, 'geometry': g, 'index': i})

    # filter to scope: centroid inside fence
    in_scope = [v for v in villages if fence.contains(v['geometry'].centroid)]
    excluded = [v for v in villages if not fence.contains(v['geometry'].centroid)]
    print('Villages in scope:', len(in_scope), '| excluded (outside fence):', len(excluded))

    # assign per-district by centroid (STRtree)
    district_names_present = [n for n in district_names if n in district_geoms]
    geom_list = [district_geoms[n] for n in district_names_present]
    tree = STRtree(geom_list)

    assignments = Counter()
    unassigned = []
    for v in in_scope:
        ctr = v['geometry'].centroid
        idxs = tree.query(ctr)
        found = None
        for idx in idxs:
            # freeze-convention tolerance: buffer(0)/exact/contains then buffer(1e-4)
            if geom_list[idx].buffer(0).contains(ctr) or geom_list[idx].contains(ctr) or geom_list[idx].buffer(1e-4).contains(ctr):
                found = district_names_present[idx]
                break
        if found is None:
            unassigned.append(v['name'])
        else:
            assignments[found] += 1
            v['district'] = found
    print('Assigned:', sum(assignments.values()), '/', len(in_scope))
    if unassigned:
        print('Unassigned:', len(unassigned), unassigned[:10])
    for n in district_names_present:
        print(f'  {n}: {assignments.get(n, 0)} villages')

    # per-district disjointness
    print('\nDisjointness per district:')
    total_overlaps = 0
    for n in district_names_present:
        vs = [v for v in in_scope if v.get('district') == n]
        gs = [v['geometry'] for v in vs]
        overlaps = 0
        for i in range(len(gs)):
            for j in range(i + 1, len(gs)):
                if gs[i].intersection(gs[j]).area > 1e-9:
                    overlaps += 1
        if overlaps:
            total_overlaps += overlaps
        print(f'  {n}: {len(gs)} villages, {overlaps} overlaps')

    # ---- write outputs ----
    features = [{
        'type': 'Feature',
        'properties': {
            'level': 1, 'unit': args.scope,
            'code': args.parent_code,
            'data_source': 'OSM union of district geoms (WP3 parameterized)',
        },
        'geometry': mapping(fence),
    }]
    for n in district_names_present:
        features.append({
            'type': 'Feature',
            'properties': {
                'level': 3, 'unit': n, 'code': district_codes[n],
                'data_source': 'OSM AL=6 (name-matched)',
            },
            'geometry': mapping(district_geoms[n]),
        })
    for v in in_scope:
        is_community = bool(v['name']) and ('社区' in v['name'] or '街坊' in v['name'])
        features.append({
            'type': 'Feature',
            'properties': {
                'level': 5, 'unit': v['name'],
                'type': '社区' if is_community else '行政村',
                'county': v.get('district', 'UNPLACED'),
                'county_code': district_codes.get(v.get('district'), ''),
                'data_source': 'T02 (WP3 parameterized)',
            },
            'geometry': mapping(v['geometry']),
        })

    out_geojson = output_dir / f'{args.scope}-five-level-fence.geojson'
    with open(out_geojson, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, ensure_ascii=False)
    print('\nGeoJSON written:', out_geojson, len(features), 'features')

    summary = {
        'scope': args.scope,
        'parent_code': args.parent_code,
        'generated': '2026-11-28',
        't02_enc': enc,
        'scope_l1_found': scope_l1 is not None,
        'scope_l1_area': float(scope_l1.area) if scope_l1 is not None else None,
        'l3_mode': l3_mode,
        'l3_found_count': len(district_geoms),
        'l3_total_count': len(district_names) if l3_mode != 'self_as_unit' else 1,
        'l3_missing': missing_districts,
        'villages_loaded': len(in_scope),
        'villages_excluded': len(excluded),
        'villages_unassigned': len(unassigned),
        'per_district_count': dict(assignments),
        'total_overlaps': total_overlaps,
        'fence_area_deg2': fence.area,
        'village_area_deg2': sum(v['geometry'].area for v in in_scope),
        'features': len(features),
        'missing_data_note': (
            'L4 乡镇层 by design not in fence (D4: code-based derivation). '
            '村↔乡镇 mapping UNVERIFIED (WP2.5).'
        ),
    }
    with open(output_dir / 'summary.json', 'w') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print('Summary written:', output_dir / 'summary.json')


if __name__ == '__main__':
    main()
