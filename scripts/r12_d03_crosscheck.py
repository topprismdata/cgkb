#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 补充：T02 村面 × D03 村级现势名录 交叉核对（2026-12-03，v2 修正连接键）。

目的：为 R12 排除法名单上的实体状态提供**独立于 AMap POI 与百度百科**的机器化证据。

来源与口径（必须随结论一起引用）：
- D03 = nbsetsail/real-china-division v0.3.0（仓库 `data/t01/raw/D03/` 已注册）。
  注册结论：`data/t01/reports/D03-master-dataset-register.md`：
    data_as_of = 2025-12-31（县级年度版口径；**村级为地名库现势**）；
    许可 CC-BY-4.0（数据层）/ MIT（代码）；**授权状态：未授权（PASS-with-conditions）**；
    「底库 = 国家地名信息库」为 publisher 声称，**未独立核实** → 不得表述为官方数据。
  证据等级：C（可追溯二手资料）。
- D03 变更事件（change_events.csv）只覆盖 1–3 级（GB/T 2260 逐年快照差分），
  **不含村级沿革** → 村级「撤销/更名」只能由「T02 有 / D03 现势无」推断，不能给事件级证据。
- T02 = `data/t02-raw/湖南村界/湖南省村庄面1.shp`（WGS84）。

**v2 修正（重要）**：D03 内部存在两套乡镇编码：
  - `townships.csv` 用 12 位行政区划码（430104104000 雨敞坪镇、430111100000 跳马镇、430105020000 青竹湖街道）；
  - `villages.csv` 的 `town_code` 用 9 位（430104104、430111100、430105020…），恰为前者前 9 位。
  因此 township 名映射必须按 `township_code[:9]` 建键，不能直接用 12 位码匹配。
  另外 T02 的乡镇码与 D03 的乡镇码**不是同一套编号**（T02 雨敞坪镇=430104015，
  D03 雨敞坪镇=430104104；T02 青竹湖镇=430105002，D03 青竹湖街道=430105020），
  故村级匹配必须走**乡镇名**而不是乡镇码。

用法：
  python3 scripts/r12_d03_crosscheck.py
输出：
  build-output/changsha-rural-preflight-r01/r12-d03-current-gazetteer-crosscheck-v1.json
