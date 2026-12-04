#!/usr/bin/env python3
"""D03↔T02 village-name match for all Shaanxi cities (WP3 follow-up).

Loads OSM boundaries + T02 once, then per-city: builds fence, filters T02
in-scope, normalizes names, and reports D03 match rate.
Output: per-city MATCH-DETAIL lines appended to stdout / per-city files.
"""
import csv, gzip, json, re, sys
from pathlib import Path
from collections import Counter

import shapefile
from shapely.geometry import shape
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
import t02_dbf_v2

DATA = Path.home() / 'cgkb' / 'data'
OUT = Path.home() / 'cgkb' / 'build-output'

CITIES = [
    ('西安市',   '610100000000', 'xian-v1'),
    ('铜川市',   '610200000000', 'tongchuan-v1'),
    ('宝鸡市',   '610300000000', 'baoji-v1'),
    ('咸阳市',   '610400000000', 'xianyang-v1'),
    ('渭南市',   '610500000000', 'weinan-v1'),
    ('延安市',   '610600000000', 'yanan-v1'),
    ('汉中市',   '610700000000', 'hanzhong-v1'),
    ('榆林市',   '610800000000', 'youling-v1'),
    ('安康市',   '610900000000', 'ankang-v1'),
    ('商洛市',   '611000000000', 'shanluo-v1'),
]

SUFFIXES = ['街道办事处', '街道社区', '社区', '街坊', '村', '镇', '乡', '区', '县']

def norm(s):
    s = str(s or '').strip()
    for suf in SUFFIXES:
        if s.endswith(suf) and len(s) > len(suf) + 1:
            s = s[:-len(suf)].strip()
    return re.sub(r'\s+', '', s)

