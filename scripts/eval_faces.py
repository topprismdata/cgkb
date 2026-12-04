#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段4：传播面评测（稳定性/块约束/E3参照/锚点保持）"""
import json, sys, warnings
warnings.filterwarnings('ignore')
import numpy as np, shapely
from shapely.geometry import shape
from shapely.ops import unary_union
from sklearn.metrics import adjusted_rand_score
from collections import defaultdict, Counter

def main(graph_npz, units_geojson, pa_path, pb_path, e3_path, out_json):
    d=np.load(graph_npz); HMO=d['HMO']; label=d['label']
    meta=json.load(open(graph_npz.replace('.npz','-meta.json'),encoding='utf-8'))
    names=meta['label_names']; name2id={n:i for i,n in enumerate(names)}
    units=json.load(open(units_geojson,encoding='utf-8'))['features']
    geoms=[shape(f['geometry']) for f in units]
    pa=np.load(pa_path); pb=np.load(pb_path)
    N=len(pa)
    m=(pa>=0)&(pb>=0)
    res={'assigned_a':int((pa>=0).sum()),'assigned_b':int((pb>=0).sum()),
         'ari_both':float(adjusted_rand_score(pa[m],pb[m]))}
    sa=defaultdict(set); sb=defaultdict(set)
    for i in np.nonzero(m)[0]:
        sa[int(pa[i])].add(i); sb[int(pb[i])].add(i)
    big=[c for c in set(sa)&set(sb) if len(sa[c])>=20 and len(sb[c])>=20]
    jac=[len(sa[c]&sb[c])/len(sa[c]|sb[c]) for c in big]
    res['jaccard_median']=float(np.median(jac)) if jac else None
    res['classes_ge20_both']=len(big)
    # 块约束
    blk=defaultdict(set)
    for i,b in enumerate(HMO):
        if b>=0 and pa[i]>=0: blk[int(b)].add(int(pa[i]))
    multi=sum(1 for v in blk.values() if len(v)>1)
    res['blocks']=len(blk); res['blocks_multi_class']=int(multi)
    res['block_violation_rate']=float(multi/max(1,len(blk)))
    # 锚点保持
    anc=np.nonzero(label>=0)[0]
    res['anchor_kept']=float((pa[anc]==label[anc]).mean())
    # 面积与覆盖
    geoms_union=unary_union([g.buffer(0) for g in geoms])
    total=geoms_union.area
    cls_units=Counter(pa[pa>=0].tolist())
    sizes=[v for v in cls_units.values()]
    res['classes_pred']=len(cls_units)
    res['units_per_class_median']=float(np.median(sizes))
    res['units_per_class_max']=int(max(sizes))
    # E3 IoU
    e3=json.load(open(e3_path,encoding='utf-8'))['features']
    ious=[]
    for f in e3:
        eid=f['properties'].get('entity_id')
        if eid not in name2id: continue
        c=name2id[eid]
        us=[i for i in range(N) if pa[i]==c]
        if not us: ious.append((f['properties'].get('name'),0.0)); continue
        p=unary_union([geoms[i] for i in us]).buffer(0)
        g=shape(f['geometry'])
        inter=p.intersection(g).area; uni=p.union(g).area
        ious.append((f['properties'].get('name'),round(inter/uni,3)))
    res['e3_iou']=[{'name':n,'iou':v} for n,v in ious]
    res['e3_iou_median']=float(np.median([v for _,v in ious])) if ious else None
    res['note']='propagation faces; no ground-truth accuracy claim'
    json.dump(res,open(out_json,'w'),ensure_ascii=False,indent=1)
    print(json.dumps(res,ensure_ascii=False,indent=1))

if __name__=='__main__':
    main(*sys.argv[1:])
