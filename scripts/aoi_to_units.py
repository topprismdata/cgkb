#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AOI 面（任意 GeoJSON/GeoJSONL/目录）→ units.jsonl（assign_units.py 输入契约）

坐标系统一：默认 **GCJ-02 输入**（高德/百度系导出常见），自动反算到 WGS-84；
已是 WGS-84 的源用 --crs wgs84 跳过换算。

用法：
  python3 scripts/aoi_to_units.py <aoi.geojson|dir> <out.jsonl> [--crs gcj02|wgs84]

名称字段识别顺序：name / 名称 / NAME / 小区名称 / poi_name / title / aoi_name
几何：Polygon / MultiPolygon；非面要素跳过并计数。
"""
import json, sys, os, math, argparse

NAME_KEYS=['name','名称','NAME','行政区名称','小区名称','poi_name','title','aoi_name']

A=6378245.0; EE=0.00669342162296594323

def _tf_lat(x,y):
    r=-100.0+2.0*x+3.0*y+0.2*y*y+0.1*x*y+0.2*math.sqrt(abs(x))
    r+=(20.0*math.sin(6.0*x*math.pi)+20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r+=(20.0*math.sin(y*math.pi)+40.0*math.sin(y/3.0*math.pi))*2.0/3.0
    r+=(160.0*math.sin(y/12.0*math.pi)+320*math.sin(y*math.pi/30.0))*2.0/3.0
    return r
def _tf_lon(x,y):
    r=300.0+x+2.0*y+0.1*x*x+0.1*x*y+0.1*math.sqrt(abs(x))
    r+=(20.0*math.sin(6.0*x*math.pi)+20.0*math.sin(2.0*x*math.pi))*2.0/3.0
    r+=(20.0*math.sin(x*math.pi)+40.0*math.sin(x/3.0*math.pi))*2.0/3.0
    r+=(150.0*math.sin(x/12.0*math.pi)+300.0*math.sin(x/30.0*math.pi))*2.0/3.0
    return r
def wgs2gcj(lon,lat):
    dlat=_tf_lat(lon-105.0,lat-35.0); dlon=_tf_lon(lon-105.0,lat-35.0)
    rl=lat/180.0*math.pi; m=math.sin(rl); m=1-EE*m*m; sm=math.sqrt(m)
    dlat=(dlat*180.0)/((A*(1-EE))/(m*sm)*math.pi)
    dlon=(dlon*180.0)/(A/sm*math.cos(rl)*math.pi)
    return lon+dlon, lat+dlat
def gcj2wgs(lon,lat,tol=1e-8):
    wl,wa=lon,lat
    for _ in range(6):
        gl,ga=wgs2gcj(wl,wa)
        dlon,dlat=gl-lon,ga-lat
        if abs(dlon)<tol and abs(dlat)<tol: break
        wl,wa=wl-dlon,wa-dlat
    return wl,wa

def conv_coords(coords, depth):
    if depth==0:
        return [*gcj2wgs(coords[0],coords[1])]
    return [conv_coords(c,depth-1) for c in coords]

def transform_geom(g):
    t=g['type']; c=g['coordinates']
    d=2 if t=='Polygon' else 3
    return {'type':t,'coordinates':conv_coords(c,d)}

def features_from(path):
    if os.path.isdir(path):
        for fn in sorted(os.listdir(path)):
            if fn.lower().endswith(('.geojson','.json','.jsonl')):
                yield from features_from(os.path.join(path,fn))
        return
    if path.lower().endswith('.jsonl'):
        for line in open(path,encoding='utf-8'):
            line=line.strip()
            if not line: continue
            o=json.loads(line)
            if o.get('type')=='Feature': yield o
            else: yield {'type':'Feature','geometry':o.get('geometry') or o,'properties':o}
        return
    d=json.load(open(path,encoding='utf-8'))
    if d.get('type')=='FeatureCollection': yield from d['features']
    elif d.get('type')=='Feature': yield d
    else: yield {'type':'Feature','geometry':d,'properties':{}}

def pick_name(props):
    for k in NAME_KEYS:
        v=props.get(k)
        if isinstance(v,str) and v.strip(): return v.strip()
    return None

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--crs',choices=['gcj02','wgs84'],default='gcj02')
    a=ap.parse_args()
    n=0; skip=0; conv=0
    with open(a.out,'w',encoding='utf-8') as f:
        for feat in features_from(a.src):
            g=feat.get('geometry') or {}
            if g.get('type') not in ('Polygon','MultiPolygon'): skip+=1; continue
            nm=pick_name(feat.get('properties') or {})
            if not nm: skip+=1; continue
            if a.crs=='gcj02':
                g=transform_geom(g); conv+=1
            n+=1
            f.write(json.dumps({'unit_id':f'AOI-{n}','name':nm,'geometry':g},ensure_ascii=False)+'\n')
    print(f'wrote {n} units (crs={a.crs}, transformed {conv}), skipped {skip}')

if __name__=='__main__':
    main()