def main():
    print('Loading D03 ...')
    with open(DATA / 't01' / 'raw' / 'D03' / 'divisions.csv', encoding='utf-8-sig') as f:
        divs = list(csv.DictReader(f))
    with gzip.open(DATA / 't01' / 'raw' / 'D03' / 'villages_v1.json.gz', 'rt', encoding='utf-8') as f:
        vg = json.load(f)

    print('Loading OSM ...')
    with open(DATA / 't01' / 'sources' / 'OSM_raw' / 't03-admin-boundaries.geojson') as f:
        gj = json.load(f)

    print('Loading T02 ...')
    shp_path = DATA / 't02-raw' / '陕西村界' / '陕西省村界' / 'C_陕西省.shp'
    dbf_path = str(Path(shp_path).with_suffix('.dbf'))
    recs, fields, enc = t02_dbf_v2.read_dbf(dbf_path)
    r = shapefile.Reader(shp_path)
    shapes = r.shapes()
    print('T02 records:', len(recs), '| enc:', enc)

    print('Parsing T02 geometries ...')
    villages = []
    for i, (rec, s) in enumerate(zip(recs, shapes)):
        try:
            g = shape(s.__geo_interface__)
        except Exception:
            continue
        if g.is_empty or not g.is_valid:
            try:
                g2 = g.buffer(0)
                if g2.is_valid and not g2.is_empty:
                    g = g2
            except Exception:
                pass
        if g.is_empty:
            continue
        name = str(rec.get('XZQMC') or '').strip()
        villages.append({'name': name, 'geometry': g})
    print('T02 valid:', len(villages))

    results = []
    for scope, code, outname in CITIES:
        print(f'\n=== {scope} ({code}) ===')
        l3 = [d for d in divs if d['parent_code'] == code and d['level'] == '3']
        l3_codes = {d['name']: d['code'] for d in l3}

        # OSM AL=6 geoms by name
        district_geoms = {}
        missing = []
        for d in l3:
            cands = [f for f in gj['features'] if (f.get('properties') or {}).get('name') == d['name'] and (f.get('properties') or {}).get('admin_level') == '6']
            geoms = []
            for f in cands:
                try:
                    g = shape(f['geometry'])
                    if g is not None and not g.is_empty:
                        geoms.append(g)
                except Exception:
                    pass
            if not geoms:
                missing.append(d['name'])
                continue
            district_geoms[d['name']] = unary_union(geoms)

        fence = unary_union(list(district_geoms.values()))

        # T02 in-scope
        in_scope = [v for v in villages if fence.contains(v['geometry'].centroid)]

        # D03 villages for this scope
        d03 = []
        for d in l3:
            rec = vg.get(d['code'])
            if rec and rec.get('villages'):
                for v in rec['villages']:
                    if v.get('name'):
                        d03.append({'name': v['name'], 'county': d['name'], 'type': v.get('type') or '?'})

        d03_norm = [norm(v['name']) for v in d03]
        t02_norm = [norm(v['name']) for v in in_scope]
        d03_set = set(d03_norm)
        t02_set = set(t02_norm)

        matched = sum(1 for n in d03_set if n in t02_set)
        d03_types = Counter(v['type'] for v in d03)
        t02_types = Counter('社区' if ('社区' in (v['name'] or '') or '街坊' in (v['name'] or '')) else '行政村' for v in in_scope)

        results.append({
            'scope': scope, 'code': code, 'outname': outname,
            'd03_total': len(d03), 't02_in_scope': len(in_scope),
            'd03_unique_norm': len(d03_set), 't02_unique_norm': len(t02_set),
            'matched': matched, 'match_rate': matched / len(d03_set) if d03_set else 0,
            'd03_types': dict(d03_types), 't02_types': dict(t02_types),
            'missing_l3': missing, 'fence_area': fence.area,
            'l3_count': len(district_geoms), 'l3_total': len(l3),
        })

        outdir = OUT / outname
        outdir.mkdir(parents=True, exist_ok=True)
        with open(outdir / 'MATCH-DETAIL.md', 'w') as f:
            f.write(f"# {scope} D03↔T02 村级对照（2026-11-28, 批量重跑）\n\n")
            f.write(f"## 方法\n- D03: {len(l3)} L3 区县， {len(d03)} 村（{dict(d03_types)}）\n")
            f.write(f"- T02 输入全省， fence 内筛 {len(in_scope)} 村（{dict(t02_types)}）\n")
            f.write(f"- 匹配 = normalized 名字相等\n\n")
            f.write(f"## 总结果\n")
            f.write(f"- D03 {len(d03)} → normalized {len(d03_set)} unique → **{matched}/{len(d03_set)} = {100*matched/len(d03_set):.1f}% 匹配**\n")
            f.write(f"- T02 in-scope {len(in_scope)}（unique {len(t02_set)}）\n")
            if missing:
                f.write(f"- 缺 L3（0 geom）: {missing}\n")
            f.write(f"\n## 诚实说明\n")
            f.write(f"- T02 in-scope 数 vs D03 数：{len(in_scope)} vs {len(d03)}\n")
            if len(in_scope) > len(d03) * 1.3:
                f.write(f"- ⚠️ T02 in-scope 显著高于 D03（+{len(in_scope)-len(d03):d}）：可能 fence 包含邻区村 / T02 多标签。需核查。\n")
            elif len(in_scope) < len(d03) * 0.8:
                f.write(f"- ⚠️ T02 in-scope 显著低于 D03（-{len(d03)-len(in_scope):d}）：可能 fence 漏村 / T02 有噪。需核查。\n")
            else:
                f.write(f"- 两数相差在 20-30% 内，属合理范围。\n")

        print(f'  D03 {len(d03)} ({len(d03_set)} norm) | T02 {len(in_scope)} | matched {matched}/{len(d03_set)} ({100*matched/len(d03_set):.1f}%) | missing L3: {missing}')

    # summary table
    print('\n=== 陕西 10 市 对照汇总 ===')
    print(f"{'市':<10} {'D03':>5} {'T02':>6} {'match%':>7}  {'T02/D03':>8}")
    for r in results:
        ratio = r['t02_in_scope'] / r['d03_total'] if r['d03_total'] else 0
        print(f"{r['scope']:<10} {r['d03_total']:>5} {r['t02_in_scope']:>6} {100*r['match_rate']:>6.1f}%  {ratio:>7.1%}")

    with open(OUT / 'Shaanxi-MATCH-SUMMARY.md', 'w') as f:
        f.write('# 陕西 10 市 D03↔T02 匹配汇总（2026-11-28）\n\n')
        f.write('| 市 | D03 村 | T02 in-scope | D03 匹配 | T02/D03 |\n')
        f.write('|---|---|---|---|---|\n')
        for r in results:
            ratio = r['t02_in_scope'] / r['d03_total'] if r['d03_total'] else 0
            f.write(f"| {r['scope']} | {r['d03_total']} | {r['t02_in_scope']} | {100*r['match_rate']:.1f}% | {ratio:.1%} |\n")
        f.write('\n## 解读\n')
        f.write('- 农村市/县：对照 79-85% 预期（西安 85.2% 蓝田）\n')
        f.write('- 城市区：社区主导 → 匹配率低，是实体类型不匹配（社区 vs 村/街道办事处），不静默修复\n')
        f.write('- T02/D03 比例显著偏离 1.0（>1.3 或 <0.8）——需核查\n')


if __name__ == '__main__':
    main()