"""
import collections
import csv
import datetime
import gzip
import hashlib
import json
import os
import tarfile
import warnings

warnings.filterwarnings('ignore')
import shapefile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
T02 = os.path.join(ROOT, 'data/t02-raw/湖南村界/湖南省村庄面1.shp')
D03_TGZ = os.path.join(ROOT, 'data/t01/raw/D03/D03_real-china-division-data-0.3.0.tar.gz')
DEST = os.path.join(OUT, 'r12-d03-current-gazetteer-crosscheck-v1.json')

CHANGSHA_CODE = '4301'


def kind(n):
    if n.endswith('镇'):
        return '镇'
    if n.endswith('乡'):
        return '乡'
    if n.endswith('街道'):
        return '街道'
    return '其他'


def load_t02():
    sf = shapefile.Reader(T02, encoding='utf-8')
    fields = [f[0] for f in sf.fields[1:]]
    rows = [dict(zip(fields, r)) for r in sf.records()]
    return [d for d in rows
            if str(d['SJXZQDM']) == CHANGSHA_CODE
            and d['CJDCQMC'].endswith('村')
            and kind(d['XZXZQMC']) in ('镇', '乡')]


def d03_extract():
    """把 D03 的 villages.csv.gz / townships.csv 抽到临时目录，返回 (villages rows, towns map, sha)。"""
    tmp = '/tmp/d03_cc_tmp'
    os.makedirs(tmp, exist_ok=True)
    want = {
        'real-china-division-data-0.3.0/villages.csv.gz': 'villages.csv.gz',
        'real-china-division-data-0.3.0/townships.csv': 'townships.csv',
    }
    shas = {}
    with tarfile.open(D03_TGZ, 'r:gz') as tf:
        for member, local in want.items():
            data = tf.extractfile(member).read()
            with open(os.path.join(tmp, local), 'wb') as fh:
                fh.write(data)
            shas[local] = hashlib.sha256(data).hexdigest()
    return tmp, shas


def main():
    t02 = load_t02()
    tmp, shas = d03_extract()

    # D03 乡镇名映射：12 位码 → 9 位前缀（= villages.csv 的 town_code）
    town_name_by9 = {}
    town12_by9 = {}
    with open(os.path.join(tmp, 'townships.csv'), encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            code9 = str(r['township_code'])[:9]
            town_name_by9[code9] = r['township_name']
            town12_by9[code9] = r['township_code']

    d03_rows = []
    with gzip.open(os.path.join(tmp, 'villages.csv.gz'), 'rt', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if str(r['county_code']).startswith(CHANGSHA_CODE):
                r['d03_town_name'] = town_name_by9.get(str(r['town_code']), None)
                d03_rows.append(r)
    print(f'T02 长沙在域村面记录 {len(t02)}；D03 长沙村级行 {len(d03_rows)}')

    # 索引：D03 (county, village_name) -> [rows]
    d03_by_name = collections.defaultdict(list)
    for r in d03_rows:
        d03_by_name[(r['county_name'], r['village_name'])].append(r)
    # 索引：D03 (county, town_name, village_name) -> rows
    d03_by_full = collections.defaultdict(list)
    for r in d03_rows:
        d03_by_full[(r['county_name'], r['d03_town_name'], r['village_name'])].append(r)

    t02_rows = []
    for d in t02:
        cn, vn, tn = d['XJXZQMC'], d['CJDCQMC'], d['XZXZQMC']
        same_town = d03_by_full.get((cn, tn, vn), [])
        same_name = d03_by_name.get((cn, vn), [])
        if same_town:
            status = 'PRESENT_SAME_TOWN'
        elif same_name:
            status = 'PRESENT_OTHER_TOWN_OR_TOWN_RENAMED'
        else:
            status = 'ABSENT_IN_D03_CURRENT'
        t02_rows.append({
            't02_fid': int(d['FID']),
            't02_village_code': d['CJDCQDM'],
            'village_name': vn,
            't02_town_name': tn,
            't02_town_code': d['XZXZQDM'],
            'county_name': cn,
            'status': status,
            'd03_types': sorted({x['type'] for x in same_town or same_name}),
            'd03_village_codes': sorted({x['village_code'] for x in same_town or same_name}),
            'd03_town_names': sorted({x['d03_town_name'] for x in same_town or same_name}),
            'd03_town_codes': sorted({x['town_code'] for x in same_town or same_name}),
        })

    # 反向：D03 有 / T02 无（更名、新设候选）
    t02_full = {(r['county_name'], r['t02_town_name'], r['village_name']) for r in t02_rows}
    t02_name = {(r['county_name'], r['village_name']) for r in t02_rows}
    d03_only = []
    for r in d03_rows:
        key_full = (r['county_name'], r['d03_town_name'], r['village_name'])
        key_name = (r['county_name'], r['village_name'])
        if key_full in t02_full:
            continue
        d03_only.append({
            'county_name': r['county_name'], 'd03_town_name': r['d03_town_name'],
            'd03_town_code': r['town_code'], 'village_name': r['village_name'],
            'type': r['type'], 'village_code': r['village_code'],
            'same_name_exists_in_t02_other_town': key_name in t02_name,
        })

    # 逐镇差异（只对 T02 出现过的镇）
    towns_focus = sorted({(r['county_name'], r['t02_town_name'], r['t02_town_code']) for r in t02_rows})
    per_town = []
    for cn, tn, tc in towns_focus:
        t_side = sorted({r['village_name'] for r in t02_rows
                         if r['county_name'] == cn and r['t02_town_name'] == tn})
        d_side = sorted({r['village_name'] for r in d03_rows
                         if r['county_name'] == cn and r['d03_town_name'] == tn})
        per_town.append({
            'county_name': cn, 't02_town_name': tn, 't02_town_code': tc,
            'd03_town_name': tn if d_side else None,
            'd03_town_code': (town12_by9.get(d03_rows and
                next((r['town_code'] for r in d03_rows
                      if r['county_name'] == cn and r['d03_town_name'] == tn), ''), None)),
            'n_t02_villages': len(t_side), 'n_d03_units': len(d_side),
            't02_only': sorted(set(t_side) - set(d_side)),
            'd03_only': sorted(set(d_side) - set(t_side)),
            'common': len(set(t_side) & set(d_side)),
        })

    # 重点对象
    focus = [
        ('永福村', '永和镇'), ('蓝塘寺村', '乔口镇'), ('云山村', '官渡镇'),
        ('云山村', '横市镇'), ('清江村', '社港镇'), ('清江村', '中和镇'),
        ('合金村', '横市镇'), ('福胜村', '雨敞坪镇'), ('华鑫市村', '道林镇'),
        ('繁荣村', '坝塘镇'), ('金屏村', '跳马镇'),
        ('金盆丘村', '青竹湖镇'), ('新源村', '青竹湖镇'), ('霞凝村', '青竹湖镇'),
        ('植基村', '青竹湖镇'), ('竹隐村', '新港镇'), ('兴联村', '新港镇'),
        ('新安寺村', '新港镇'),
    ]
    focus_rows = []
    for vn, tn in focus:
        t_hit = [r for r in t02_rows if r['village_name'] == vn and r['t02_town_name'] == tn]
        ttown = t_hit[0]['t02_town_code'] if t_hit else None
        d_hit = [r for r in d03_rows if r['county_name'] == (t_hit[0]['county_name'] if t_hit else None)
                 and r['village_name'] == vn and r['d03_town_name'] == tn]
        d_name = [r for r in d03_rows if r['county_name'] == (t_hit[0]['county_name'] if t_hit else None)
                  and r['village_name'] == vn]
        cur = [r for r in d03_rows if r['county_name'] == (t_hit[0]['county_name'] if t_hit else None)
               and r['d03_town_name'] == tn]
        focus_rows.append({
            'village_name': vn, 't02_town_name': tn,
            't02_found': bool(t_hit),
            't02_village_code': t_hit[0]['t02_village_code'] if t_hit else None,
            'd03_same_name_same_town': bool(d_hit),
            'd03_same_name_anywhere_in_county': bool(d_name),
            'd03_same_name_other_towns': sorted({x['d03_town_name'] for x in d_name
                                                 if x['d03_town_name'] != tn}),
            'd03_types': sorted({x['type'] for x in d_hit or d_name}),
            'd03_village_codes': sorted({x['village_code'] for x in d_hit or d_name}),
            'd03_current_units_in_town': sorted({(x['village_name'], x['type']) for x in cur}),
        })

    counts = {
        't02_changsha_village_records': len(t02_rows),
        'd03_changsha_village_rows': len(d03_rows),
        'present_same_town': sum(1 for r in t02_rows if r['status'] == 'PRESENT_SAME_TOWN'),
        'present_other_town_or_town_renamed': sum(
            1 for r in t02_rows if r['status'] == 'PRESENT_OTHER_TOWN_OR_TOWN_RENAMED'),
        'absent_in_d03_current': sum(1 for r in t02_rows if r['status'] == 'ABSENT_IN_D03_CURRENT'),
        'd03_only_units': len(d03_only),
    }

    out = {
        'gate_id': 'R12-D03-CURRENT-GAZETTEER-CROSSCHECK',
        'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
        'script': 'scripts/r12_d03_crosscheck.py',
        'script_version': 'v2（修正乡镇码连接键：townships.csv 12 位 → villages.csv 9 位前缀；村级匹配走乡镇名）',
        'source_provenance': {
            'd03_dataset': 'nbsetsail/real-china-division v0.3.0（仓库 data/t01/raw/D03/ 已注册）',
            'd03_license': '代码 MIT / 数据 CC-BY-4.0',
            'd03_authorization_state': '未授权（PASS-with-conditions），见 data/t01/reports/D03-master-dataset-register.md',
            'd03_data_as_of': '2025-12-31（县级年度版口径；村级为地名库现势）',
            'd03_file_sha256': shas,
            'evidence_grade': 'C（可追溯二手资料）——不得表述为「国家统计局官方」「官方数据」',
            'known_limits': [
                'publisher 声称底库为「国家地名信息库行政区划接口」，未独立核实',
                'D03 变更事件只到 3 级（GB/T 2260 逐年快照差分），无村级沿革事件',
                'D03 部分村级代码沿用旧县级码（如 430124…），匹配以（县名, 镇名, 村名）为准',
                '村级清单为「地名库现势」，不是法定名录，不能单独作为「现行行政村」结论',
                'D03 内部 type 与代码尾段（2161=行政村 / 2162=社区）存在不一致（如社港村 2162 码但 type=行政村）',
            ],
        },
        'counts': counts,
        't02_records': t02_rows,
        'per_town_diff': per_town,
        'd03_only_units': d03_only,
        'focus_entities': focus_rows,
        'interpretation_rules': [
            'PRESENT_SAME_TOWN：同名同镇单位在 D03 现势名录中仍存在（C 级存在证据）',
            'PRESENT_OTHER_TOWN_OR_TOWN_RENAMED：同名单位在 D03 现势存在，但所在镇名与 T02 不同 → 镇改设或单位迁移',
            'ABSENT_IN_D03_CURRENT：T02 有该名称而 D03 现势无 → 只能推断「不在 D03 现势名录」，'
            '不能直接判撤销（可能更名、合并、统计口径调整）',
            'D03 有 / T02 无：更名、新设、拆分候选 → 须与官方公告核对',
            '任何结论都不得替代官方行政区划调整公告或现行名录（A/B 级）',
        ],
        'prohibitions': [
            '不修改 T02 / D03 / frozen/beijing-baseline-v1/ / λ 默认值',
            '不签发 G10 / G11',
            'D03 未授权 → 本产物为研究筛查账本，不构成执行授权',
        ],
    }
    with open(DEST, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', DEST)
    print('sha256', hashlib.sha256(open(DEST, 'rb').read()).hexdigest())
    print('counts', json.dumps(counts, ensure_ascii=False))
    print('\n--- 重点对象 ---')
    for r in focus_rows:
        print(f"  {r['village_name']:6s}/{r['t02_town_name']:6s} "
              f"same_town={str(r['d03_same_name_same_town']):5s} "
              f"anywhere={str(r['d03_same_name_anywhere_in_county']):5s} "
              f"types={r['d03_types']} other_towns={r['d03_same_name_other_towns']}")
    print('\n--- 重点镇差异 ---')
    for p in per_town:
        if p['county_name'] in ('浏阳市', '望城区', '岳麓区', '开福区', '雨花区', '宁乡市') and (
                p['t02_only'] or p['d03_only']) and p['n_t02_villages'] >= 3:
            print(f"  {p['county_name']} {p['t02_town_name']} (T02 {p['n_t02_villages']} / D03 {p['n_d03_units']}) "
                  f"common={p['common']}")
            print(f"      T02 only: {p['t02_only']}")
            print(f"      D03 only: {p['d03_only']}")


if __name__ == '__main__':
    main()
