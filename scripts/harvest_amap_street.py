#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按街道面 polygon 检索高德 居委会/社区服务站,增量落盘可断点续跑。

输入: /Users/mac/Downloads/区划数据-街道-湖南省-长沙市.geojson (GCJ-02 街道面)
输出: build-output/changsha-pilot-v1/amap-street.json  (poi_id -> {name,adname,location,street})
"""
import json, os, sys, time, urllib.request, urllib.parse
from shapely.geometry import shape

KEY = '7cefa505e38404f1a83f8eea34565e6c'
STREETS = '/Users/mac/Downloads/区划数据-街道-湖南省-长沙市.geojson'
OUT = 'build-output/changsha-pilot-v1/amap-street.json'
STATE = 'build-output/changsha-pilot-v1/amap-street-state.json'


def get(url):
    for _ in range(2):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            time.sleep(0.5)
    return None


def poly_str(geom, maxpts):
    g = geom
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda p: p.area)
    if g.geom_type != 'Polygon':
        return None
    cs = list(g.exterior.coords)
    if len(cs) > maxpts:
        step = len(cs) / maxpts
        cs = [cs[int(i * step)] for i in range(maxpts)]
    cs = [(round(x, 6), round(y, 6)) for x, y in cs]
    return '|'.join(f'{x},{y}' for x, y in cs)


def main():
    streets = json.load(open(STREETS, encoding='utf-8'))['features']
    out = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {'done': [], 'fails': []}
    done = set(state['done'])
    for f in streets:
        nm = f['properties'].get('行政区名称')
        if nm in done:
            continue
        geom = shape(f['geometry'])
        poly = None
        for tol, maxpts in [(0.0002, 60), (0.0008, 40), (0.002, 25)]:
            p = poly_str(geom.simplify(tol), maxpts)
            if p:
                poly = p
                break
        got = False
        if poly:
            for kw in ['居委会', '社区服务站']:
                base = ('https://restapi.amap.com/v3/place/polygon?key=' + KEY +
                        '&polygon=' + urllib.parse.quote(poly) +
                        '&keywords=' + urllib.parse.quote(kw) + '&offset=25&page=1&extensions=base')
                d = get(base)
                if not d or d.get('status') != '1':
                    continue
                pois = d.get('pois') or []
                cnt = int(d.get('count', '0'))
                if len(pois) < cnt:
                    d2 = get(base.replace('&page=1', '&page=2'))
                    if d2 and d2.get('status') == '1':
                        pois += d2.get('pois') or []
                for p in pois:
                    if p.get('location'):
                        out[p['id']] = {'name': p.get('name'), 'adname': p.get('adname'),
                                        'location': p.get('location'), 'typecode': p.get('typecode'),
                                        'street': nm}
                got = True
                time.sleep(0.05)
        done.add(nm)
        if not got:
            state['fails'].append(nm)
        state['done'] = sorted(done)
        if len(done) % 5 == 0:
            json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
            json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
            print(nm, 'pois=', len(out), 'streets=', len(done), flush=True)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    print('unique pois:', len(out), '| streets:', len(done), '| failed streets:', len(state['fails']))


if __name__ == '__main__':
    main()
