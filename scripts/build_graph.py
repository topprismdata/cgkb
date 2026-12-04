#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段2：单元-块-AOI-锚点关联 → 图（npz 输入）"""
import json, sys, math, warnings
warnings.filterwarnings('ignore')
import numpy as np, shapely
from shapely.geometry import shape, Point, mapping
from shapely import STRtree, contains_xy
from collections import defaultdict, Counter
from sklearn.cluster import DBSCAN

def load_units(path):
    fs=json.load(open(path,encoding='utf-8'))['features']
    ids=np.array([f['properties']['unit_id'] for f in fs])
    xy=np.array([[f['properties']['cx'],f['properties']['cy']] for f in fs])
    geoms=[shape(f['geometry']) for f in fs]
    return ids,xy,geoms

def assign_blocks(xy, blocks_path):
    fs=json.load(open(blocks_path,encoding='utf-8'))['features']
    geoms=[shape(f['geometry']) for f in fs]
    bids=np.array([f['properties']['block_id'] for f in fs])
    tree=STRtree(geoms)
    out=np.full(len(xy),-1,dtype=np.int64)
    for i,(x,y) in enumerate(xy):
        idx=tree.query(Point(x,y))
        for j in idx:
            if geoms[j].covers(Point(x,y)): out[i]=bids[j]; break
    return out

def main(units_path, blocks_prefix, pts_path, out):
    ids,xy,geoms=load_units(units_path)
    N=len(ids); print('units',N)
    H=assign_blocks(xy, f'{blocks_prefix}-H.geojson')
    HM=assign_blocks(xy, f'{blocks_prefix}-HM.geojson')
    HMO=assign_blocks(xy, f'{blocks_prefix}-HMO.geojson')
    print('block coverage H/HM/HMO: %.2f %.2f %.2f'%((H>=0).mean(),(HM>=0).mean(),(HMO>=0).mean()))
    # AOI：建筑聚类
    bld=json.load(open('build-output/changsha-pilot-v1/buildings-changsha.json',encoding='utf-8'))
    area=shapely.union_all(geoms).buffer(0)
    bpts=np.array([[b['lon'],b['lat']] for b in bld])
    inside=contains_xy(area,bpts[:,0],bpts[:,1])
    bidx=np.nonzero(inside)[0]
    XY=bpts[bidx]*[111320*math.cos(math.radians(28.2)),110540]
    db=DBSCAN(eps=35,min_samples=4).fit(XY)
    lab=db.labels_
    aoi_of_bld=defaultdict(list)
    for k,ci in zip(bidx,lab):
        if ci>=0: aoi_of_bld[ci].append(k)
    # 每 AOI 面
    aoi_geoms=[]; aoi_ids=[]
    from shapely.ops import unary_union
    for ci,ixs in aoi_of_bld.items():
        g=unary_union([shape({'type':bld[k]['type'],'coordinates':bld[k]['coords']}) for k in ixs])
        aoi_geoms.append(g); aoi_ids.append(ci)
    print('AOI clusters:', len(aoi_geoms))
    atree=STRtree(aoi_geoms)
    A=np.full(N,-1,dtype=np.int64)
    for i,(x,y) in enumerate(xy):
        p=Point(x,y)
        idx=atree.query(p)
        for j in idx:
            if aoi_geoms[j].covers(p): A[i]=aoi_ids[j]; break
    print('AOI coverage: %.2f'%((A>=0).mean()))
    # 锚点 → 单元
    pts=json.load(open(pts_path,encoding='utf-8'))
    utree=STRtree(geoms)
    node_label=np.full(N,-1,dtype=np.int64)
    label_names=sorted({p['community_id'] for p in pts})
    name2id={c:i for i,c in enumerate(label_names)}
    for p in pts:
        pt=Point(p['lon'],p['lat'])
        idx=utree.query(pt)
        best=None
        for j in idx:
            if geoms[j].covers(pt): best=j; break
        if best is None:
            best=utree.nearest(pt)
        node_label[best]=name2id[p['community_id']]
    print('锚点落入单元:', sum(1 for l in node_label if l>=0), '/', len(pts), '| 类别:', len(label_names))
    # Voronoi 邻接
    tree=STRtree(geoms)
    pairs=tree.query(geoms, predicate='intersects')
    edges=set()
    for a,b in zip(*pairs):
        if a<b: edges.add((int(a),int(b)))
    print('Voronoi 边:', len(edges))
    # 同 AOI / 块的 Vp-Vn 边
    Vp=set(np.nonzero(node_label>=0)[0].tolist())
    Vn=set(np.nonzero(node_label<0)[0].tolist())
    def group_edges(arr, allowed):
        g=defaultdict(list)
        for i,v in enumerate(arr):
            if v>=0: g[v].append(i)
        e=set()
        for v,ix in g.items():
            if len(ix)<2 or len(ix)>3000: continue
            vp=[i for i in ix if i in Vp]; vn=[i for i in ix if i in Vn]
            for a in vp:
                for b in vn: e.add((min(a,b),max(a,b)))
        return e
    eA=group_edges(A,None); eH=group_edges(H,None); eM=group_edges(HM,None); eO=group_edges(HMO,None)
    print('同组 Vp-Vn 边 A/H/M/O:', len(eA),len(eH),len(eM),len(eO))
    allE=edges|eA|eH|eM|eO
    ea=np.array([a for a,b in allE]); eb=np.array([b for a,b in allE])
    np.savez_compressed(out, ea=ea, eb=eb, label=node_label, A=A, H=H, HM=HM, HMO=HMO,
        cx=xy[:,0], cy=xy[:,1], unit_ids=ids)
    json.dump({'n':N,'edges':len(allE),'labels':len(label_names),'label_names':label_names,
               'block_faces':{'H':int(H.max()+1),'HM':int(HM.max()+1),'HMO':int(HMO.max()+1)},
               'aoi':len(aoi_geoms)},
              open(out.replace('.npz','-meta.json'),'w'),ensure_ascii=False)
    print('saved', out)

if __name__=='__main__':
    main(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4])
