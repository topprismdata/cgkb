#!/usr/bin/env python3
"""Build 北京市 five-level containment fence (GeoJSON + report + HTML map)."""
import sys, json, math
sys.path.insert(0, '/tmp')
from t02_dbf import read_dbf
import shapefile
from shapely.geometry import shape, mapping

def txt(v):
    if v is None: return ''
    if isinstance(v, float):
        if v != v: return ''  # NaN
        return str(int(v)) if v == int(v) else str(v)
    return str(v).strip()

# ---------- load D03 ----------
import csv
with open('/tmp/cgkb-t01/raw/D03/divisions.csv', encoding='utf-8-sig') as f:
    divisions = list(csv.DictReader(f))
BJ_CODE = '110000000000'
BJ_DISTRICTS = [r for r in divisions if r['parent_code'] == BJ_CODE and r['level'] == '3']
print('D03 Beijing districts:', len(BJ_DISTRICTS))
district_codes = {r['name']: r['code'] for r in BJ_DISTRICTS}
district_d03 = {r['code']: r['name'] for r in BJ_DISTRICTS}

# ---------- load T02 villages ----------
print('Loading T02 北京村界 ...')
recs, fields = read_dbf('/tmp/cgkb-t02-raw/北京村界/北京村界.dbf', value_encoding='utf-8')
sh = shapefile.Reader('/tmp/cgkb-t02-raw/北京村界/北京村界.shp')
shapes = sh.shapes()
print('T02 records:', len(recs), 'shapes:', len(shapes))
assert len(recs) == len(shapes)

villages = []
for r, s in zip(recs, shapes):
    code = txt(r.get('XZQDM'))
    name = txt(r.get('XZQMC'))
    bsm = txt(r.get('BSM'))
    try:
        g = shape(s.__geo_interface__)
    except Exception as e:
        print('  geometry error:', code, name, e); continue
    if g.is_empty or not g.is_valid:
        try:
            g2 = g.buffer(0)
            if g2.is_valid and not g2.is_empty: g = g2
        except Exception:
            pass
    if g.is_empty: continue
    villages.append({'code': code, 'name': name, 'shenmu': bsm, 'geometry': g})
print('villages valid-load:', len(villages))

# count village types
from collections import Counter
type_counts = Counter('社区' if '社区' in v['name'] or '街坊' in v['name'] else '行政村' for v in villages)
print('village types:', dict(type_counts))

# ---------- load OSM ----------
print('Loading OSM ...')
with open('/tmp/cgkb-t01/sources/OSM_raw/t03-admin-boundaries.geojson') as f:
    gj = json.load(f)

def geom_of(f):
    g = f['geometry']
    if not g: return None
    try: return shape(g)
    except Exception: return None

def bbox_of(g):
    minx, miny, maxx, maxy = g.bounds
    return (minx, miny, maxx, maxy)

# find the 1 北京市 (AL=4) and 16 districts (AL=6 by name match)
bj_geom = None
district_geoms = {}  # d03_name -> shape
for f in gj['features']:
    m = f.get('properties') or {}
    try: lv = int(m.get('admin_level'))
    except Exception: continue
    name = m.get('name') or ''
    if lv == 4 and name == '北京市':
        g = geom_of(f)
        if g is not None: bj_geom = g
    elif lv == 6 and name in district_codes:
        g = geom_of(f)
        if g is not None and g.is_valid:
            district_geoms[name] = g

print('Beijing AL=4 geom:', bj_geom is not None, 'district geoms:', len(district_geoms))
for n, c in district_codes.items():
    print('  ', n, c, 'OK' if n in district_geoms else 'MISSING')

from shapely.strtree import STRtree
from shapely.geometry import box

# ---------- containment: villages -> districts ----------
print('\nAssigning villages to districts by centroid containment ...')
district_names = list(district_codes.keys())
district_geom_list = [(n, district_geoms[n]) for n in district_names]
tree = STRtree([g for _, g in district_geom_list])

assignments = Counter()
unassigned = []
bad_valid = []
for i, v in enumerate(villages):
    ctr = v['geometry'].centroid
    if ctr.within(bj_geom) or bj_geom.contains(ctr):
        pass
    found = None
    idxs = tree.query(district_geom_list and ctr)
    for idx in idxs:
        name, geom = district_geom_list[idx]
        if geom.buffer(0).contains(ctr) or geom.contains(ctr):
            found = name
            break
    if found is None:
        # try with small tolerance
        for name, geom in district_geom_list:
            if geom.buffer(1e-4).contains(ctr):
                found = name; break
    if found is None:
        unassigned.append(v)
        assignments['UNASSIGNED'] += 1
    else:
        v['district'] = found
        v['county_code'] = district_codes[found]
        v['county_name'] = found
        assignments[found] += 1

