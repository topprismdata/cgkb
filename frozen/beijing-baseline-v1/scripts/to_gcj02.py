#!/usr/bin/env python3
"""WGS84 → GCJ-02 (standard public algorithm, per cyang-kth/xyconvert)."""
import json, math
import numpy as np

A = 6378245.0
EE = 0.006693421883570923

def transformlat(x, y):
    ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * np.sqrt(np.abs(x))
    ret = ret + (20.0 * np.sin(6.0 * x * np.pi) + 20.0 * np.sin(2.0 * x * np.pi)) * 2.0 / 3.0
    ret = ret + (20.0 * np.sin(y * np.pi) + 40.0 * np.sin(y / 3.0 * np.pi)) * 2.0 / 3.0
    ret = ret + (160.0 * np.sin(y / 12.0 * np.pi) + 320.0 * np.sin(y * np.pi / 30.0)) * 2.0 / 3.0
    return ret

def transformlng(x, y):
    ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * np.sqrt(np.abs(x))
    ret = ret + (20.0 * np.sin(6.0 * x * np.pi) + 20.0 * np.sin(2.0 * x * np.pi)) * 2.0 / 3.0
    ret = ret + (20.0 * np.sin(x * np.pi) + 40.0 * np.sin(x / 3.0 * np.pi)) * 2.0 / 3.0
    ret = ret + (150.0 * np.sin(x / 12.0 * np.pi) + 300.0 * np.sin(x * np.pi / 30.0)) * 2.0 / 3.0
    return ret

def wgs84_to_gcj02(lng, lat):
    """lng, lat: numpy arrays (deg). Returns (gcj_lng, gcj_lat)."""
    dlat = transformlat(lng - 105.0, lat - 35.0)
    dlng = transformlng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * np.pi
    magic = np.sin(radlat)
    magic = 1 - EE * magic * magic
    sqrtMagic = np.sqrt(magic)
    dlat = (dlat * 180.0) / (((A * (1 - EE)) / (magic * sqrtMagic)) * np.pi)
    dlng = (dlng * 180.0) / ((A / sqrtMagic * np.cos(radlat)) * np.pi)
    return lng + dlng, lat + dlat

def convert_geometry(geom):
    t = geom['type']
    if t == 'GeometryCollection':
        return {'type': 'GeometryCollection', 'geometries': [convert_geometry(g) for g in geom['geometries']]}
    # flatten all coordinates (lon,lat) pairs
    flat = []
    def walk(coords):
        if isinstance(coords[0], (int, float)):
            flat.append(coords)
        else:
            for c in coords: walk(c)
    walk(geom['coordinates'])
    arr = np.array(flat, dtype=float)
    # outside China check per point
    inside = (arr[:, 0] >= 72.004) & (arr[:, 0] <= 137.8347) & (arr[:, 1] >= 0.8293) & (arr[:, 1] <= 55.8271)
    gcj = np.zeros_like(arr)
    if inside.any():
        gcj[inside] = np.column_stack(wgs84_to_gcj02(arr[inside, 0], arr[inside, 1]))
    gcj[~inside] = arr[~inside]

    idx = [0]
    def rebuild(coords):
        if isinstance(coords[0], (int, float)):
            i = idx[0]; idx[0] += 1
            return gcj[i].tolist()[:2]
        return [rebuild(c) for c in coords]
    new_coords = rebuild(geom['coordinates'])
    return {'type': t, 'coordinates': new_coords}

SRC = '/tmp/cgkb-bj/北京-five-level-fence.geojson'
DST = '/tmp/cgkb-bj/北京-five-level-fence-gcj02.geojson'

with open(SRC) as f:
    gj = json.load(f)

out = {'type': 'FeatureCollection',
       'foreign_crs': 'GCJ-02',
       'foreign_crs_note': 'GeoJSON 2.0 不承载 crs；本文件所有坐标为 GCJ-02（中国火星坐标系，非 WGS84），需在查看时遵守 GCJ-02 规则。',
       'features': []}

import time
t0 = time.time()
for i, f in enumerate(gj['features']):
    out['features'].append({'type': 'Feature', 'properties': dict(f['properties']),
                            'geometry': convert_geometry(f['geometry'])})
    n = i + 1
    if n % 2000 == 0: print('  converted', n, '/', len(gj['features']))
print('  elapsed %.1fs' % (time.time() - t0))

with open(DST, 'w') as f:
    json.dump(out, f, ensure_ascii=False)
print('written:', DST)
