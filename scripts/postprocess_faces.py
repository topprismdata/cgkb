#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段4后处理：每社区保留最大连通块 + 输出面"""
import json, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np, shapely
from collections import defaultdict, deque
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

def main(graph_npz, units_geojson, pred_path, out_geojson, out_json):
    d=np.load(graph_npz); ea,eb=d['ea'],d['eb']; HMO=d['HMO']
    units=json.load(open(units_geojson,encoding='utf-8'))['features']
    geoms=[shape(f['geometry']) for f in units]
    pred=np.load(pred_path); N=len(pred)
    adj=defaultdict(list)
    for a,b in zip(ea.tolist(),eb.tolist()):
        adj[a].append(b); adj[b].append(a)
    def largest_component(ids):
        ids=set(ids); seen=set(); best=[]
        for s in ids:
            if s in seen: continue
            comp=[]; q=deque([s]); seen.add(s)
            while q:
                u=q.popleft(); comp.append(u)
                for v in adj[u]:
                    if v in ids and v not in seen: seen.add(v); q.append(v)
            if len(comp)>len(best): best=comp
        return best
    byc=defaultdict(list)
    for i,p in enumerate(pred):
        if p>=0: byc[int(p)].append(i)
    kept=0; removed_units=0
    feats=[]
    for c,us in byc.items():
        comp=largest_component(us)
        removed_units+=len(us)-len(comp)
        if not comp: continue
        kept+=1
        g=unary_union([geoms[i] for i in comp]).buffer(0)
        feats.append({'type':'Feature','properties':{'class':c,'units':len(comp),'area_km2':round(g.area*111320*110540*np.cos(np.radians(28.2))/1e6,4)},
                      'geometry':mapping(g)})
    json.dump({'type':'FeatureCollection','features':feats},open(out_geojson,'w',encoding='utf-8'),ensure_ascii=False)
    import numpy as np2
    areas=[f['properties']['area_km2'] for f in feats]
    res={'classes_in':len(byc),'classes_out':kept,'units_removed':removed_units,
         'area_median_km2':float(np.median(areas)),'area_max_km2':float(max(areas)),
         'units_total':int((pred>=0).sum())}
    json.dump(res,open(out_json,'w'),ensure_ascii=False,indent=1)
    print(json.dumps(res,ensure_ascii=False,indent=1))

if __name__=='__main__':
    main(*sys.argv[1:])
