#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 补充：村级行政实体状态账本 VILLAGE_ENTITY_STATUS_LEDGER（2026-12-03）。

GPT 勘误第 16 块建议建立 VILLAGE_ENTITY_STATUS_LEDGER：把「行政实体 / 历史实体 / 空间几何 / 锚点」
作为不同类型对象，用带时间和证据等级的关系连接。本脚本实现该账本的第一版：

三类证据通道（互不替代，各自登记来源、原文、等级）：
  1. 空间/锚点通道：T02 几何 + AMap POI 落面（来自 r12-entity-reconcile-v1.json）
  2. 名录快照通道：xzqh.org 年度快照（2009 / 2019 / 2020 / 2021）机器化抓取 + 解析，
     逐村给出「某年是否在某镇存在、以什么名字存在」
  3. 官方文件通道：省级部门/省级名单原文（人工录入引文与链接，逐条记录 sha256 与等级）

证据等级：
  A = 官方行政区划调整公告或现行名录原文（批复文号/正式名单）
  B = 政府正式公开文件明确支持（部委/省级厅局文件、党报报道的省级名单）
  C = 可追溯二手资料（统计口径整理站、地名库现势名录）
  D = 缺席 / 邻接 / 名称 / 空间近邻推断

用法：
  python3 scripts/r12_entity_status_ledger.py
输出：
  build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v1.json
