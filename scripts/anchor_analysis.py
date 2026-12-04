"""锚点分析模块：抽取 / 最近锚分配 / 锚点缺失扰动实验 / 名称关联消歧。

口径（项目 D10）：全部为启发式对自身的结构诊断，不是对真值的精度。

2026-12-01 GPT 方法论裁决后的口径修正（本文件为修正后的唯一实现，旧实现已删除）：
- **距离度量**：旧实现直接在经纬度上算欧氏距离，且用「度 × 111」换算 km —— 在长沙 28.2°N
  高估 x 方向 ~13%。现统一为**局部等距圆柱投影**后的 km 平面距离
  （`LocalProjection`）。调用方必须先把坐标投影到 km，再传入本模块。
- **跨区分配**：旧实现对全市单元做全市最近锚 → 长沙实测 19.9% 单元跨区（芙蓉区 100%）。
  现支持按候选集约束（`candidates_by_unit`），主口径为**区内约束**；零锚区保持未分配，
  不由邻区吸附。全市口径作为敏感性对照保留。
- **n_i 分母**：空邻域锚单列（`mean_n_i_nonempty` / `empty_neighborhoods`），
  不再把空锚计入均值；另给面积加权值。
- **名称关联**：旧实现 substring 命中即计匹配且不统计歧义。现返回
  一对一 / 一对多 / 多对一 / 未消歧 的完整结构（`match_anchor_names`）。
- **三类关系分离**：本模块只做**名称关联**。实体身份确认与空间归属确认
  不在本模块能力范围内（后者在本项目缺社区几何时记 NOT_VERIFIABLE）。
- `leave_anchor_out` 的 outside_neighborhood_ripple 恒为 0（最近邻局部性，构造保证）
  ——只作 sanity check，**不作结论**；信息量在 n_i 分布 / 碎片数 / 重吸附位移 /
  归属变动面积占比。
"""
import json
import math
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

EARTH_RADIUS_KM = 6371.0088


class LocalProjection:
    """局部等距圆柱投影（equirectangular，x 方向按参考纬度的 cos 缩放）。

    在 ~200 km 范围内相对球面/椭球面的尺度误差 < 0.1%（O((d/R)^2·d) 量级），
    远小于本项目使用的 km 级判据。选它是因为本机无 pyproj，且该投影可完全复现。
    """

    def __init__(self, lat0, lon0=0.0):
        self.lat0 = float(lat0)
        self.lon0 = float(lon0)
        self._k = math.cos(math.radians(self.lat0))

    @property
    def km_per_deg_lat(self):
        return math.pi * EARTH_RADIUS_KM / 180.0

    @property
    def km_per_deg_lon(self):
        return self.km_per_deg_lat * self._k

    def to_km(self, lon, lat):
        return ((lon - self.lon0) * self.km_per_deg_lon,
                (lat - self.lat0) * self.km_per_deg_lat)

    def project_items(self, items, x_key='x', y_key='y', suffix='_km'):
        """返回新列表：原字段保留，追加 (x_key+suffix, y_key+suffix) 两个 km 坐标。"""
        out = []
        for it in items:
            d = dict(it)
            d[x_key + suffix], d[y_key + suffix] = self.to_km(it[x_key], it[y_key])
            out.append(d)
        return out


