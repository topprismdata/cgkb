#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1 收口：交叉表 + E-D 数值闭环 + 41 条异常分类（GPT 2026-12-03 要求）

GPT 要求的四件收口：
  1. 解释 E-A 的 1,397 与 R12 的 538 之间样本量差异 → 交叉表（逐 POI ID）
  2. E-D 正反向数值闭环：F∘I 与 I∘F 的残差门槛（中位 ≤0.1 m / P95 ≤0.5 m / 最大 ≤1 m），
     分七个县市区分层取样，≥10,000 个 WGS-84 点
  3. 41 条不一致样本的全量自动异常分类（A/B/C/D/E 五类）
  4. （坐标语义来源证据需外部提供，本脚本输出所需清单）

用法：python3 scripts/r12_g1_closeout.py --tag=-v3
"""
import argparse
import collections
import json
import math
import os
import sys
import warnings

warnings.filterwarnings('ignore')
import numpy as np
import shapefile
from shapely.geometry import shape, Point
from shapely.ops import transform
from shapely.strtree import STRtree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from frozen_gs84_to_gcj02 import gcj02_to_wgs84, wgs84_to_gcj02

OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
DISTRICTS = ['岳麓区', '开福区', '雨花区', '望城区', '长沙县', '浏阳市', '宁乡市']
KM_PER_DEG_LAT = 110.574
KM_PER_DEG_LON = 111.320 * math.cos(math.radians(28.2))


def kind(n):
    for n2 in ('镇', '乡', '街道'):
        if n.endswith(n2):
            return n2
    return '其他'


def load_villages():
    sf = shapefile.Reader(T02, encoding='utf-8')
    fields = [f[0] for f in sf.fields[1:]]
    rows = [dict(zip(fields, r)) for r in sf.records()]
    shps = sf.shapes()
    vils = [(k, d) for k, d in enumerate(rows)
            if str(d['SJXZQDM']) == '4301' and d['CJDCQMC'].endswith('村')
            and kind(d['XZXZQMC']) in ('镇', '乡')]
    geoms = [shape(shps[k].__geo_interface__) for k, d in vils]
    names = [d['CJDCQMC'] for k, d in vils]
    towns = [d['XZXZQMC'] for k, d in vils]
    counties = [d['XJXZQMC'] for k, d in vils]
    return vils, geoms, names, towns, counties, STRtree(geoms)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='-v3')
    ap.add_argument('--n-closure', type=int, default=14000)
    args = ap.parse_args()
    tag = args.tag

    vils, geoms, names, towns, counties, tree = load_villages()
    pois = json.load(open(os.path.join(OUT, 'r12-village-anchor-pois' + tag + '.json'), encoding='utf-8'))
    supply = json.load(open(os.path.join(OUT, 'r12-village-anchor-supply-citywide' + tag + '.json'),
                            encoding='utf-8'))
    prj = open(os.path.join(os.path.dirname(T02), '湖南省村庄面1.prj'), encoding='utf-8').read()

    # ============ 1. 样本交叉表：1,397 vs 538 ============
    name_idx = collections.defaultdict(list)
    for i, n in enumerate(names):
        name_idx[n].append(i)
    # R12 的严格名称匹配规则（与 scripts/r12_analyze.py 一致）
    sys.path.insert(0, os.path.join(ROOT, 'scripts'))
    import r12_analyze as RA
    village_names = set(names)
    # 与 r12_analyze.py 保持同一套镇名干（含去「镇/乡/街道」后缀的镇名）
    stems = set(towns)
    for t in list(stems):
        for suf in ('镇', '乡', '街道'):
            if t.endswith(suf):
                stems.add(t[:-len(suf)])
    RA.TAIL_CANDIDATES = sorted(stems, key=len, reverse=True)

    ins = {pid: p for pid, p in pois.items() if p.get('cityname') == '长沙市'}
    strict_ids, loose_ids = set(), set()
    loose_detail = {}
    for pid, p in ins.items():
        cn = RA.cand_names(p.get('name'))
        matched = RA.name_variants(cn, village_names)
        hits = sorted({i for nm in matched for i in name_idx.get(nm, [])})
        if len(hits) == 1:
            strict_ids.add(pid)
        # E-A 的宽松规则：POI 名中包含某个全市唯一的村名（取最长）
        cand = [n for n in name_idx if n in (p.get('name') or '') and len(n) >= 2]
        if cand:
            n = max(cand, key=len)
            if len(name_idx[n]) == 1:
                loose_ids.add(pid)
                loose_detail[pid] = {'village': n, 'village_idx': name_idx[n][0]}

    inter = strict_ids & loose_ids
    cross = {
        'r12_strict_name_match_unique': len(strict_ids),
        'r12_reported_name_match_unique': supply['result']['poi_name_match'].get('NAME_MATCH_UNIQUE'),
        'ea_loose_substring_sample': len(loose_ids),
        'intersection': len(inter),
        'ea_only': len(loose_ids - strict_ids),
        'r12_only': len(strict_ids - loose_ids),
        'union': len(strict_ids | loose_ids),
        'rules': {
            'r12_strict': '归一化后候选名（含补/去「村」字变体、剥镇名前缀）与 T02 村名精确相等，'
                          '且该村名全市唯一 ⇒ NAME_MATCH_UNIQUE',
            'ea_loose': '原始 POI 名中**包含**某个全市唯一的 T02 村名（取最长命中），'
                        '不要求归一化后相等 ⇒ E-A 的样本选取规则',
            'why_differ': '两者规则不同：宽松包含规则会把「XX村村务监督委员会」「中共XX村支部委员会」'
                          '等一并纳入，且不做行政前缀剥离，因此样本量更大。',
        },
        'ea_only_sample': [{'poi_id': pid, 'name': ins[pid]['name'],
                            'village': loose_detail[pid]['village']}
                           for pid in sorted(loose_ids - strict_ids)[:30]],
        'r12_only_sample': [{'poi_id': pid, 'name': ins[pid]['name']}
                            for pid in sorted(strict_ids - loose_ids)[:30]],
        'strict_subset_of_loose': strict_ids.issubset(loose_ids),
        'note': '严格规则（归一化后精确相等）与宽松规则（原始名包含唯一村名）是两个不同用途的样本：'
                '前者用于 R12 村级锚点身份识别，后者用于坐标空间一致性诊断。'
                '宽松集不含党支部位/治保调解委员会等非村委会 POI 的身份判定，故不能替代严格集。',
    }

    # ============ 2. E-D 正反向数值闭环 ============
    rng = np.random.default_rng(20261203)
    # 在每个县市区范围内分层取样（用该区县村面 bbox）
    by_cty = collections.defaultdict(list)
    for i, c in enumerate(counties):
        by_cty[c].append(i)
    pts_wgs = []
    per_district = {}
    for c in DISTRICTS:
        idxs = by_cty.get(c) or []
        if not idxs:
            continue
        xs = [geoms[i].bounds[0] for i in idxs]
        ys = [geoms[i].bounds[1] for i in idxs]
        xe = [geoms[i].bounds[2] for i in idxs]
        ye = [geoms[i].bounds[3] for i in idxs]
        k = max(1, args.n_closure // len(DISTRICTS))
        lon = rng.uniform(min(xs), max(xe), k)
        lat = rng.uniform(min(ys), max(ye), k)
        pts_wgs.append((c, lon, lat))
        per_district[c] = k
    lon = np.concatenate([p[1] for p in pts_wgs])
    lat = np.concatenate([p[2] for p in pts_wgs])
    labels = [p[0] for p in pts_wgs for _ in range(1)]
    labels = []
    for c, k in per_district.items():
        labels += [c] * k
    labels = np.array(labels)

    def resid_m(lon1, lat1, lon2, lat2):
        dx = (lon2 - lon1) * KM_PER_DEG_LON * 1000.0
        dy = (lat2 - lat1) * KM_PER_DEG_LAT * 1000.0
        return np.hypot(dx, dy)

    # F∘I : WGS -> GCJ -> WGS
    g_lon, g_lat = wgs84_to_gcj02(lon, lat)
    b_lon, b_lat = gcj02_to_wgs84(g_lon, g_lat)
    r_FI = resid_m(lon, lat, b_lon, b_lat)
    # I∘F : GCJ -> WGS -> GCJ
    w_lon, w_lat = gcj02_to_wgs84(lon, lat)
    f_lon, f_lat = wgs84_to_gcj02(w_lon, w_lat)
    r_IF = resid_m(lon, lat, f_lon, f_lat)

    def stats(r):
        # 残差量级在微米级，保留 9 位小数（米）并同时给出微米读数，避免被四舍五入成 0
        return {'n': int(r.size),
                'median_m': round(float(np.median(r)), 9),
                'p95_m': round(float(np.percentile(r, 95)), 9),
                'max_m': round(float(np.max(r)), 9),
                'median_um': round(float(np.median(r)) * 1e6, 3),
                'p95_um': round(float(np.percentile(r, 95)) * 1e6, 3),
                'max_um': round(float(np.max(r)) * 1e6, 3),
                'pass_median_le_0.1m': bool(np.median(r) <= 0.1),
                'pass_p95_le_0.5m': bool(np.percentile(r, 95) <= 0.5),
                'pass_max_le_1m': bool(np.max(r) <= 1.0)}

    ed = {
        'n_samples': int(lon.size),
        'per_district_samples': per_district,
        'thresholds': {'median_m': 0.1, 'p95_m': 0.5, 'max_m': 1.0},
        'F_then_I_WGS_to_GCJ_to_WGS': stats(r_FI),
        'I_then_F_GCJ_to_WGS_to_GCJ': stats(r_IF),
        'per_district_FI': {c: stats(r_FI[labels == c]) for c in per_district},
        'note': '此闭环只证明 F 与 I 互相一致，不能单独证明二者与现实世界坐标一致。'
                'GCJ-02 偏移随位置变化，故须逐点转换（已按此实现）。',
    }
    ed['verdict'] = 'E_D_PASS' if (ed['F_then_I_WGS_to_GCJ_to_WGS']['pass_max_le_1m']
                                   and ed['I_then_F_GCJ_to_WGS_to_GCJ']['pass_max_le_1m']) else 'E_D_FAIL'

    # ============ 3. 41 条不一致样本的自动异常分类 ============
    anomalies = []
    for pid in sorted(loose_ids):
        vi = loose_detail[pid]['village_idx']
        p = ins[pid]
        lon_, lat_ = [float(x) for x in p['location'].split(',')]
        wlon, wlat = gcj02_to_wgs84(lon_, lat_)
        pt = Point(wlon, wlat)
        hits = list(tree.query(pt, predicate='intersects'))
        in_target = vi in hits
        if in_target:
            continue
        # 最近村面边界距离（米）
        best_d, best_i = None, None
        for j in tree.query(pt.buffer(0.002)):     # 约 ±220 m 邻域
            d = geoms[j].boundary.distance(pt) * KM_PER_DEG_LAT * 1000.0
            if best_d is None or d < best_d:
                best_d, best_i = d, j
        nb_name = p['name']
        nb_type = p.get('typecode')
        if best_d is not None and best_d <= 10:
            cat, reason = 'D', f'距最近村面边界 {best_d:.1f} m（边界谓词/数值精度区）'
        elif best_d is not None and best_d <= 50:
            cat, reason = 'D', f'距最近村面边界 {best_d:.1f} m（边界缝隙/谓词）'
        elif p.get('typecode') not in ('130106', '130105', '190001', '141201') or \
                '委员会' not in nb_name and '村部' not in nb_name and '服务' not in nb_name:
            cat, reason = 'B', f'POI 语义/类型可疑（typecode={nb_type}, name={nb_name[:24]}）'
        elif best_i is not None and best_i != vi and names[best_i] != loose_detail[pid]['village']:
            cat, reason = 'C', f'落入邻村 {names[best_i]}（{towns[best_i]}）而非目标村 —— 村界版本/几何疑点'
        else:
            cat, reason = 'E', '未能自动归因'
        anomalies.append({'poi_id': pid, 'name': nb_name, 'typecode': nb_type,
                           'target_village': loose_detail[pid]['village'],
                           'target_village_idx': vi,
                           'raw_gcj02': [lon_, lat_], 'converted_wgs84': [float(wlon), float(wlat)],
                           'actual_hit_villages': [names[j] for j in hits],
                           'nearest_village': names[best_i] if best_i is not None else None,
                           'nearest_boundary_m': round(best_d, 1) if best_d is not None else None,
                           'category': cat, 'reason': reason})
    cat_counts = collections.Counter(a['category'] for a in anomalies)
    dist_bins = collections.Counter()
    for a in anomalies:
        d = a['nearest_boundary_m']
        if d is None:
            dist_bins['>200m'] += 1
        elif d <= 10:
            dist_bins['0-10m'] += 1
        elif d <= 50:
            dist_bins['10-50m'] += 1
        elif d <= 200:
            dist_bins['50-200m'] += 1
        else:
            dist_bins['>200m'] += 1

    out = {
        'gate': 'G1 收口（GPT 2026-12-03 要求）',
        'scope': '长沙市域 4301 码，651 行政村',
        'item1_sample_crosstab': cross,
        'item2_E_D_numeric_closure': ed,
        'item3_anomaly_classification': {
            'n_anomalies': len(anomalies),
            'category_counts': dict(cat_counts),
            'category_meaning': {'A': '名称与位置一致性疑点', 'B': 'POI 定位质量疑点',
                                 'C': '村界几何或版本疑点', 'D': '边界谓词及数值精度问题',
                                 'E': '未能归因'},
            'nearest_boundary_distance_bins': dict(dist_bins),
            'records': anomalies,
        },
        'item4_t02_provenance_required': {
            'status': 'PENDING_EXTERNAL',
            'needed': ['T02 数据提供方的原始坐标参考系声明与转换历史',
                       '或：独立测量的 WGS-84 控制点（≥7 个县市区各若干），'
                       '与对应 GCJ-02 点交叉验证'],
            'note': '本项无法由本地数据自证，需外部提供。'
                    '在此之前 G1-C 保持 HOLD。',
        },
        't02_prj': prj[:300],
    }
    p = os.path.join(OUT, 'r12-g1-closeout' + tag + '.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('== 1) 交叉表 ==')
    print(json.dumps({k: v for k, v in cross.items() if k not in ('rules', 'ea_only_sample', 'r12_only_sample')},
                     ensure_ascii=False, indent=1))
    print('== 2) E-D ==')
    print(json.dumps({k: v for k, v in ed.items() if k != 'per_district_FI'}, ensure_ascii=False, indent=1))
    print('== 3) 异常分类 ==')
    print(json.dumps({'n': len(anomalies), 'cats': dict(cat_counts),
                      'dist_bins': dict(dist_bins)}, ensure_ascii=False, indent=1))
    print('written', p)


if __name__ == '__main__':
    main()
