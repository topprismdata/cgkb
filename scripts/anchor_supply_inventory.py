"""WP2 公开「社区关联点位」供给盘点（长沙）。

目的：测量公开数据能否提供符合 CB-GCN Definition 2 的**带社区归属标签的关联点位**
输入，并给出唯一社区级供给矩阵与 GPT 指定的 7 项指标。

**三类关系分离**：本模块只产出**名称关联候选**。实体身份确认与空间归属确认
不在本模块能力范围（后者在长沙无社区几何 → NOT_VERIFIABLE）。

数据源（全部实测，不预判）：
  1. place=quarter / place=neighbourhood 节点
  2. 名称含 居委会/社区居委会/居民委员会/社区服务站/社区服务中心/党群服务中心 的任意要素
  3. amenity=community_centre / amenity=townhall / office=community_centre
  4. 名称含「社区」的建筑物（弱标签候选）
  5. 地址字段含「社区」的要素（弱标签候选）
  6. 公开社区管辖楼栋名录（检索证据 → 实测是否存在）
  7. 公开四至描述（检索证据 → 实测是否存在）
"""
import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_analysis import match_anchor_names  # noqa: E402
from changsha_community import (CS_DISTRICTS, D03_VILL, PROJ,  # noqa: E402
                                load_d03_communities, load_osm_districts)

PBF = Path(os.environ.get('CGKB_SUPPLY_PBF',
                          ROOT / 'data/t02/changsha-region-national.osm.pbf'))
OUT_DIR = ROOT / 'build-output/changsha-pilot-v1'
OUT_TAG = os.environ.get('CGKB_SUPPLY_TAG', 'v3')
COMMUNITY_PATTERN = '居委会|社区居委会|居民委员会|社区服务站|社区服务中心|党群服务中心|社区事务受理服务中心'