"""
import collections
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
RECONCILE = os.path.join(OUT, 'r12-entity-reconcile-v1.json')
D03X = os.path.join(OUT, 'r12-d03-current-gazetteer-crosscheck-v1.json')
DEST = os.path.join(OUT, 'r12-entity-status-ledger-v1.json')
CACHE = '/tmp/r12_ledger_cache'

# --- 名录快照来源（旧版页 = 2009 年版，新版页 = 统计用区划代码年度快照） ---
SNAPSHOTS = [
    # (county_code, 名称, 旧版页 id 或 None, 新版年份列表)
    ('430104', '岳麓区', '21455.html', [2019, 2020, 2021]),
    ('430105', '开福区', '21461.html', [2019, 2020, 2021]),
    ('430111', '雨花区', '21466.html', [2019, 2020, 2021]),
    ('430112', '望城区', '21514.html', [2019, 2020, 2021]),
    ('430181', '浏阳市', '21524.html', [2019, 2020, 2021]),
    ('430182', '宁乡市', '21519.html', [2019, 2020, 2021]),
]
OLD_URL = 'https://www.xzqh.org/html/show/hn/%s'
NEW_URL = 'https://www.xzqh.org/show/china/%d/43/%s.html'

# --- 官方文件通道（人工录入，逐条可核） ---
OFFICIAL_EVIDENCE = [
    {
        'id': 'OE-01',
        'org': '湖南省农业农村厅',
        'doc_title': '长沙市| 小藠头撬动新云山乡村振兴大产业',
        'doc_date': '2022-04-18',
        'url': 'https://agri.hunan.gov.cn/xxgk/gzdt/sxdt_1/202204/t20220418_22738828.html',
        'grade': 'B',
        'quote': '新云山村位于官渡镇东北部，是由原云山村、桥港村和新安社区合并而成，面积约13.5平方公里，1823户，6820人；'
                 '……新云山村党支部书记、村委会主任姜时波赶了过来。',
        'supports': ['云山村|官渡镇'],
        'implication': '官渡镇原云山村建制已撤销，与桥港村、新安社区合并组建新云山村；现势单位为新云山村（保留村级党组织与村委会）。',
    },
    {
        'id': 'OE-02',
        'org': '湖南省交通运输厅',
        'doc_title': '2022年第七批国省投入计划表（农村公路）',
        'doc_date': '2022-06',
        'url': 'https://jtt.hunan.gov.cn/jtt/xxgk/ghjh/202206/26263511/files/fcb49908eab74d9481e870e1f4962064.pdf',
        'grade': 'B',
        'quote': 'p66 长沙市 浏阳市 永和镇 永福村 沿永公路-南坪洲上组连接路 X124430181 5.7 5.7',
        'supports': ['永福村|永和镇'],
        'implication': '省级部门投资计划表以「浏阳市 永和镇 永福村」为行政层级下达村级公路项目 → 永福村为现行行政村。',
    },
    {
        'id': 'OE-03',
        'org': '湖南省交通运输厅',
        'doc_title': '2022年第七批国省投入计划表（农村公路）',
        'doc_date': '2022-06',
        'url': 'https://jtt.hunan.gov.cn/jtt/xxgk/ghjh/202206/26263511/files/fcb49908eab74d9481e870e1f4962064.pdf',
        'grade': 'B',
        'quote': 'p21 长沙市 浏阳市 社港镇 清江村 社港-金井连接路 旅游路 无 9.5 9.5 廖静文故居；'
                 'p22 长沙市 浏阳市 中和镇 清江村 茶花至水口连接路 旅游路 C111430181 7 7 清江水库风景区',
        'supports': ['清江村|社港镇', '清江村|中和镇'],
        'implication': '同一份省级文件中社港镇清江村与中和镇清江村分别以村级项目立项 → 同名两村并存，确为两个行政实体。',
    },
    {
        'id': 'OE-04',
        'org': '湖南省交通运输厅',
        'doc_title': '2022年第七批国省投入计划表（农村公路）',
        'doc_date': '2022-06',
        'url': 'https://jtt.hunan.gov.cn/jtt/xxgk/ghjh/202206/26263511/files/fcb49908eab74d9481e870e1f4962064.pdf',
        'grade': 'B',
        'quote': 'p22 长沙市 浏阳市 官渡镇 新云山村 连心路 资源产业路 C027430181 3.158 3.158 新云山苗木产业基地运输',
        'supports': ['云山村|官渡镇'],
        'implication': '2022 年省级计划表中官渡镇的村级单位为新云山村；同文件内无「官渡镇云山村」→ 佐证 OE-01。',
    },
    {
        'id': 'OE-05',
        'org': '湖南日报（新湖南）',
        'doc_title': '湖南省级乡村振兴示范创建村名单公布 长沙县新华村、保靖县夯沙村等2371个村上榜'
                     '（省委实施乡村振兴战略领导小组办公室公布）',
        'doc_date': '2021-11-26',
        'url': 'https://m.voc.com.cn/xhn/news/202111/14110790.html',
        'grade': 'B',
        'quote': '42长沙市望城区乔口镇湛水村 / 43…田心坪村 / 44…盘龙岭村 / 45长沙市望城区乔口镇蓝塘寺村 / '
                 '46…大垅围村 / 47…团头湖村 / 48…乔口社区 / 49…柳林江村；'
                 '14长沙市雨花区跳马镇金屏社区；185长沙市浏阳市永和镇永福村；'
                 '279长沙市浏阳市社港镇清江村；302长沙市宁乡市坝塘镇繁荣村；'
                 '367长沙市宁乡市横市镇合金村',
        'supports': ['蓝塘寺村|乔口镇', '金屏村|跳马镇', '永福村|永和镇', '清江村|社港镇',
                     '繁荣村|坝塘镇', '合金村|横市镇'],
        'implication': '省级名单按「市-区县-乡镇-村」全名列出，可直接作为村级行政层级的官方级证据；'
                       '乔口镇入选 8 个村（社区）恰为其现势全部单位（含蓝塘寺村）→ 蓝塘寺村为现行行政村；'
                       '跳马镇入选单位名为「金屏社区」→ 金屏已社区化。',
    },
]

UNIT_PAT = re.compile(r'(\d{12})\s+(\d{3})\s*([一-龥A-Za-z0-9]{2,12})')
# 快照页第 5 级的三位码是【城乡分类代码】（GB/T 21012 城乡分类代码），不是「村/社区」类型码
# （页眉：「行政区划代码 统计用区划代码 名称」+「统计用区划代码及城乡分类代码（2020年6月编制）」）
# 实测：同一名称型态同时出现多种码（430182118002 121青羊社区 / 430182118201 122黄材村 /
# 430182118203 220月山村），故该码不能作「村 vs 社区」判据；村/社区判定以名称后缀 + D03 types 为准。
# GB/T 21012 原文未取，码值只记录不释义。
CLASS_CODE_NOTE = (
    '快照第 5 级 3 位码 = 城乡分类代码（GB/T 21012），非村/社区类型码；'
    '实测同一名称型态可对应 111/112/121/122/220，故不可作村/社区判据；'
    '村/社区判定以名称后缀 + D03 types 为准；GB/T 21012 原文未取，码值只记录不释义'
)
COUNTY_CODE = {'岳麓区': '430104', '开福区': '430105', '雨花区': '430111',
               '望城区': '430112', '浏阳市': '430181', '宁乡市': '430182'}
TOWN_CODE = {
    '430104105': ('岳麓区', '雨敞坪镇'), '430104104': ('岳麓区', '雨敞坪镇'),
    '430105101': ('开福区', '新港镇'), '430105102': ('开福区', '青竹湖镇'),
    '430105016': ('开福区', '秀峰街道'), '430105021': ('开福区', '青竹湖街道'),
    '430111101': ('雨花区', '跳马镇'),
    '430122107': ('望城区', '乔口镇'), '430112107': ('望城区', '乔口镇'),
    '430181104': ('浏阳市', '官渡镇'), '430181109': ('浏阳市', '永和镇'),
    '430181102': ('浏阳市', '社港镇'), '430181122': ('浏阳市', '中和镇'),
    '430182101': ('宁乡市', '道林镇'), '430182116': ('宁乡市', '横市镇'),
    '430182107': ('宁乡市', '坝塘镇'),
}


def fetch(url, fname):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, fname)
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return open(path, 'rb').read()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=40).read()
    except Exception as exc:
        # urllib 常被本地代理劫持 DNS（fake-IP）→ 退回 curl
        print(f'  [fetch fallback curl] {url} ({exc})')
        data = subprocess.run(['curl', '-sL', '-m', '60', '-A', 'Mozilla/5.0', url],
                              capture_output=True, timeout=120).stdout
        if not data:
            raise RuntimeError(f'fetch failed: {url}')
    with open(path, 'wb') as f:
        f.write(data)
    return data


def decode(raw):
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('gb18030', errors='ignore')


def parse_units(raw):
    txt = re.sub(r'<script.*?</script>', '', raw, flags=re.S)
    txt = re.sub(r'<[^>]+>', '', txt)
    txt = txt.replace('&nbsp;', ' ').replace('&amp;', '&')
    out = collections.defaultdict(list)
    for m in UNIT_PAT.finditer(txt):
        code, cls, name = m.groups()
        out[code[:9]].append({'code': code, 'class': cls, 'name': name})
    return out


def collect_snapshots():
    """返回 {(county, snapshot_label): {town_code9: [units]}} 与每页 sha256。"""
    snaps = {}
    shas = {}
    for county, name, old_id, years in SNAPSHOTS:
        if old_id:
            raw = fetch(OLD_URL % old_id, 'old_' + old_id)
            shas[f'{county}_2009'] = hashlib.sha256(raw).hexdigest()
            snaps[(county, '2009')] = parse_units(decode(raw))
        for y in years:
            fn = f'{county}_{y}.html'
            raw = fetch(NEW_URL % (y, county), fn)
            shas[f'{county}_{y}'] = hashlib.sha256(raw).hexdigest()
            snaps[(county, str(y))] = parse_units(decode(raw))
    return snaps, shas


def main():
    reconcile = json.load(open(RECONCILE, encoding='utf-8'))
    d03x = json.load(open(D03X, encoding='utf-8'))
    per_entity = {f"{r['village_name']}|{r['town_name']}": r
                  for r in reconcile['five_class_status']['per_entity']}
    d03_focus = {f"{r['village_name']}|{r['t02_town_name']}": r
                 for r in d03x['focus_entities']}

    snaps, shas = collect_snapshots()
    print('快照页:', len(shas))

    focus_keys = [
        '永福村|永和镇', '蓝塘寺村|乔口镇', '云山村|官渡镇', '云山村|横市镇',
        '清江村|社港镇', '清江村|中和镇', '合金村|横市镇', '福胜村|雨敞坪镇',
        '华鑫市村|道林镇', '繁荣村|坝塘镇', '金屏村|跳马镇',
        '金盆丘村|青竹湖镇', '新源村|青竹湖镇', '霞凝村|青竹湖镇', '植基村|青竹湖镇',
        '竹隐村|新港镇', '兴联村|新港镇', '新安寺村|新港镇',
    ]
    # 每个对象的观察目标名（含可能的后缀变体）
    variants = {
        '云山村|官渡镇': ['云山村', '新云山村', '桥港村'],
        '金盆丘村|青竹湖镇': ['金盆丘'], '新源村|青竹湖镇': ['新源'],
        '霞凝村|青竹湖镇': ['霞凝'], '植基村|青竹湖镇': ['植基'],
        '竹隐村|新港镇': ['竹隐'], '兴联村|新港镇': ['兴联'], '新安寺村|新港镇': ['新安寺'],
        '金屏村|跳马镇': ['金屏'],
    }

    def timeline_for(key):
        vname, town = key.split('|')
        stems = variants.get(key, [vname])
        county = None
        for (cn, t) in TOWN_CODE.values():
            if t == town:
                county = COUNTY_CODE.get(cn)
        rows = []
        for (c, label), units in sorted(snaps.items()):
            if c != county:
                continue
            for tcode, items in units.items():
                hits = [u for u in items if any(u['name'].startswith(s) for s in stems)]
                if not hits:
                    continue
                tname = TOWN_CODE.get(tcode, ('', ''))[1]
                for u in hits:
                    rows.append({
                        'snapshot': label, 'town_code9': tcode,
                        'town_name': tname or None,
                        'unit_name': u['name'], 'unit_code': u['code'],
                        'urban_rural_class_code': u['class'],
                        'same_name_in_other_town': bool(tname and tname != town),
                    })
        return rows

    ledger = []
    for key in focus_keys:
        rec = per_entity.get(key)
        d3 = d03_focus.get(key)
        tl = timeline_for(key)
        ev = [e for e in OFFICIAL_EVIDENCE if key in e['supports']]
        ledger.append({
            'entity_key': key,
            'village_name': key.split('|')[0],
            'town_name': key.split('|')[1],
            't02_village_code': rec['village_code'] if rec else None,
            'anchor_status': rec['anchor_status'] if rec else None,
            'anchor_evidence': {
                'n_geom_anchor': rec['n_geom_anchor'] if rec else None,
                'n_named_anchor_entity_unique': rec['n_named_anchor_entity_unique'] if rec else None,
                'min_distance_to_target_polygon_m': rec['min_distance_to_target_polygon_m'] if rec else None,
            },
            'd03_current_gazetteer': {
                'present_same_name_same_town': d3['d03_same_name_same_town'] if d3 else None,
                'types': d3['d03_types'] if d3 else None,
                'village_codes': d3['d03_village_codes'] if d3 else None,
                'grade': 'C',
            },
            'snapshot_timeline': tl,
            'official_evidence': [
                {'id': e['id'], 'org': e['org'], 'doc_title': e['doc_title'],
                 'doc_date': e['doc_date'], 'url': e['url'], 'grade': e['grade'],
                 'quote': e['quote'], 'implication': e['implication']} for e in ev],
        })

    out = {
        'gate_id': 'R12-VILLAGE-ENTITY-STATUS-LEDGER',
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'script': 'scripts/r12_entity_status_ledger.py',
        'model': {
            'entity_types': ['行政实体', '历史实体（已撤销/已合并）', '空间几何（T02 面）', '锚点（POI）'],
            'relations': ['现势存在', '由…合并而成', '撤村设居', '更名', '空间落面', '名称匹配'],
            'evidence_grades': {
                'A': '官方行政区划调整公告或现行名录原文（批复文号/正式名单）',
                'B': '政府正式公开文件明确支持（部委/省级厅局文件、省级名单）',
                'C': '可追溯二手资料（统计口径整理站、地名库现势名录）',
                'D': '缺席 / 邻接 / 名称 / 空间近邻推断',
            },
        },
        'snapshot_sources': {
            'site': 'xzqh.org（区划地名网）年度统计用区划代码快照',
            'grade': 'C',
            'caveat': '该站自述「内容根据各种公开资料整理，不保证准确性」，且旧版页仅到 2009 年；'
                      '2010–2017 年无快照 → 沿革中间年份缺证据，不得跨空缺年段线性推断。',
            'page_sha256': shas,
            'class_code_note': CLASS_CODE_NOTE,
        },
        'official_evidence_register': OFFICIAL_EVIDENCE,
        'entities': ledger,
        'prohibitions': [
            '不修改 T02 / D03 / frozen/beijing-baseline-v1/ / λ 默认值',
            '不签发 G10 / G11',
            '本账本是研究筛查账本，不构成执行授权',
        ],
    }
    with open(DEST, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', DEST)
    print('sha256', hashlib.sha256(open(DEST, 'rb').read()).hexdigest())
    for e in ledger:
        tl = ' | '.join(f"{r['snapshot']}:{r['unit_name']}@{r['town_name']}" for r in e['snapshot_timeline'])
        print(f"  {e['entity_key']:20s} anchor={str(e['anchor_status']):26s} "
              f"d03={e['d03_current_gazetteer']['present_same_name_same_town']} "
              f"official={[x['id'] for x in e['official_evidence']]}")
        print(f"      {tl}")


if __name__ == '__main__':
    main()
