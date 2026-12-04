#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路网分层块面（CB-GCN 阶段1）：累积切割 H ⊂ HM ⊂ HMO"""
import json, sys, warnings
warnings.filterwarnings('ignore')
from shapely.geometry import LineString, shape, mapping
from shapely.ops import unary_union, polygonize

HIGH={'motorway','trunk','primary','motorway_link','trunk_link','primary_link'}
MED={'secondary','tertiary','secondary_link','tertiary_link'}
def main(graph, area_file, out_prefix):
    g=json.load(open(graph,encoding='utf-8'))
    lonlat={int(k):v for k,v in g['lonlat'].items()}
    edges=[(lonlat[a],lonlat[b],hw) for a,b,hw in g['edges'] if a in lonlat and b in lonlat]
    area=unary_union([shape(f['geometry']).buffer(0) for f in json.load(open(area_file,encoding='utf-8'))['features']])
    print('edges:', len(edges))
    def lines_for(pred): return [LineString([a,b]) for a,b,hw in edges if pred(hw)]
    H=lines_for(lambda hw: hw in HIGH)
    M=lines_for(lambda hw: hw in MED)
    O=lines_for(lambda hw: hw not in HIGH and hw not in MED)
    print('H/M/O lines:', len(H), len(M), len(O))
    sets={'H':H,'HM':H+M,'HMO':H+M+O}
    for lv,lines in sets.items():
        net=unary_union(lines+[area.boundary])
        faces=[f for f in polygonize(net) if f.area>1e-10]
        feats=[]
        for i,f in enumerate(faces):
            clip=f.intersection(area)
            if clip.is_empty or clip.area<1e-10: continue
            feats.append({'type':'Feature','properties':{'block_id':i,'level':lv},'geometry':mapping(clip)})
        json.dump({'type':'FeatureCollection','features':feats},open(f'{out_prefix}-{lv}.geojson','w',encoding='utf-8'),ensure_ascii=False)
        print(lv,'faces:',len(feats))
if __name__=='__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