def load_d03_communities_id():
    """D03 社区（type=社区）by 区名，每条带**稳定 18 位 D03 编码**（entity_id）。

    R03-06 更正引入：以名称为键会把跨区同名社区折叠成一条，
    导致分子（唯一名）与分母（行数）不同源。实体身份一律以 D03 village code 为准。
    """
    import gzip
    with gzip.open(D03_VILL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    out = {}
    for code, name in CS_DISTRICTS:
        vs = (vg.get(code) or {}).get('villages') or []
        out[name] = [{'id': v.get('code') or f"{code}:{v.get('name')}",
                      'name': v['name'], 'town': v.get('town')}
                     for v in vs if (v.get('type') or '') == '社区']
    return out


def run_osmium(args):
    r = subprocess.run(['osmium'] + args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"osmium failed: {args}\n{r.stderr[:400]}")


def extract(expr, tag_filter=None):
    """用 osmium tags-filter 抽要素，返回 [{'id','name','type','x','y','tags'}]。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        pf = Path(td) / 'f.pbf'
        run_osmium(['tags-filter', str(PBF), expr, '-o', str(pf), '--overwrite'])
        gj = Path(td) / 'f.json'
        run_osmium(['export', '-f', 'json', '-u', 'type_id', str(pf), '-o', str(gj),
                    '--overwrite'])
        data = json.loads(gj.read_text(encoding='utf-8'))
    out = []
    for feat in data.get('features', []):
        props = feat.get('properties') or {}
        geom = feat.get('geometry') or {}
        t = geom.get('type')
        c = geom.get('coordinates')
        x = y = None
        if t == 'Point':
            x, y = c[0], c[1]
        elif t == 'Polygon' and c:
            ring = c[0][:-1]
            x = sum(q[0] for q in ring) / len(ring)
            y = sum(q[1] for q in ring) / len(ring)
        elif t == 'MultiPolygon' and c:
            pts = [q for poly in c for q in poly[0][:-1]]
            x = sum(q[0] for q in pts) / len(pts)
            y = sum(q[1] for q in pts) / len(pts)
        elif t == 'LineString' and c:
            x = sum(q[0] for q in c) / len(c)
            y = sum(q[1] for q in c) / len(c)
        if x is None:
            continue
        # osmium export -u type_id 把唯一 ID 放在 **feature 层**的 "id" 字段，
        # 不在 properties 里（实测：properties 无 '@id'）→ 读错会导致去重把整表压成 1 条
        fid = feat.get('id') or props.get('@id') or props.get('id') or ''
        out.append({'id': fid, 'name': (props.get('name') or '').strip(),
                    'osm_type': (props.get('@type') or ''), 'x': x, 'y': y,
                    'tags': {k: v for k, v in props.items() if not k.startswith('@')}})
    return out


def extract_by_key_regex(key_exprs, pattern, tag_keys=('name',), control=None, stats=None):
    """按**键**用 osmium 抽取，再在 Python 侧对**实际 tag 值**做正则匹配。

    为什么不能写 `n/name=~正则`：`osmium tags-filter` **不支持正则运算符**
    （见 `osmium help tags-filter`：只支持 key-only、精确值、逗号列表、`!=`、
    键前缀 `key:*`、值子串 `*value` 与前缀 `value*`）。
    `n/name=~居委会|…` 会被当作**字面量**做精确匹配 → **静默返回 0 条**（假阴性）。
    实测：同一检索用本函数得 41 条真实居委会 POI，用旧写法得 0 条。

    control: (control_pattern, label) —— 已知必须命中的对照；命中 0 则抛错（不允许静默假阴性）。
    stats: 可选 dict，写入 control_hits / keys_selected / pattern 供产物留证。
    """
    import re
    feats, seen = [], set()
    for e in key_exprs:
        for f in extract(e):
            fid = f['id']
            if fid in seen:
                continue
            seen.add(fid)
            feats.append(f)
    rx = re.compile(pattern)
    out = []
    for f in feats:
        for tk in tag_keys:
            v = f['tags'].get(tk)
            if v and rx.search(v):
                out.append(f)
                break
    rec = {'pattern': pattern, 'keys_selected': list(key_exprs),
           'tag_keys': list(tag_keys), 'n_selected': len(feats), 'n_hit': len(out)}
    if control is not None:
        cpat, clabel = control
        crx = re.compile(cpat)
        n_ctl = sum(1 for f in feats
                    if any(f['tags'].get(tk) and crx.search(f['tags'][tk]) for tk in tag_keys))
        if n_ctl == 0:
            raise RuntimeError(
                f'检索管线自检失败：对照「{clabel}」命中 0 条 → 检索口径已损坏，拒绝产出静默假阴性结果')
        rec['control_pattern'] = cpat
        rec['control_hits'] = n_ctl
    if stats is not None:
        stats.update(rec)
    return out


def main():
    dist_geoms = load_osm_districts()
    names = list(dist_geoms)
    tree = STRtree([dist_geoms[n] for n in names])

    def district_of(x, y):
        pt = Point(x, y)
        for idx in tree.query(pt):
            if dist_geoms[names[idx]].contains(pt):
                return names[idx]
        return None

    sources = {}

    # ---------- 检索管线自检（R03-06a）----------
    # osmium tags-filter 只支持 key-only / 精确值 / 逗号列表 / != / key:* / *value / value*，
    # **不支持正则运算符**；写 `=~` 会被当字面量精确匹配 → 静默 0 条。
    # 自检用文档支持的子串通配 `n/name=*社区`：长沙已知存在社区 POI → 必须命中，否则整轮检索不可信。
    pipeline_control = extract('n/name=*社区')
    if not pipeline_control:
        raise RuntimeError(
            '检索管线自检失败：文档支持的 `n/name=*社区` 命中 0 条 → osmium 检索口径已损坏，'
            '拒绝产出静默假阴性结果')
    print(f'PIPELINE CONTROL: n/name=*社区 → {len(pipeline_control)} 命中（自检通过）')

    # --- 1. place 锚点 ---
    place_nodes = extract('n/place=quarter') + extract('n/place=neighbourhood')
    for s in place_nodes:
        s['district'] = district_of(s['x'], s['y'])
    sources['place_anchor'] = {
        'expr': 'n/place=quarter + n/place=neighbourhood',
        'total': len(place_nodes),
        'in_changsha': sum(1 for s in place_nodes if s['district']),
        'named': sum(1 for s in place_nodes if s['name']),
        'unnamed': sum(1 for s in place_nodes if not s['name']),
        'elements': place_nodes,
    }

    # --- 2. 名称含"居委会/社区服务中心"等 ---
    # R03-06a 更正：旧写法 `n/name=~正则` 会被 osmium 当**字面量**精确匹配 → 静默 0 条（假阴性）。
    # 现按 osmium 文档支持的**键选择**抽取，再在 Python 侧对 name 实际值做正则；并带已知命中对照。
    comm_stats = {}
    comm_like = extract_by_key_regex(
        ('n/name', 'w/name', 'r/name'), COMMUNITY_PATTERN, tag_keys=('name',),
        control=('社区', 'name 含「社区」（长沙已知存在社区 POI）'), stats=comm_stats)
    for s in comm_like:
        s['district'] = district_of(s['x'], s['y'])
    sources['community_office'] = {
        'expr': f'name 正则 {COMMUNITY_PATTERN} (node/way/relation；键选择+Python 正则)',
        'total': len(comm_like),
        'in_changsha': sum(1 for s in comm_like if s['district']),
        'named': sum(1 for s in comm_like if s['name']),
        'unnamed': sum(1 for s in comm_like if not s['name']),
        'elements': comm_like,
        'query_stats': comm_stats,
    }

    # --- 3. tag 型社区设施 ---
    tagged = []
    for expr in ('nwr/amenity=community_centre', 'nwr/office=community_centre',
                 'nwr/amenity=townhall'):
        tagged += extract(expr)
    seen = set()
    tagged = [s for s in tagged if not (s['id'] in seen or seen.add(s['id']))]
    for s in tagged:
        s['district'] = district_of(s['x'], s['y'])
    sources['tagged_community_facility'] = {
        'expr': 'amenity=community_centre | office=community_centre | amenity=townhall',
        'total': len(tagged),
        'in_changsha': sum(1 for s in tagged if s['district']),
        'named': sum(1 for s in tagged if s['name']),
        'unnamed': sum(1 for s in tagged if not s['name']),
        'elements': tagged,
    }

    # --- 4. 名称含"社区"的建筑物 ---
    bld = extract('w/building')
    bld_comm = [s for s in bld if '社区' in s['name']]
    for s in bld_comm:
        s['district'] = district_of(s['x'], s['y'])
    sources['building_named_community'] = {
        'expr': 'w/building 且 name 含「社区」',
        'total': len(bld_comm),
        'in_changsha': sum(1 for s in bld_comm if s['district']),
        'named': len(bld_comm), 'unnamed': 0,
        'elements': bld_comm,
    }

    # --- 5. 地址含"社区" ---
    addr_stats = {}
    addr = extract_by_key_regex(
        ('nwr/addr:street', 'nwr/addr:place', 'nwr/addr:suburb', 'nwr/addr:neighbourhood'),
        '社区', tag_keys=('addr:street', 'addr:place', 'addr:suburb', 'addr:neighbourhood'),
        stats=addr_stats)
    for s in addr:
        s['district'] = district_of(s['x'], s['y'])
    sources['address_contains_community'] = {
        'expr': 'addr:street|place|suburb|neighbourhood 值含「社区」（键选择+Python 正则）',
        'total': len(addr),
        'in_changsha': sum(1 for s in addr if s['district']),
        'named': sum(1 for s in addr if s['name']),
        'unnamed': sum(1 for s in addr if not s['name']),
        'elements': addr,
        'query_stats': addr_stats,
    }

    # --- 6/7. 楼栋名录 / 四至描述：实测检索 ---
    # R03-06a 更正：旧写法全部使用 `=~`（osmium 不支持正则）→ 恒为 0（假阴性）。
    # 现改为：键选择 + Python 正则；每组检索都记录键侧选中数与命中数。
    search_evidence = {}
    for label, key_exprs, pattern, tag_keys in (
        ('building_roster',
         ('nwr/addr:housenumber', 'nwr/building:community', 'nwr/addr:building'),
         r'社区|小区|组团|苑|村|幢|栋|号', ('addr:housenumber', 'building:community', 'addr:building')),
        ('boundary_description',
         ('nwr/description', 'nwr/boundary', 'nwr/note'),
         r'四至|东至|南至|西至|北至', ('description', 'boundary', 'note')),
    ):
        st = {}
        got = extract_by_key_regex(key_exprs, pattern, tag_keys=tag_keys, stats=st)
        search_evidence[label] = {
            'method': 'osmium 键选择 + Python 正则（不再使用 osmium 的 =~ ）',
            'keys_selected': list(key_exprs),
            'pattern': pattern,
            'n_selected': st.get('n_selected'),
            'total_hits': len(got),
            'available': len(got) > 0,
        }

    # ---------- 名称关联（对 D03 长沙社区，按稳定 18 位 D03 编码归属）----------
    # R03-06 更正（2026-12-02）：原实现有两处同源缺陷——
    #   (a) `supply[dname][sname] += 1` 记的是**外层循环残留变量 dname**（过期区名），不是匹配到的 dnm；
    #   (b) `counts` 以**社区名**为键，名称在多区重复时被字典折叠 → 分子按唯一名、去重后计数，
    #       分母却是 841 行 → zero/single/multi 与分母不同源（表现为 zero=824、single=0、multi=0，
    #       而 841−824=17 实为**同名重复行**，不是「有候选的社区数」）。
    # R03-06b 更正（2026-12-02 晚）：匹配**范围**也须改——原为全局匹配（全市锚点 × 全市社区名），
    #   跨区同名社区会互相抢匹配（one_to_many 8 vs 逐区 2）→ 7 个本应成立的配对被判歧义丢弃
    #   （place 来源：全局 98 个社区 vs 逐区 105 个社区，与 anchor-match.json 的逐区口径差 7）。
    #   现改为**逐区匹配**（与 anchor_analysis/changsha_community 的既有口径一致，且空间自洽）：
    #   区 D 的候选要素只与区 D 的社区名匹配 → 归属天然确定，不再需要「按锚点所在区消歧」的补丁。
    d03_by_d = load_d03_communities_id()
    entities = []           # [{'id','name','district'}]
    for _c, dname in CS_DISTRICTS:
        for c in d03_by_d.get(dname, []):
            entities.append({'id': c['id'], 'name': c['name'], 'district': dname})
    by_name = defaultdict(list)
    for e in entities:
        by_name[e['name']].append(e)
    d03_names = [e['name'] for e in entities]
    by_district = defaultdict(list)
    for e in entities:
        by_district[e['district']].append(e)

    per_source_match = {}
    supply = defaultdict(lambda: defaultdict(int))
    point_by_community = defaultdict(list)
    attribution_unresolved = 0
    attribution_by_district = defaultdict(int)
    for sname, sdata in sources.items():
        els = [e for e in sdata['elements'] if e['district'] and e['name']]
        # 主口径：逐区匹配（空间自洽，与 anchor-match.json 同口径）
        n_matched = n_o2m = n_m2o = n_sub = 0
        amb_pairs = 0
        for _c, dname in CS_DISTRICTS:
            comms_d = by_district.get(dname) or []
            anchors_d = defaultdict(list)
            for e in els:
                if e['district'] == dname:
                    anchors_d[e['name']].append(e)
            if not comms_d or not anchors_d:
                continue
            res = match_anchor_names(list(anchors_d), [c['name'] for c in comms_d],
                                     qualifiers=('长沙',))
            name2id = {c['name']: c['id'] for c in comms_d}
            n_matched += len(res['matched'])
            n_o2m += len(res['one_to_many'])
            n_m2o += len(res['many_to_one'])
            amb_pairs += len(res['one_to_many']) + len(res['many_to_one'])
            n_sub += res['substring_only_hits']
            for dnm, aname in res['matched']:
                cid = name2id.get(dnm)
                if cid is None:
                    attribution_unresolved += 1
                    continue
                supply[cid][sname] += 1
                for e in anchors_d.get(aname, []):
                    point_by_community[cid].append((sname, e['x'], e['y']))
        # 副口径：全局匹配（保留以量化「跨区同名竞争」造成的丢失，不作主口径）
        res_g = match_anchor_names([e['name'] for e in els], d03_names, qualifiers=('长沙',))
        per_source_match[sname] = {
            'candidate_elements': len(els),
            'matched_pairs': n_matched,
            'match_scope': 'per-district（主口径，与 anchor-match.json 同口径）',
            'one_to_many': n_o2m,
            'many_to_one': n_m2o,
            'ambiguity_pairs': amb_pairs,
            'ambiguity_rate_pct': round(amb_pairs / max(1, len(entities)) * 100, 2),
            'substring_only_hits': n_sub,
            'matched_pairs_global_scope': len(res_g['matched']),
            'one_to_many_global_scope': len(res_g['one_to_many']),
            'pairs_lost_to_cross_district_competition': n_matched - len(res_g['matched']),
        }

    # ---------- 7 项指标（分母 = 实体行数，实体 = 稳定 D03 编码）----------
    n_comm = len(entities)
    counts = {e['id']: sum(supply[e['id']].values()) for e in entities}
    zero = sum(1 for v in counts.values() if v == 0)
    single = sum(1 for v in counts.values() if v == 1)
    multi = sum(1 for v in counts.values() if v >= 2)
    covered = single + multi
    unique_names = len(by_name)
    collision_names = sum(1 for _n, l in by_name.items() if len(l) > 1)
    # 空间离散度：多点位社区的最大两两距离（km）
    disps = []
    for dn, pts in point_by_community.items():
        if len(pts) < 2:
            continue
        km = [(PROJ.to_km(x, y)[0], PROJ.to_km(x, y)[1]) for _s, x, y in pts]
        mx = 0.0
        for i in range(len(km)):
            for j in range(i + 1, len(km)):
                d = ((km[i][0] - km[j][0]) ** 2 + (km[i][1] - km[j][1]) ** 2) ** 0.5
                mx = max(mx, d)
        disps.append(mx)
    # 跨源空间一致性：同一社区被 ≥2 个来源覆盖时，同一来源内部与跨来源的距离对比
    by_comm_src = defaultdict(lambda: defaultdict(list))
    for dn, pts in point_by_community.items():
        for sname, x, y in pts:
            by_comm_src[dn][sname].append(PROJ.to_km(x, y))
    within, cross = [], []
    for dn, per_src in by_comm_src.items():
        srcs = list(per_src)
        for i in range(len(srcs)):
            for j in range(i + 1, len(srcs)):
                for a in per_src[srcs[i]]:
                    for b in per_src[srcs[j]]:
                        cross.append(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5)
        for sname, pts in per_src.items():
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    within.append(((pts[i][0] - pts[j][0]) ** 2
                                    + (pts[i][1] - pts[j][1]) ** 2) ** 0.5)
    # 歧义率（跨全部来源）
    amb_pairs = sum(v['one_to_many'] + v['many_to_one'] for v in per_source_match.values())
    # 与论文对比
    paper_points, paper_comms = 18877, 180

    metrics = {
        'd03_communities_changsha': n_comm,
        'entity_key': 'D03 village code (18 位)',
        'd03_community_unique_names': unique_names,
        'duplicate_name_rows': n_comm - unique_names,
        'name_collision_names': collision_names,
        'zero_anchor_communities': zero,
        'zero_anchor_pct': round(zero / n_comm * 100, 2),
        'single_anchor_communities': single,
        'single_anchor_pct': round(single / n_comm * 100, 2),
        'multi_anchor_communities': multi,
        'multi_anchor_pct': round(multi / n_comm * 100, 2),
        'candidate_coverage_by_id': covered,
        'candidate_coverage_by_id_pct': round(covered / n_comm * 100, 2),
        'attribution_unresolved_pairs': attribution_unresolved,
        'attribution_breakdown': dict(attribution_by_district),
        'spatial_dispersion_km': {
            'n_multi_point_communities': len(disps),
            'median_max_pairwise_km': round(sorted(disps)[len(disps) // 2], 3) if disps else None,
            'mean_max_pairwise_km': round(sum(disps) / len(disps), 3) if disps else None,
            'p90_max_pairwise_km': round(sorted(disps)[int(len(disps) * 0.9)], 3) if disps else None,
        },
        'ambiguous_pairs_total': amb_pairs,
        'ambiguity_rate_pct': round(amb_pairs / max(1, n_comm) * 100, 2),
        'cross_source_consistency': {
            'n_cross_source_pairs': len(cross),
            'median_cross_source_km': round(sorted(cross)[len(cross) // 2], 3) if cross else None,
            'median_within_source_km': round(sorted(within)[len(within) // 2], 3) if within else None,
            'note': '跨来源点位距离 vs 同来源内点位距离；越接近说明多来源互相支持',
        },
        'paper_comparison': {
            'paper_communities': paper_comms, 'paper_points': paper_points,
            'paper_points_per_community': round(paper_points / paper_comms, 2),
            'changsha_points_total': sum(v['candidate_elements'] for v in per_source_match.values()),
            'changsha_matched_pairs_total': sum(v['matched_pairs'] for v in per_source_match.values()),
            'changsha_points_per_community': round(
                sum(v['matched_pairs'] for v in per_source_match.values()) / n_comm, 3),
            'caveat': '非严格同口径：论文点位为社区工作人员录入的带标签点位；'
                      '本项目为公开数据名称关联候选。',
        },
    }

    # ---------- 供给矩阵 ----------
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    src_names = list(sources)
    with open(OUT_DIR / f'supply-matrix-{OUT_TAG}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['d03_id', 'd03_name', 'district', 'total_candidates'] + src_names)
        for e in entities:
            row = [e['id'], e['name'], e['district'], counts.get(e['id'], 0)]
            row += [supply[e['id']].get(s, 0) for s in src_names]
            w.writerow(row)

    payload = {
        'product': 'anchor_supply_inventory',
        'version': OUT_TAG,
        'input_pbf': str(PBF),
        'input_pbf_bytes': PBF.stat().st_size,
        'supersedes': 'anchor-supply-inventory.json (v1) —— v1 的 zero/single/multi 与矩阵'
                      '按社区名去重计数、与 841 行分母不同源，且匹配对记到了过期区名变量上，已作废',
        'scope': '长沙市 D03 社区（实体 = 稳定 18 位 D03 编码）',
        'metric_disclaimer': '本表为名称关联候选，不是已确认社区关联点位；'
                             '空间归属在长沙无社区几何，记 NOT_VERIFIABLE',
        'source_inventory': {k: {kk: vv for kk, vv in v.items() if kk != 'elements'}
                             for k, v in sources.items()},
        'source_match': per_source_match,
        'availability_search': search_evidence,
        'metrics': metrics,
        'n_matrix_rows': n_comm,
    }
    out_json = OUT_DIR / f'anchor-supply-inventory-{OUT_TAG}.json'
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(metrics, ensure_ascii=False, indent=1))
    print('PBF =', PBF)
    print(f'WROTE {out_json.name} + supply-matrix-{OUT_TAG}.csv')


if __name__ == '__main__':
    main()