def load_anchors(pbf_path, values=('place=quarter', 'place=neighbourhood')):
    """从 OSM pbf 抽取带 name 的 point 锚点。values 是 tag=value 列表。"""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / 'anchors.pbf'
        exprs = [f'n/{v}' for v in values]
        subprocess.run(['osmium', 'tags-filter', str(pbf_path), *exprs,
                        '-o', str(out), '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        gj = Path(td) / 'anchors.geojson'
        # -u type_id 必须加：否则 osmium export 的 JSON 不含 @id，唯一性无法核对
        subprocess.run(['osmium', 'export', str(out), '-f', 'json', '-u', 'type_id',
                        '-o', str(gj), '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        data = json.loads(gj.read_text(encoding='utf-8'))

    anchors = []
    for feat in data.get('features', []):
        props = feat.get('properties') or {}
        name = (props.get('name') or '').strip()
        if not name:
            continue
        geom = feat.get('geometry') or {}
        if geom.get('type') != 'Point':
            continue
        x, y = geom['coordinates'][0], geom['coordinates'][1]
        # osmium export -u type_id 把唯一 ID 放在 feature 层的 "id" 字段
        osm_id = feat.get('id') or props.get('@id') or props.get('id') or ''
        anchors.append({'name': name, 'place': props.get('place'), 'x': x, 'y': y,
                        'osm_id': osm_id})
    return anchors


# ---------------------------------------------------------------- 最近锚分配

def _distance_matrix(units_km, anchors_km):
    """(n_units, n_anchors) 的 km 欧氏距离矩阵。"""
    ux = np.array([u['x_km'] for u in units_km], dtype=float)
    uy = np.array([u['y_km'] for u in units_km], dtype=float)
    ax = np.array([a['x_km'] for a in anchors_km], dtype=float)
    ay = np.array([a['y_km'] for a in anchors_km], dtype=float)
    dx = ux[:, None] - ax[None, :]
    dy = uy[:, None] - ay[None, :]
    return np.sqrt(dx * dx + dy * dy)


def assign_nearest(units_km, anchors_km, candidates_by_unit=None):
    """每单元 → 最近锚（锚索引, 距离 km）。

    units_km / anchors_km 必须已投影到 km（字段 x_km / y_km）。
    candidates_by_unit: 每个单元允许的锚索引集合（None = 不约束）。
    约束集合为空 → 该单元记为未分配（返回 (None, inf)），不由邻区吸附。
    """
    if not units_km:
        return []
    if not anchors_km:
        return [(None, float('inf'))] * len(units_km)
    D = _distance_matrix(units_km, anchors_km)
    out = []
    for i in range(len(units_km)):
        if candidates_by_unit is None:
            j = int(np.argmin(D[i]))
            out.append((j, float(D[i, j])))
        else:
            cand = candidates_by_unit[i]
            if not len(cand):
                out.append((None, float('inf')))
                continue
            sub = D[i, cand]
            k = int(np.argmin(sub))
            out.append((int(cand[k]), float(sub[k])))
    return out


# ------------------------------------------------------- 锚点缺失扰动实验

def leave_anchor_out(units_km, anchors_km, candidates_by_unit=None,
                     unit_area_km2=None):
    """锚点缺失扰动实验（GPT 改名：原 leave-anchor-out 稳定性实验）。

    移除每个锚后重分配，报告结构指标（**非精度**）。

    构造保证：outside_neighborhood_ripple 恒为 0（最近邻局部性）——只作 sanity check。
    信息量：n_i 分布 / 碎片数 / 重吸附位移 / 归属变动面积占比 / 空邻域锚。
    """
    if not anchors_km or not units_km:
        return {'n_i': {}, 'fragments': {}, 'summary': {
            'units': len(units_km), 'anchors': len(anchors_km), 'cited_anchors': 0,
            'empty_neighborhoods': len(anchors_km), 'mean_n_i': 0.0,
            'mean_n_i_nonempty': 0.0, 'max_n_i': 0, 'mean_fragments': 0.0,
            'outside_neighborhood_ripple': 0, 'reassigned_area_share_pct': 0.0,
            'metric': 'local_km_projection'}}

    D = _distance_matrix(units_km, anchors_km)
    n_units, n_anchors = D.shape
    INF = float('inf')
    if candidates_by_unit is None:
        cand_mat = np.ones((n_units, n_anchors), dtype=bool)
    else:
        cand_mat = np.zeros((n_units, n_anchors), dtype=bool)
        for i, cand in enumerate(candidates_by_unit):
            for j in cand:
                cand_mat[i, j] = True

    masked = np.where(cand_mat, D, INF)
    base_idx = np.argmin(masked, axis=1)
    base_d = masked[np.arange(n_units), base_idx]
    assigned = np.isfinite(base_d)
    cited = Counter(int(j) for j in base_idx[assigned])

    areas = np.array(unit_area_km2, dtype=float) if unit_area_km2 else np.ones(n_units)
    total_area = float(areas.sum()) or 1.0

    per_anchor = {}
    frag_hist = Counter()
    outside_ripple_total = 0

    for i in range(n_anchors):
        drop = np.zeros(n_anchors, dtype=bool)
        drop[i] = True
        m = np.where(cand_mat & ~drop[None, :], D, INF)
        new_idx = np.argmin(m, axis=1)
        new_d = m[np.arange(n_units), new_idx]
        ok = np.isfinite(new_d)
        neigh_mask = assigned & (base_idx == i)
        # 该锚原有的单元在新方案下改投了谁
        idx_neigh = np.where(neigh_mask)[0]
        reabs = set()
        disps = []
        reassigned_area = 0.0
        for u_idx in idx_neigh:
            nj = int(new_idx[u_idx])
            if nj == i or not ok[u_idx]:
                continue
            reabs.add(nj)
            disps.append(float(new_d[u_idx]))
            reassigned_area += float(areas[u_idx])
        outside_changed = int(np.sum(assigned & ok & (new_idx != base_idx)
                                      & (base_idx != i)))
        outside_ripple_total += outside_changed
        per_anchor[i] = {
            'name': anchors_km[i].get('name', ''),
            'n_i': int(neigh_mask.sum()),
            'fragments': len(reabs) if neigh_mask.any() else 0,
            'median_displacement_km': (sorted(disps)[len(disps) // 2] if disps else 0.0),
            'max_displacement_km': (max(disps) if disps else 0.0),
            'reassigned_area_km2': round(reassigned_area, 4),
            'reassigned_area_share_pct': round(reassigned_area / total_area * 100, 4),
        }
        if neigh_mask.any():
            frag_hist[len(reabs)] += 1

    sizes = [v['n_i'] for v in per_anchor.values()]
    nonempty = [v for v in per_anchor.values() if v['n_i'] > 0]
    # 面积加权的 n_i：每个锚承担的面积 / 该锚的单元平均面积 → 面积代理的"单元数"
    area_weighted = []
    for i, v in per_anchor.items():
        if v['n_i'] == 0:
            continue
        a = sum(float(areas[u]) for u in range(n_units)
                if assigned[u] and int(base_idx[u]) == i)
        mean_unit_area = a / v['n_i']
        area_weighted.append((a, mean_unit_area))
    aw_mean_unit_area = (sum(a for a, _ in area_weighted) / len(area_weighted)
                         if area_weighted else 0.0)
    return {
        'n_i': per_anchor,
        'fragments': dict(frag_hist),
        'summary': {
            'units': n_units,
            'anchors': n_anchors,
            'assigned_units': int(assigned.sum()),
            'unassigned_units': int((~assigned).sum()),
            'cited_anchors': len(cited),
            'empty_neighborhoods': sum(1 for s in sizes if s == 0),
            'mean_n_i': (sum(sizes) / len(sizes)) if sizes else 0.0,
            'mean_n_i_nonempty': (sum(v['n_i'] for v in nonempty) / len(nonempty)
                                  if nonempty else 0.0),
            'max_n_i': max(sizes) if sizes else 0,
            'mean_fragments': (sum(v['fragments'] for v in nonempty) / len(nonempty)
                               if nonempty else 0.0),
            'outside_neighborhood_ripple': outside_ripple_total,
            'reassigned_area_share_pct': round(
                sum(v['reassigned_area_km2'] for v in per_anchor.values())
                / total_area * 100, 4),
            'mean_unit_area_km2_at_cited_anchors': round(aw_mean_unit_area, 6),
            'metric': 'local_km_projection',
        },
    }


# ----------------------------------------------------------- 名称关联与消歧

def normalize_name(s):
    s = (s or '').strip()
    for suf in ('社区', '居委会', '街坊', '街道', '村', '区'):
        if s.endswith(suf):
            s = s[:-len(suf)]
            break
    return s


def match_anchor_names(anchor_names, d03_names, qualifiers=()):
    """锚点名 ↔ D03 社区名：规范化 + 对称包容 + qualifier-strip，返回消歧结构。

    返回 dict：
      matched:      [(d03_name, anchor_name), ...]  一对一命中
      unmatched:    [d03_name, ...]                未命中
      one_to_many:  [(anchor_name, [d03_name, ...]), ...]
      many_to_one:  [(d03_name, [anchor_name, ...]), ...]
      n_anchors, n_d03, n_match_pairs, n_ambiguous_pairs, ambiguity_rate
      substring_only_hits: 纯子串命中（无规范化）额外命中数 → 潜在假阳性规模

    注意：命中 = **名称关联**，不等于实体身份确认，更不等于空间归属确认。
    """
    anchor_norm = {}
    for a in anchor_names:
        n = normalize_name(a)
        if n and n not in anchor_norm:
            anchor_norm[n] = a
    hit_map = defaultdict(list)   # d03 -> [anchor]
    unmatched = []
    for d in d03_names:
        dn = normalize_name(d)
        cands = []
        for an in anchor_norm:
            if dn and an and (dn in an or an in dn):
                cands.append(anchor_norm[an])
        if not cands:
            for q in qualifiers:
                if dn.startswith(q) and len(dn) > len(q):
                    tail = dn[len(q):]
                    if tail in anchor_norm:
                        cands.append(anchor_norm[tail])
        if cands:
            # 同名多个锚 → 多对一；一个锚命中多个 D03 → 一对多
            hit_map[d] = sorted(set(cands))
        else:
            unmatched.append(d)

    matched, many_to_one, one_to_many = [], [], []
    anchor_to_d03 = defaultdict(list)
    for d, cands in hit_map.items():
        for c in cands:
            anchor_to_d03[c].append(d)
    ambiguous_anchor = {a for a, ds in anchor_to_d03.items() if len(ds) > 1}
    for d, cands in hit_map.items():
        if len(cands) == 1:
            if cands[0] in ambiguous_anchor:
                continue          # 该锚同时命中多个 D03 名 → 歧义，不计入一对一
            matched.append((d, cands[0]))
        else:
            many_to_one.append((d, cands))
    for a, ds in anchor_to_d03.items():
        if len(ds) > 1:
            one_to_many.append((a, sorted(ds)))

    # 纯子串命中（不做后缀剥离）会额外命中多少 —— 潜在假阳性规模
    raw = set()
    for a in anchor_names:
        an = (a or '').strip()
        if an:
            raw.add(an)
    sub_only = 0
    for d in d03_names:
        dn = (d or '').strip()
        if not dn:
            continue
        if dn not in hit_map:
            if any(dn in a or a in dn for a in raw):
                sub_only += 1

    n_match_pairs = len(matched)
    n_ambig = len(many_to_one) + len(one_to_many)
    denom = max(1, len(d03_names))
    return {
        'matched': matched,
        'unmatched': unmatched,
        'one_to_many': one_to_many,
        'many_to_one': many_to_one,
        'n_anchors': len(anchor_names),
        'n_d03': len(d03_names),
        'n_match_pairs': n_match_pairs,
        'n_ambiguous_pairs': n_ambig,
        'ambiguity_rate_pct': round(n_ambig / denom * 100, 2),
        'substring_only_hits': sub_only,
    }


# ------------------------------------------------------------ 单元类型判定

def classify_unit_type(name):
    """村级单元名 → 类型。街道级聚合面单列（不是社区，也不是行政村）。"""
    n = (name or '').strip()
    if '街道办事处直属' in n or n.endswith('街道办事处直属'):
        return '街道聚合面'
    if '社区' in n or '街坊' in n:
        return '社区'
    if '村' in n:
        return '行政村'
    return '其他'