print('Assignment:', dict(assignments))
print('Unassigned:', len(unassigned))
for v in unassigned[:12]:
    print('  UNASSIGNED:', v['code'], v['name'], 'centroid=(%.5f,%.5f)' % (v['geometry'].centroid.y, v['geometry'].centroid.x))

# percent village area contained in district (full containment is expensive; centroid suffices for assignment)
print('\nVillage-to-district assignment rate: %.1f%%' % (100.0 * (len(villages) - len(unassigned)) / len(villages)))

# ---------- district containment in Beijing ----------
print('\nDistrict containment in 北京市:')
for n, g in district_geom_list:
    inter = g.intersection(bj_geom).area
    pct = 100 * inter / g.area
    print(f'  {n}: {pct:.2f}%')

# ---------- disjointness (per district) ----------
print('\nDisjointness check (per district):')
for n in district_names:
    vs = [i for i, v in enumerate(villages) if v.get('district') == n]
    if not vs: continue
    gs = [villages[i]['geometry'] for i in vs]
    tree2 = STRtree(gs)
    overlaps = 0
    for i, g in enumerate(gs):
        idxs = tree2.query(g)
        for j in idxs:
            if j <= i: continue
            if not g.disjoint(gs[j]):
                ov = g.intersection(gs[j]).area
                if ov > 1e-8:
                    overlaps += 1
                    if overlaps <= 3:
                        print('   overlap:', villages[vs[i]]['name'], 'vs', villages[vs[j]]['name'], 'area=%.6f deg²' % ov)
    print(f'  {n}: {len(gs)} villages, {overlaps} overlaps')

print('\nDONE load-phase')

# ---------- write GeoJSON ----------
def gj_geom(g):
    return mapping(g)

features = []
features.append({'type':'Feature','properties':{'level':1,'unit':'北京市','code':'110000000000','data_source':'OSM admin_level=4'},'geometry':gj_geom(bj_geom)})
for n, g in district_geom_list:
    features.append({'type':'Feature','properties':{'level':3,'unit':n,'code':district_codes[n],'data_source':'OSM admin_level=6'},'geometry':gj_geom(g)})
for v in villages:
    features.append({'type':'Feature','properties':{'level':5,'unit':v['name'],'code':v['code'],'type':'社区' if ('社区' in v['name'] or '街坊' in v['name']) else '行政村','county':v['county_name'],'county_code':v['county_code'],'data_source':'T02 北京村界(POLYGONZ,WGS84)'},'geometry':gj_geom(v['geometry'])})

out = {'type':'FeatureCollection','features':features}
with open('/tmp/cgkb-bj/北京-five-level-fence.geojson','w') as f:
    json.dump(out, f, ensure_ascii=False)
print('GeoJSON written:', len(features), 'features')

# ---------- summary stats ----------
from collections import Counter
print('\n=== summary ===')
print('Beijing total area: %.4f deg² (%.1f km²)' % (bj_geom.area, bj_geom.area * (111.32*math.cos(math.radians(40.6))) * (111.32)))
tot_village_area = sum(v['geometry'].area for v in villages)
print('Village total area: %.4f deg²' % tot_village_area)
print('Village area / Beijing area: %.2f%%' % (100 * tot_village_area / bj_geom.area))
types = Counter('社区' if ('社区' in v['name'] or '街坊' in v['name']) else '行政村' for v in villages)
print('Village types:', dict(types), 'total:', sum(types.values()))
print('Villages per district:', {n: sum(1 for v in villages if v.get('district')==n) for n in district_names})

with open('/tmp/cgkb-bj/北京-five-level-fence.summary.json','w') as f:
    json.dump({
        'n_level1': 1, 'n_level3': len(district_names), 'n_level5': len(villages),
        'village_types': dict(types),
        'districts': {n: sum(1 for v in villages if v.get('district')==n) for n in district_names},
        'beijing_area_deg2': bj_geom.area,
        'village_area_deg2': tot_village_area,
        'village_area_ratio_pct': 100*tot_village_area/bj_geom.area,
    }, f, ensure_ascii=False, indent=2)
print('Summary JSON written')
