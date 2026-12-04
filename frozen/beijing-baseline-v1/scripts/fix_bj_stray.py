#!/usr/bin/env python3
"""Fix OSM stray parts: keep main Beijing part + clean districts."""
import json
from shapely.geometry import shape, mapping, box

with open('/tmp/cgkb-bj/北京-five-level-fence.geojson') as f:
    gj = json.load(f)

feats = gj['features']
county_feat = next(f for f in feats if f['properties']['level'] == 1)
district_feats = [f for f in feats if f['properties']['level'] == 3]
village_feats = [f for f in feats if f['properties']['level'] == 5]

# Beijing main part: keep the part with largest area
county = shape(county_feat['geometry'])
be_parts = list(county.geoms) if hasattr(county, 'geoms') else [county]
be_main = max(be_parts, key=lambda g: g.area)
print('北京市 main part area: %.4f deg² (%d parts dropped, bounds=%s)' % (be_main.area, len(be_parts)-1, be_main.bounds))

# keep only district parts whose centroid is inside the main Beijing part
def clean_district(f):
    g = shape(f['geometry'])
    parts = list(g.geoms) if hasattr(g, 'geoms') else [g]
    keep = [p for p in parts if p.buffer(0).intersects(be_main) and be_main.contains(p.centroid)]
    if not keep:
        # fallback: keep the largest part
        keep = [max(parts, key=lambda p: p.area)]
    if not keep:
        return None
    from shapely.ops import unary_union
    if len(keep) == 1:
        return keep[0]
    return unary_union(keep)

district_geoms = []
for f in district_feats:
    g = clean_district(f)
    district_geoms.append((f, g))
    name = f['properties']['unit']
    area = g.area
    print(f'  {name}: area={area:.5f} deg²')

# Beijing fence = union of cleaned districts
from shapely.ops import unary_union
bj_union = unary_union([g for _, g in district_geoms])
print('Beijing fence = union of 16 districts: area=%.4f deg²' % bj_union.area)
print('   vs main OSM part: %.4f deg²' % be_main.area)

# Rebuild GeoJSON
new_feats = []
new_feats.append({'type':'Feature','properties':{'level':1,'unit':'北京市','code':'110000000000','data_source':'OSM admin_level=6 union (16 市辖区)','note':'由 16 个市辖区 OSM 边界并集构成（清理了 OSM 残余部件）'},'geometry':mapping(bj_union)})
for f, g in district_geoms:
    new_feats.append({'type':'Feature','properties':dict(f['properties']),'geometry':mapping(g)})

# check village containment vs cleaned geoms
from shapely.geometry import box
from shapely.strtree import STRtree
clean_geoms = [g for _, g in district_geoms]
clean_names = [f['properties']['unit'] for f, _ in district_geoms]
tree = STRtree(clean_geoms)

from collections import Counter
assign = Counter()
unassigned = []
for f in village_feats:
    g = shape(f['geometry'])
    ctr = g.centroid
    idxs = tree.query(ctr)
    found = None
    for idx in idxs:
        if clean_geoms[idx].buffer(1e-4).contains(ctr):
            found = clean_names[idx]
            break
    if found is None:
        unassigned.append(f['properties']['code'])
    else:
        assign[found] += 1

print('Village containment after cleanup:')
print('  assigned: %d / %d' % (sum(assign.values()), len(village_feats)))
print('  unassigned:', len(unassigned), unassigned[:5])
print('  per-district:', dict(assign))

# check Beijing union vs villages: any village outside Beijing union?
outside = 0
for f in village_feats:
    g = shape(f['geometry'])
    if not bj_union.contains(g.centroid):
        outside += 1
print('  villages with centroid outside Beijing union:', outside)

# save fixed GeoJSON
with open('/tmp/cgkb-bj/北京-five-level-fence.geojson','w') as f:
    json.dump({'type':'FeatureCollection','features': new_feats + village_feats}, f, ensure_ascii=False)
print('Rewritten GeoJSON:', len(new_feats) + len(village_feats), 'features')
