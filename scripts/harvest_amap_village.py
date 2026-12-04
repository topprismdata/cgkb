#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 村级锚点供给普查：按镇/乡范围检索高德 村委会/村民委员会/村部。

检索面（并集，两面都查，POI 按 id 去重）：
  A. 高德「区划数据-街道」镇/乡面（GCJ-02 原生）—— 行政面权威，但全市 4 个镇/乡无同名面
  B. T02 该镇/乡下所有村面的并集（WGS-84 → GCJ-02 正变换）—— 与 R01 冻结研究范围同源
     → 覆盖名称不匹配的镇乡，并补回落在 T02 村面之外、但仍在该镇/乡行政范围内的边界村

输入: T02 湖南村界 + /Users/mac/Downloads/区划数据-街道-湖南省-长沙市.geojson
输出: build-output/changsha-rural-preflight-r01/r12-village-anchor-pois.json
      build-output/changsha-rural-preflight-r01/r12-harvest-state.json  (增量可断点续跑)

纪律: 零数据采购 / 无付费 API / 公开 REST key（已在用）；保留**全部**原始 POI，不做名称匹配过滤；
      同源（高德）证据等级上限 C（GPT 2026-12-03 裁决 Q5）。
"""
import json, os, sys, time, collections, urllib.request, urllib.parse, warnings
warnings.filterwarnings('ignore')
import numpy as np
import shapefile
from shapely.geometry import shape
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from frozen_gs84_to_gcj02 import wgs84_to_gcj02

KEY = '7cefa505e38404f1a83f8eea34565e6c'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STREETS = '/Users/mac/Downloads/区划数据-街道-湖南省-长沙市.geojson'
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
POIS = os.path.join(OUT, 'r12-village-anchor-pois.json')
STATE = os.path.join(OUT, 'r12-harvest-state.json')
KEYWORDS = ['村委会', '村民委员会', '村部']


QUOTA_HINTS = ('CUQPS', 'QUOTA', 'RATE', 'FLOW')


def get(url, retries=5):
    """取一次高德响应。限流(status=0, CUQPS*)按指数退避重试；
    其它 status!=1 与网络异常同样重试，但最后一次把原始响应交回调用方记录，
    绝不在这里把失败吞成 None（None 无法区分「无响应」与「有响应但失败」）。"""
    last = None
    for i in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=25) as r:
                d = json.loads(r.read().decode('utf-8'))
            last = d
            if d.get('status') == '1':
                return d
            info = str(d.get('info') or '')
            if any(h in info.upper() for h in QUOTA_HINTS):
                time.sleep(2.0 * (2 ** i))       # 限流：长退避
            else:
                time.sleep(0.6 * (i + 1))
        except Exception:
            time.sleep(0.6 * (i + 1))
    return last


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


def town_kind(n):
    if n.endswith('镇'):
        return '镇'
    if n.endswith('乡'):
        return '乡'
    if n.endswith('街道'):
        return '街道'
    return '其他'


def load_towns():
    """T02 → 有村级面的镇/乡清单 + 每个镇/乡的村面并集。"""
    rdr = shapefile.Reader(T02, encoding='utf-8')
    recs = rdr.records()
    fields = [f[0] for f in rdr.fields[1:]]
    rows = [dict(zip(fields, r)) for r in recs]
    shapes = rdr.shapes()
    towns = collections.defaultdict(list)
    meta = {}
    for i, d in enumerate(rows):
        if str(d['SJXZQDM']) != '4301':
            continue
        if not d['CJDCQMC'].endswith('村'):
            continue
        if town_kind(d['XZXZQMC']) not in ('镇', '乡'):
            continue
        key = (d['XZXZQMC'], d['XJXZQMC'])
        towns[key].append(shape(shapes[i].__geo_interface__))
        meta.setdefault(key, {'town_code_t02': d['XZXZQDM'], 'town_name': d['XZXZQMC'],
                              'county_name': d['XJXZQMC'], 'county_code': d['XJXZQDM'],
                              'n_village_polys': 0})
        meta[key]['n_village_polys'] += 1
    return towns, meta


def wgs_to_gcj(geom):
    """WGS-84 几何 → GCJ-02 几何（只转外环顶点，足够作 polygon 检索面）。"""
    g = geom
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda p: p.area)
    if g.geom_type != 'Polygon':
        return None
    c = list(g.exterior.coords)
    lon = np.array([p[0] for p in c]); lat = np.array([p[1] for p in c])
    glon, glat = wgs84_to_gcj02(lon, lat)
    return shape({'type': 'Polygon', 'coordinates': [[list(x) for x in zip(glon.tolist(), glat.tolist())]]})


def main():
    scope = sys.argv[1] if len(sys.argv) > 1 else ''      # 可选：只采某县
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 and sys.argv[2] else None
    tag = os.environ.get('R12_TAG', '')                    # 例：-v2 → 严格复采写独立文件
    pois_path = POIS.replace('.json', tag + '.json') if tag else POIS
    state_path = STATE.replace('.json', tag + '.json') if tag else STATE
    os.makedirs(OUT, exist_ok=True)

    towns, meta = load_towns()
    st = json.load(open(STREETS, encoding='utf-8'))
    amap = {}
    for f in st['features']:
        p = f['properties']
        if town_kind(p.get('行政区名称') or '') in ('镇', '乡'):
            amap[p['行政区名称']] = shape(f['geometry']).buffer(0)

    targets = []
    for (tn, cn), geoms in sorted(towns.items()):
        if scope and scope != cn:
            continue
        if only and tn not in only:
            continue
        targets.append((tn, cn, geoms))
    targets.sort()

    pois = json.load(open(pois_path, encoding='utf-8')) if os.path.exists(pois_path) else {}
    state = json.load(open(state_path, encoding='utf-8')) if os.path.exists(state_path) else {'done': [], 'fails': []}
    done = set(state['done'])
    print(f'targets={len(targets)} done={len(done)} pois={len(pois)}', flush=True)

    for tn, cn, geoms in targets:
        if tn in done:
            continue
        # 两个检索面
        faces = []
        if tn in amap:
            faces.append(('amap_township_polygon', amap[tn]))
        t02_union = unary_union(geoms)
        gj = wgs_to_gcj(t02_union)
        if gj is not None:
            faces.append(('t02_village_union_wgs84_to_gcj02', gj))

        got = False
        per_face = {}
        qlog = []
        per_kw_zero = {}
        per_kw_unanswered = []
        per_kw_partial = []
        for label, geom in faces:
            face_ids = set()
            # 先 simplify 再按等间隔抽样顶点：直接对原始外环等间隔抽样会产生退化多边形，
            # 高德 API 静默返回 status=0（实测多个镇 T02 面返回 0 POI）。
            polys = []
            for tol, mp in [(0.0002, 60), (0.0008, 40), (0.002, 25), (0.005, 15)]:
                p = poly_str(geom.simplify(tol), mp)
                if p and p not in polys:
                    polys.append(p)
            for kw in KEYWORDS:
                # 全部容差档位取并集（v1 语义，已验证必要）：
                #   不同档位抽出的多边形边界不同，落在边界上的 POI 只有部分档位能捕获；
                #   实测中和镇 村委会 各档 count=9/9/8/9，单取首档会漏。
                #   多召回在后续「点落入村面」过滤阶段无害（越界 POI 会被滤掉），
                #   漏召回则会把「有锚点的村」误判成「无锚点」，是实质性错误。
                kw_answered = False
                kw_zero = True
                items = []
                n_levels = 0
                n_levels_ok = 0
                for poly in polys:
                    n_levels += 1
                    base = ('https://restapi.amap.com/v3/place/polygon?key=' + KEY +
                            '&polygon=' + urllib.parse.quote(poly) +
                            '&keywords=' + urllib.parse.quote(kw) + '&offset=25&page=1&extensions=base')
                    d = get(base)
                    qlog.append({'town': tn, 'face': label, 'keyword': kw, 'page': 1,
                                 'level': n_levels,
                                 'n_poly': len(poly.split('|')),
                                 'status': (d or {}).get('status'), 'info': (d or {}).get('info'),
                                 'count': (d or {}).get('count')})
                    if not d or d.get('status') != '1':
                        continue
                    n_levels_ok += 1
                    got = True
                    kw_answered = True
                    cnt = int(d.get('count', '0'))
                    lvl_items = list(d.get('pois') or [])
                    page = 1
                    while len(lvl_items) < cnt and page < 10:
                        page += 1
                        dp = get(base.replace('&page=1', '&page=' + str(page)))
                        qlog.append({'town': tn, 'face': label, 'keyword': kw, 'page': page,
                                     'level': n_levels,
                                     'status': (dp or {}).get('status'), 'info': (dp or {}).get('info'),
                                     'count': (dp or {}).get('count')})
                        if not dp or dp.get('status') != '1':
                            qlog[-1]['page2_failed'] = True
                            break
                        lvl_items += (dp.get('pois') or [])
                    if lvl_items:
                        kw_zero = False
                    items += lvl_items
                if kw_answered and kw_zero:
                    per_kw_zero[(label, kw)] = True
                if not kw_answered:
                    per_kw_unanswered.append((label, kw))
                    qlog.append({'town': tn, 'face': label, 'keyword': kw, 'page': 0,
                                 'status': 'UNANSWERED', 'info': 'all_tolerances_nonstatus1',
                                 'count': None})
                elif n_levels_ok < n_levels:
                    # 某一档限流/失败 → 该 (face,kw) 的并集不完整 → 本镇不算 completed
                    per_kw_partial.append((label, kw, n_levels_ok, n_levels))
                for p in items:
                    if not p.get('location'):
                        continue
                    pid = p['id']
                    face_ids.add(pid)
                    rec = pois.get(pid)
                    srcs = set((rec or {}).get('polygon_sources', [])) | {label}
                    pois[pid] = {
                        'poi_id': pid, 'name': p.get('name'), 'adname': p.get('adname'),
                        'location': p.get('location'), 'typecode': p.get('typecode'),
                        'town_name': tn, 'district': cn, 'keyword': kw,
                        'address': p.get('address'), 'cityname': p.get('cityname'),
                        'pname': p.get('pname'), 'business_area': p.get('business_area'),
                        'source': 'amap_rest_v3_place_polygon', 'coord_frame': 'GCJ-02',
                        'polygon_sources': sorted(srcs),
                        'collected_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
                    }
                time.sleep(0.15)
            per_face[label] = len(face_ids)
        # 完成判据（严格）：该镇每个 (检索面 × 关键词) 的 page-1 查询都必须 status=1，
        # 且凡 count>25 的组合其 page-2 也必须 status=1。
        # 「某个关键词成功」不足以判定完成 —— 原实现只要求 got=True，会把
        # 限流(status=0)/空结果误记为 done。
        n_req = len([q for q in qlog if q.get('page') != 0])
        n_ok = sum(1 for q in qlog if q.get('status') == '1')
        n_fail = sum(1 for q in qlog if q.get('page') != 0 and q.get('status') != '1')
        n_p2fail = sum(1 for q in qlog if q.get('page2_failed'))
        # 完成 = 每个 (face,keyword) 都有 status=1 的确定答案，且所有分页成功
        completed = (n_req > 0 and not per_kw_unanswered and not per_kw_partial and n_p2fail == 0)
        state.setdefault('query_log', {})[tn] = {
            'n_requests': n_req, 'n_status_ok': n_ok, 'n_status_fail': n_fail,
            'n_page2_failed': n_p2fail, 'completed': completed,
            'per_face': per_face,
            'kw_unanswered': [list(x) for x in per_kw_unanswered],
            'kw_partial': [list(x) for x in per_kw_partial],
            'kw_zero_true': [list(x) for x in per_kw_zero],
            'requests': [dict(q) for q in qlog],
        }
        if not completed:
            if tn not in state['fails']:
                state['fails'].append(tn)
        else:
            done.add(tn)
        state['done'] = sorted(done)
        state['attempted'] = sorted(set(state.get('attempted', [])) | {tn})
        state['per_face'] = state.get('per_face', {})
        state['per_face'][tn] = per_face
        json.dump(pois, open(pois_path, 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump(state, open(state_path, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'{tn} ({cn}) req={n_req} ok={n_ok} fail={n_fail} p2fail={n_p2fail} '
              f'partial={len(per_kw_partial)} completed={completed} '
              f'faces={per_face} pois_total={len(pois)} done={len(done)}', flush=True)
    print('DONE pois=%d towns_completed=%d towns_attempted=%d fails=%d' % (
        len(pois), len(done), len(state.get('attempted', [])), len(state['fails'])))


if __name__ == '__main__':
    main()
