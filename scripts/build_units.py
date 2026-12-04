#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""建筑 → 空间单元（Voronoi，CB-GCN 阶段0）"""
import json, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np, shapely
from shapely.geometry import shape, Point, mapping
from shapely import contains_xy, voronoi_polygons, STRtree
from shapely.ops import unary_union

def main(buildings, streets_geojson, out):
    streets=json.load(open(streets_geojson,encoding='utf-8'))['features']
    area=unary_union([shape(f['geometry']).buffer(0) for f in streets])
    bld=json.load(open(buildings,encoding='utf-8'))
    pts=[Point(b['lon'],b['lat']) for b in bld]
    bmask=contains_xy(area, np.array([p.x for p in pts]), np.array([p.y for p in pts]))
    pts=[p for p,m in zip(pts,bmask) if m]
    print('单元点:', len(pts))
    mp=shapely.MultiPoint(pts)
    cells=voronoi_polygons(mp, extend_to=area)
    tree=STRtree(pts)
    feats=[]
    for c in cells.geoms:
        g=c.intersection(area)
        if g.is_empty: continue
        # 单元内唯一落点 = 该单元的生成点
        cand=tree.query(c, predicate='intersects')
        best=None
        if len(cand):
            best=min(cand, key=lambda j: pts[j].distance(c.centroid))
        if best is None:
            idx=tree.nearest(c.centroid)
            best=idx
        p=pts[best]
        feats.append({'type':'Feature','properties':{'unit_id':int(best),'cx':p.x,'cy':p.y},
                      'geometry':mapping(g) if g.geom_type in ('Polygon','MultiPolygon') else mapping(g.buffer(0))})
    json.dump({'type':'FeatureCollection','features':feats}, open(out,'w',encoding='utf-8'), ensure_ascii=False)
    print('units:', len(feats), '->', out)

if __name__=='__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
