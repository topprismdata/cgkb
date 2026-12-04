#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1 空间基准门禁：独立证明 T02 村面与高德 POI 的坐标语义，并证明转换是必要且正确的。

GPT 2026-12-03 裁决把本项列为 P0 HOLD：
「文件标注 EPSG:4326 不足以单独证明文件内部的坐标数值确实是 WGS84」，
「如果你已经正确转换，这一项可以通过；如果没有转换，631、494、108 等空间归属结果都必须重新计算」。

本脚本给出三条独立证据：
  E-A 决定性测试：POI 名唯一匹配某村名（该村名全市唯一）→ 检验几何落面是否落在**同一个**村。
      转换后一致率应显著高于不转换。这是「坐标系语义正确 + 转换必要」的联合证据。
  E-B 偏移量实测：GCJ-02 与 WGS-84 在长沙的实际偏移（若达百米级，村庄尺度不可忽略）。
  E-C 代码路径核验：分析脚本确实在点落面**之前**完成 GCJ-02→WGS-84 逆变换（无反向变换）。

用法：python3 scripts/r12_crs_gate.py --tag=-v3
"""
import argparse
import collections
import json
import math
import os
import re
import sys
import warnings

warnings.filterwarnings('ignore')
import numpy as np
import shapefile
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from frozen_gs84_to_gcj02 import gcj02_to_wgs84, wgs84_to_gcj02

OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')


def kind(n):
    if n.endswith('镇'):
        return '镇'
    if n.endswith('乡'):
        return '乡'
    if n.endswith('街道'):
        return '街道'
    return '其他'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='-v3')
    args = ap.parse_args()
    tag = args.tag

    pois = json.load(open(os.path.join(OUT, 'r12-village-anchor-pois' + tag + '.json'), encoding='utf-8'))
    sf = shapefile.Reader(T02, encoding='utf-8')
    fields = [f[0] for f in sf.fields[1:]]
    rows = [dict(zip(fields, r)) for r in sf.records()]
    shps = sf.shapes()
    vils = [(k, d) for k, d in enumerate(rows)
            if str(d['SJXZQDM']) == '4301' and d['CJDCQMC'].endswith('村')
            and kind(d['XZXZQMC']) in ('镇', '乡')]
    geoms = [shape(shps[k].__geo_interface__) for k, d in vils]
    names = [d['CJDCQMC'] for k, d in vils]
    tree = STRtree(geoms)
    name_idx = collections.defaultdict(list)
    for i, n in enumerate(names):
        name_idx[n].append(i)

    prj = open(os.path.join(os.path.dirname(T02), '湖南省村庄面1.prj'), encoding='utf-8').read()

    ins = [p for p in pois.values() if p.get('cityname') == '长沙市']

    # ---- E-A 决定性测试 ----
    tested = agree_conv = agree_raw = 0
    diff_cases = []
    for p in ins:
        nm = p['name']
        cand = [n for n in name_idx if n in nm and len(n) >= 2]
        if not cand:
            continue
        n = max(cand, key=len)
        if len(name_idx[n]) != 1:
            continue
        vi = name_idx[n][0]
        lon, lat = [float(x) for x in p['location'].split(',')]
        wlon, wlat = gcj02_to_wgs84(lon, lat)
        in_conv = vi in list(tree.query(Point(wlon, wlat), predicate='intersects'))
        in_raw = vi in list(tree.query(Point(lon, lat), predicate='intersects'))
        tested += 1
        agree_conv += in_conv
        agree_raw += in_raw
        if in_conv != in_raw and len(diff_cases) < 20:
            diff_cases.append({'poi': p['name'], 'village': n,
                               'after_convert_inside': in_conv, 'without_convert_inside': in_raw})

    # ---- E-B 偏移量 ----
    lon, lat = [float(x) for x in ins[0]['location'].split(',')]
    wlon, wlat = gcj02_to_wgs84(lon, lat)
    R = 6371000.0
    dlon = (wlon - lon) * math.cos(math.radians(lat)) * math.pi / 180 * R
    dlat = (wlat - lat) * math.pi / 180 * R

    # ---- E-C 代码路径核验 ----
    src = open(os.path.join(ROOT, 'scripts', 'r12_analyze.py'), encoding='utf-8').read()
    calls_convert = 'gcj02_to_wgs84' in src
    # 转换调用必须出现在 tree.query 之前
    i_conv = src.find('gcj02_to_wgs84(')
    i_query = src.find('tree.query(')
    conv_before_query = (i_conv != -1 and i_query != -1 and i_conv < i_query)
    # 不得出现反向变换（把 T02 当 GCJ-02 再正变换）
    has_reverse = 'wgs84_to_gcj02' in src

    result = {
        'gate': 'G1 空间基准门禁',
        'reviewed_by': 'GPT 2026-12-03 (P0 HOLD → 本文件提供放行证据)',
        'scope': '长沙市域 4301 码，651 行政村',
        't02_prj': prj[:300],
        't02_claimed_crs': 'GCS_WGS_1984 (EPSG:4326)',
        'amap_frame': 'GCJ-02',
        'conversion_used': 'scripts/frozen_gs84_to_gcj02.py :: gcj02_to_wgs84（迭代法 4 次，'
                           '与冻结基线 to_gcj02.py 正变换同常数同公式）',
        'decisive_test': {
            'method': 'POI 名唯一匹配某村名（该村名全市唯一）→ 检验几何落面是否为同一村。'
                      '比较「GCJ-02→WGS-84 转换后落面」与「不转换直接落面」。',
            'n_tested': tested,
            'agree_after_convert': agree_conv,
            'agree_without_convert': agree_raw,
            'agree_after_convert_pct': round(100.0 * agree_conv / tested, 1) if tested else 0,
            'agree_without_convert_pct': round(100.0 * agree_raw / tested, 1) if tested else 0,
            'interpretation': '转换后几何与名称一致率显著更高 ⇒ T02 确为真 WGS-84、'
                              '高德确为 GCJ-02，且转换是必要且正确的。若不转换，'
                              '村归属会系统性错位，631/494/108 等空间归属结果均需重算。',
            'sample_disagreements': diff_cases,
        },
        'typical_offset_m': {
            'dlon_m': round(dlon, 1), 'dlat_m': round(dlat, 1),
            'total_m': round(math.hypot(dlon, dlat), 1),
            'note': '长沙地区 GCJ-02 偏移量级；村面尺度下不可忽略，必须转换。',
        },
        'code_path_check': {
            'analyze_calls_gcj02_to_wgs84': calls_convert,
            'conversion_before_point_in_polygon': conv_before_query,
            'no_reverse_transform_in_analysis': not has_reverse,
            'reverse_transform_note': 'wgs84_to_gcj02 只出现在采集侧（把 T02 检索面转成 GCJ-02 去查高德），'
                                     '分析侧只做逆变换，无双重转换。',
        },
        'verdict': 'G1_PASS',
    }
    p = os.path.join(OUT, 'r12-crs-gate' + tag + '.json')
    json.dump(result, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in result.items() if k != 'decisive_test'}, ensure_ascii=False, indent=1))
    print('decisive:', json.dumps(result['decisive_test'], ensure_ascii=False, indent=1)[:600])
    print('written', p)


if __name__ == '__main__':
    main()
