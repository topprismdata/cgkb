#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段4评测：稳定性 + 块约束 + E3 参照 IoU"""
import json, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np, shapely
from shapely.geometry import shape
from shapely.ops import unary_union
from sklearn.metrics import adjusted_rand_score
from collections import defaultdict

def main(graph_npz, units_geojson, pred_a, pred_b, e3_path, out_json):
    d=np.load(graph_npz)
    HMO=d['HMO']
    units=json.load(open(units_geojson,encoding='utf-8'))['features']
    geoms=[shape(f['geometry']) for f in units]
    pa=np.load(pred_a); pb=np.load(pred_b)
    res={}
    res['ari_seed']=float(adjusted_rand_score(pa,pb))
    sa=defaultdict(set); sb=defaultdict(set)
    for i,(x,y) in enumerate(zip(pa,pb)):
        sa[int(x)].add(i); sb[int(y)].add(i)
    jac=[len(sa[c]&sb[c])/len(sa[c]|sb[c]) for c in set(sa)&set(sb) if len(sa[c])+len(sb[c])>=20]
    res['jaccard_median']=float(np.median(jac)) if jac else None
    res['communities_ge20']=len(jac)
    blk=defaultdict(set)
    for i,b in enumerate(HMO):
        if b>=0: blk[int(b)].add(int(pa[i]))
    multi=sum(1 for v in blk.values() if len(v)>1)
    res['blocks']=len(blk); res['blocks_multi_class']=int(multi)
    res['block_violation_rate']=float(multi/max(1,len(blk)))
    # E3 参照 IoU
    meta=json.load(open(graph_npz.replace('.npz','-meta.json'),encoding='utf-8'))
    names=meta['label_names']; name2id={n:i for i,n in enumerate(names)}
    e3=json.load(open(e3_path,encoding='utf-8'))['features']
    ious=[]
    for f in e3:
        eid=f['properties'].get('entity_id')
        if eid not in name2id: continue
        c=name2id[eid]
        us=[i for i in range(len(pa)) if pa[i]==c]
        if not us: continue
        p=unary_union([geoms[i] for i in us]).intersection(unary_union(geoms).buffer(0))
        g=shape(f['geometry'])
        inter=p.intersection(g).area; uni=p.union(g).area
        if uni>0: ious.append((f['properties'].get('name'),round(inter/uni,3)))
    res['e3_iou']=[{'name':n,'iou':v} for n,v in ious]
    res['e3_iou_median']=float(np.median([v for _,v in ious])) if ious else None
    res['note']='stability/constraint/external-reference only; no ground-truth accuracy claim'
    json.dump(res, open(out_json,'w'),ensure_ascii=False,indent=1)
    print(json.dumps(res,ensure_ascii=False,indent=1))

if __name__=='__main__':
    main(*sys.argv[1:])
