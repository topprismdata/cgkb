"""C02 行政层级完整性审计（长沙）→ build-output/changsha-pilot-v1/hierarchy-audit.json。

回答：产物声称"五级"，实际各层是否齐备、层级标注是否正确、L4 乡镇能否落到权威名录。
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

OUT = ROOT / 'build-output/changsha-pilot-v1'
D03_TOWNSHIPS = ROOT / 'data/t01/raw/D03/townships.csv'


def main():
    fence = json.loads((OUT / '长沙市-five-level-fence.geojson').read_text(encoding='utf-8'))
    levels = Counter(f['properties']['level'] for f in fence['features'])
    l1 = [f['properties']['unit'] for f in fence['features'] if f['properties']['level'] == 1]
    l3 = [f['properties']['unit'] for f in fence['features'] if f['properties']['level'] == 3]

    with open(D03_TOWNSHIPS, encoding='utf-8-sig') as f:
        rd = list(csv.DictReader(f))
    cs_towns = [r for r in rd if str(r['county_code']).startswith('4301')]
    code2name = {r['township_code']: r['township_name'] for r in cs_towns}

    # T02 派生的乡镇字段（由围栏构建时的 T02 记录保留在日志/源表里）
    import shapefile
    import t02_dbf_v2
    t02 = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'
    recs, _f, _e = t02_dbf_v2.read_dbf(str(t02.with_suffix('.dbf')))
    cs_names = Counter()
    cs_codes = []
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from changsha_community import load_osm_districts
    dg = load_osm_districts()
    fence_union = unary_union(list(dg.values()))
    rdr = shapefile.Reader(str(t02))
    for idx, shp in enumerate(rdr.iterShapes()):
        if idx >= len(recs):
            break
        rec = recs[idx]
        sx0, sy0, sx1, sy1 = shp.bbox
        if sx1 < 112.7 or sx0 > 114.6 or sy1 < 27.6 or sy0 > 28.8:
            continue
        g = shape(shp.__geo_interface__)
        if g.is_empty:
            continue
        c = g.centroid
        if not fence_union.contains(shape({'type': 'Point', 'coordinates': [c.x, c.y]})):
            continue
        cs_names[str(rec.get('XZXZQMC') or '').strip()] += 1
        cs_codes.append(str(rec.get('XZXZQDM') or '').strip())

    code_hits = sum(1 for c in cs_codes if c in code2name)
    name_hits = sum(1 for n in cs_names if n in set(code2name.values()))

    payload = {
        'product': 'hierarchy_audit_c02',
        'fence_level_counts': {str(k): v for k, v in sorted(levels.items())},
        'fence_level1_units': l1,
        'fence_level3_units': l3,
        'level_label_issue': {
            'problem': '产物 level=1 标注的是「长沙市」，但长沙是**地级市 = L2**；'
                       'L1 应为湖南省。层级标注整体下移一级。',
            'affected_levels': 'level=1 → 应为 L2（长沙市）',
        },
        'l1_province_geometry': {'present': False,
                                 'note': '本项目未构建省级几何'},
        'l4_township': {
            'd03_townships_in_changsha_9_districts': len(cs_towns),
            't02_derived_township_names_in_scope': len(cs_names),
            'name_set_match_with_d03': name_hits,
            't02_code_field_XZXZQDM_join_hits': code_hits,
            't02_code_records_total': len(cs_codes),
            'join_rate_pct': round(code_hits / max(1, len(cs_codes)) * 100, 2),
            'code_format_mismatch': 'T02 XZXZQDM 为 9 位（如 430102001），'
                                    'D03 township_code 为 12 位（如 430102000000）→ 编码级 join 必然为 0',
            'geometry_status': 'AGGREGATED/UNKNOWN —— L4 只有派生标签，无独立几何围栏',
        },
        'l5_units': {'count': levels.get(5, 0)},
    }
    (OUT / 'hierarchy-audit.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(payload, ensure_ascii=False, indent=1)[:1200])


if __name__ == '__main__':
    main()
