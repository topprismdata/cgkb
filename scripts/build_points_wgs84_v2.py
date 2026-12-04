#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchors-v2.json(GCJ-02 点) → amap-points-wgs84-v2.json(WGS-84 点)"""
import json, sys
import numpy as np
from frozen_gs84_to_gcj02 import gcj02_to_wgs84
import shapely
from shapely.geometry import shape, Point
from shapely import STRtree

ROOT='build-output/changsha-pilot-v1'
anchors=json.load(open(f'{ROOT}/anchors-v2.json',encoding='utf-8'))['anchors']
ents=[json.loads(l) for l in open(f'{ROOT}/entity_evidence.jsonl',encoding='utf-8')]
coms={e['id']:e for e in ents if e['type']=='社区'}

units=json.load(open(f'{ROOT}/units-voronoi.geojson',encoding='utf-8'))['features']
utree=STRtree([shape(f['geometry']) for f in units])

pts=[]
for a in anchors:
    if not a.get('location'): continue
    try: lon,lat=a['location'].split(',')
    except Exception: continue
    lon,lat=float(lon),float(lat)
    wlon,wlat=gcj02_to_wgs84(lon,lat)
    e=coms.get(a['community_id'])
    if not e: continue
    in_units = False
    p=Point(wlon,wlat)
    idx=utree.query(p)
    for j in idx:
        if shape(units[j]['geometry']).covers(p): in_units=True; break
    pts.append({'community_id':a['community_id'],'name':e['name'],'district':e['district'],'town_name':e['town_name'],
                'poi_name':a['poi_name'],'lon':float(wlon),'lat':float(wlat),'in_urban_units':bool(in_units),
                'poi_id':a.get('poi_id'),'src':a.get('src'),'street':a.get('street')})
json.dump(pts,open(f'{ROOT}/amap-points-wgs84-v2.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total',len(pts),'| in urban units:',sum(1 for p in pts if p['in_urban_units']))
from collections import Counter
print('by district:',dict(Counter(p['district'] for p in pts)))
print('urban by district:',dict(Counter(p['district'] for p in pts if p['in_urban_units'])))
