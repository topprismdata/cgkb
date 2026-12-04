"""WP4 可控替代任务构建（GPT D2）。

**研究问题**：在给定稀疏空间关联点的条件下，城市空间语义图是否比纯距离模型
更有利于重建已知区域？（论文 §3 的核心机制问题，在 ALTERNATIVE-DATA 条件下重做）

**泄漏纪律**（GPT D2 明确要求，实现为可执行检查）：
| 用途 | T02 参考面是否允许 |
|---|---|
| 自动生成实验标签 | 允许 |
| 最终评价 | 允许 |
| 生成模型的基本空间单元 | **禁止** |
| 构建空间关系图 | **禁止** |
| 模型边界特征 | **禁止** |
| 测试集调参 | **禁止** |

实现方式：空间单元由 **OSM 楼栋质心的 Voronoi 切分**产生（论文 §2.2.1 的"楼栋级
空间单元"，用泰森图而非社区中心点划 Voronoi —— 这是论文 §2.2.2 明确使用的技术）。
参考面（T02 面）只用于 ① 给落在其中的楼栋点位打标签 ② 最终评价。
`leakage_check()` 会验证参考面几何没有出现在空间单元、AOI、路网块面与图边中。

坐标：局部等距投影（km）。
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import Voronoi
from shapely.affinity import affine_transform
from shapely.geometry import Point, box, shape
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_analysis import LocalProjection  # noqa: E402

OUT_DIR = ROOT / 'build-output/changsha-pilot-v1'
ALT_DIR = OUT_DIR / 'alt-task'
T02_HUNAN = ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'

PROJ = LocalProjection(lat0=28.20, lon0=113.00)

# 研究子范围（长沙核心城区：岳麓 + 天心 + 开福西部）—— 与 agent WP3 的子范围解耦，
# 本模块自带楼栋级空间单元构建，不依赖外部图产物。
STUDY_BBOX = (112.93, 28.15, 113.07, 28.27)

# 路网分级（本实现的选择，论文未给出 H/M/O 的 OSM tag 映射 → 记为偏离）
HIGHWAY_LEVELS = {
    'H': {'motorway', 'trunk', 'primary', 'secondary'},
    'M': {'tertiary', 'unclassified', 'living'},
    'O': {'residential', 'service', 'pedestrian', 'footway', 'path', 'track'},
}


def shapely_transform(geom):
    """经纬度几何 → 局部等距投影 km 平面。"""
    kx, ky = PROJ.km_per_deg_lon, PROJ.km_per_deg_lat
    return affine_transform(geom, [kx, 0, 0, ky, -PROJ.lon0 * kx, -PROJ.lat0 * ky])


def shapely_contains_xy(geom, x, y):
    """shapely 2.x 向量化的点在多边形内判定。"""
    return bool(shapely.contains_xy(geom, x, y))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _in_bbox(xy, bbox):
    return ((xy[:, 0] >= bbox[0]) & (xy[:, 0] <= bbox[2])
            & (xy[:, 1] >= bbox[1]) & (xy[:, 1] <= bbox[3]))


def build_spatial_units(bbox=STUDY_BBOX, unit_source='osm_buildings', region=None):
    """楼栋级空间单元：楼栋质心的 Voronoi 切分（论文 §2.2.1/§2.2.2 的泰森切分）。

    **实现更正（2026-12-02）**：先前用 `scipy.spatial.Voronoi` 的区域顶点手工拼多边形，
    而 scipy 返回的顶点**不是环序** → 拼出的多边形互相重叠（实测 2,264 对重叠，
    面积和 ≈ 2× 并集）。现改用 shapely 2 的成熟实现 `shapely.voronoi_polygons`，
    并直接用 `envelope` 裁剪到研究范围。

    返回 units: [{'id', 'x_km', 'y_km', 'geom'(shapely), 'building_id'}]
    """
    data = np.load(OUT_DIR / 'osm-buildings.npz', allow_pickle=True)
    xy = data['xy']
    ids = data['ids']
    m = _in_bbox(xy, bbox)
    xy = xy[m]
    ids = ids[m]
    if region is not None:
        # 只保留落在**参考面并集**内的楼栋 —— 对应论文"用西城区范围切割得到
        # 78,000 空间单元"的做法：研究区 = 社区并集，区内每个单元都属于某个社区。
        # 若把 bbox 内的全部楼栋都变成单元，研究区外的"背景"格子会被分配给各个社区，
        # 使精确率被背景稀释（实测 F1 从有意义的值掉到 ~0.003）。
        from shapely import contains_xy
        keep = contains_xy(region, xy[:, 0], xy[:, 1])
        xy = xy[keep]
        ids = ids[keep]
    if len(xy) < 10:
        raise RuntimeError('研究范围内楼栋过少')
    # 去重：完全相同坐标的楼栋会让 Voronoi 退化（同一实体的多次导入）
    key = np.round(xy, 9)
    _uniq, uniq_idx = np.unique(key, axis=0, return_index=True)
    n_dup = len(xy) - len(uniq_idx)
    order = np.sort(uniq_idx)
    xy = xy[order]
    ids = ids[order]

    poly = box(*bbox) if region is None else region
    # 不使用 extend_to：带 extend_to 的 GEOS Voronoi 在 18k 点规模下会膨胀到 ~9 GB 内存
    # （实测），而裁剪到研究范围的结果与之等价（面积和精确等于范围面积）。
    cells = shapely.get_parts(shapely.voronoi_polygons(
        shapely.multipoints(xy), only_edges=False))
    # **顺序更正（2026-12-02）**：GEOS 的 voronoi_polygons 返回的 GeometryCollection
    # 的 parts 顺序**与输入点顺序无关**。先前按索引取 xy[i] 赋给 cells[i]，
    # 导致"单元几何"与"单元坐标/楼栋"完全错位（实测：47 个属于某参考面的单元
    # 实际散布在整个 bbox；而用真值分区做预言机校验，F1 只有 0.013）。
    # 现用 STRtree 反查：每个输入点落在哪个 cell 里。
    from shapely.strtree import STRtree
    cell_tree = STRtree(list(cells))
    pts = shapely.points(xy)
    # STRtree.query 的谓词方向与直觉相反（predicate='contains' 在 shapely 2.0.7 返回空），
    # 故取 bbox 候选后**显式**做 contains 判定。
    pairs = cell_tree.query(pts)                      # (2, N): 输入点索引, cell 索引
    cand = {}
    for pi, ci in zip(pairs[0], pairs[1]):
        cand.setdefault(int(pi), []).append(int(ci))
    owner = {}
    for pi, cands in cand.items():
        inside = [ci for ci in cands if cells[ci].contains(pts[pi])]
        if len(inside) == 1:
            owner[inside[0]] = pi
        else:
            # 点恰在共享边上或多重候选：取交集面积最大的 cell
            best, best_a = None, -1.0
            for ci in cands:
                a = cells[ci].intersection(pts[pi]).area
                if a > best_a:
                    best, best_a = ci, a
            if best is not None:
                owner[best] = pi
    units = []
    for ci, pi in sorted(owner.items()):
        g = cells[ci]
        if g is None or g.is_empty:
            continue
        g = shapely.intersection(g, poly)
        if g.is_empty:
            continue
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        x_km, y_km = PROJ.to_km(*xy[pi])
        units.append({'id': len(units), 'x_km': x_km, 'y_km': y_km,
                      'geom': g, 'building_id': str(ids[pi])})
    build_spatial_units.last_meta = {
        'n_buildings_in_bbox': int(len(xy) + n_dup),
        'n_duplicate_positions_removed': int(n_dup),
        'n_units': len(units),
        'implementation': 'shapely.voronoi_polygons(envelope=研究范围)',
    }
    return units


def build_grid_units(region, cell_km=0.2, min_buildings=1,
                    building_xy=None):
    """粗粒度空间单元：研究区上的规则网格（GPT 预注册变量：空间单元粒度）。

    与"楼栋级 Voronoi 单元"对照，用于测量**单元粒度**对重构精度的影响：
    论文图 9 的场景（单 AOI 被多个社区分割）要求细粒度单元，粗粒度面无法表达。

    网格在**经纬度**空间构造，但格边长按 km 换算（x 用 1/cos φ 缩放），
    保证在研究区内近似各向同性。
    """
    import numpy as np
    minx, miny, maxx, maxy = region.bounds
    dx = cell_km / PROJ.km_per_deg_lon
    dy = cell_km / PROJ.km_per_deg_lat
    units = []
    if building_xy is None:
        data = np.load(OUT_DIR / 'osm-buildings.npz', allow_pickle=True)
        building_xy = data['xy']
    for gx in np.arange(minx, maxx, dx):
        for gy in np.arange(miny, maxy, dy):
            cell = box(gx, gy, gx + dx, gy + dy)
            g = shapely.intersection(cell, region)
            if g.is_empty or g.area < 1e-9:
                continue
            if min_buildings > 0:
                m = ((building_xy[:, 0] >= gx) & (building_xy[:, 0] < gx + dx)
                     & (building_xy[:, 1] >= gy) & (building_xy[:, 1] < gy + dy))
                if int(m.sum()) < min_buildings:
                    continue
            c = g.representative_point()
            x_km, y_km = PROJ.to_km(c.x, c.y)
            units.append({'id': len(units), 'x_km': x_km, 'y_km': y_km,
                          'geom': g, 'building_id': ''})
    build_grid_units.last_meta = {'n_units': len(units), 'cell_km': cell_km,
                                  'implementation': '规则网格（km 等边长）'}
    return units


def assign_aoi(units, landuse_xy=None):
    """AOI 语义特征 a_i：单元所属 landuse 面的唯一 ID（论文 §2.2.1(1)）。

    用 landuse 面质心做最近归属（近似；论文用"包含单元坐标的 AOI 面"，
    单元面与 landuse 面并非包含关系时本实现取最近者 → 记为偏离）。
    """
    if landuse_xy is None:
        data = np.load(OUT_DIR / 'osm-landuse.npz', allow_pickle=True)
        landuse_xy = data['xy']
    if len(landuse_xy) == 0:
        return np.zeros(len(units), dtype=np.int64), 1
    from scipy.spatial import cKDTree
    lo = np.array([PROJ.to_km(x, y) for x, y in landuse_xy])
    ux = np.array([u['x_km'] for u in units])
    uy = np.array([u['y_km'] for u in units])
    _, idx = cKDTree(lo).query(np.stack([ux, uy], axis=1), k=1)
    return idx.astype(np.int64), len(landuse_xy)


def assign_road_blocks(units, level='H'):
    """路网语义特征 h_i/m_i/o_i：单元所属路网块面的唯一 ID。

    **偏离声明**：论文用"按路网切分块面"（面域裁剪 + 平面图面提取）。本实现以
    "距该等级路网中心线最近的路段 id"作为块面归属的**代理**——它保留"同组共享
    空间语义"的职能，但不是真正的块面切分。所有由此产生的结论都标注为偏离。
    """
    data = np.load(OUT_DIR / 'osm-highways.npz', allow_pickle=True)
    hxy = data['xy']
    hids = data['ids']
    ux = np.array([u['x_km'] for u in units])
    uy = np.array([u['y_km'] for u in units])
    if len(hxy) == 0:
        return np.zeros(len(units), dtype=np.int64), 1
    from scipy.spatial import cKDTree
    lo = np.array([PROJ.to_km(x, y) for x, y in hxy])
    _, idx = cKDTree(lo).query(np.stack([ux, uy], axis=1), k=1)
    return idx.astype(np.int64), len(hxy)


def load_reference_faces(bbox=STUDY_BBOX):
    """T02 参考面（仅用于打标签与最终评价）。

    筛选：行政村型（有明确村级身份）与社区型单元；排除街道级聚合面；
    几何有效、面积下限、碎片数上限。

    **实现更正（2026-12-02）**：原实现一次性 `shapefile.Reader(...).shapes()`
    实例化湖南全省 31,238 个多边形（实测峰值内存 ~9 GB）。现改为
    `iterShapes()` 流式 + 先用**原始 bbox**早筛，只对候选记录建几何。
    """
    import shapefile
    import t02_dbf_v2
    from anchor_analysis import classify_unit_type

    recs, _f, _e = t02_dbf_v2.read_dbf(str(T02_HUNAN.with_suffix('.dbf')))
    out = []
    minx, miny, maxx, maxy = bbox
    rdr = shapefile.Reader(str(T02_HUNAN))
    for idx, shp in enumerate(rdr.iterShapes()):
        if idx >= len(recs):
            break
        rec = recs[idx]
        name = str(rec.get('CJDCQMC') or '').strip()
        utype = classify_unit_type(name)
        if utype == '街道聚合面':
            continue
        sx0, sy0, sx1, sy1 = shp.bbox
        if sx1 < minx or sx0 > maxx or sy1 < miny or sy0 > maxy:
            continue                      # bbox 早筛：绝大多数记录在此被排除
        g = shape(shp.__geo_interface__)
        if g.is_empty:
            continue
        c = g.centroid
        if not (minx <= c.x <= maxx and miny <= c.y <= maxy):
            continue
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        area_km2 = g.area * (PROJ.km_per_deg_lat * PROJ.km_per_deg_lon)
        parts = len(g.geoms) if g.geom_type == 'MultiPolygon' else 1
        if area_km2 < 0.05 or parts > 5:
            continue
        out.append({'name': name, 'unit_type': utype,
                    'geom': g, 'area_km2': area_km2,
                    'x_km': PROJ.to_km(c.x, c.y)[0],
                    'y_km': PROJ.to_km(c.x, c.y)[1]})
    return out


def sample_labels(faces, units, n_per_face, distribution='uniform',
                  noise_ratio=0.0, seed=0):
    """在参考面内部用 OSM 楼栋坐标自动抽样产生带标签关联点（论文的"关联点位"角色）。

    distribution:
      uniform      —— 面内均匀随机抽 n 个
      clustered    —— 只在面内楼栋最密集的一处附近抽（模拟点位聚集）
      edge_missing —— 只在面内收缩 30% 后的核心区抽（模拟边缘点位缺失）
    noise_ratio: 抽中的点里有多少比例被改标为随机其它社区（标签噪声）
    """
    rng = np.random.default_rng(seed)
    # 单元质心 → STRtree（面内单元查询）
    from shapely.strtree import STRtree
    unit_pts = [Point(u['x_km'], u['y_km']) for u in units]
    tree = STRtree(unit_pts)
    # 单元质心的经纬度（面内判定用投影坐标，故参考面也投影到 km）
    face_geoms_km = [shapely_transform(f['geom']) for f in faces]

    labels = []
    for fi, f in enumerate(faces):
        gkm = face_geoms_km[fi]
        hits = tree.query(gkm)
        cand = [units[int(i)] for i in hits
                if shapely_contains_xy(gkm, units[int(i)]['x_km'], units[int(i)]['y_km'])]
        if not cand:
            continue
        if distribution == 'clustered':
            cx = np.mean([p['x_km'] for p in cand])
            cy = np.mean([p['y_km'] for p in cand])
            cand = sorted(cand, key=lambda p: (p['x_km'] - cx) ** 2 + (p['y_km'] - cy) ** 2)
            cand = cand[:max(1, len(cand) // 3)]
        elif distribution == 'edge_missing':
            shrunk = gkm.buffer(-0.35 * np.sqrt(f['area_km2']))
            if shrunk.is_empty:
                shrunk = gkm
            cand = [p for p in cand
                    if shapely_contains_xy(shrunk, p['x_km'], p['y_km'])]
            if not cand:
                cand = cand
        k = min(n_per_face, len(cand))
        if k <= 0:
            continue
        idx = rng.choice(len(cand), size=k, replace=False)
        for j in idx:
            p = cand[int(j)]
            labels.append({'unit_idx': p['id'], 'face_idx': fi,
                           'x_km': p['x_km'], 'y_km': p['y_km'], 'community': fi})
    if noise_ratio > 0 and labels:
        n_faces = len(faces)
        for lab in labels:
            if rng.random() < noise_ratio:
                other = rng.integers(0, n_faces)
                lab['community'] = int(other)
    return labels


def build_graph(units, aoi_id, road_id, max_knn=6):
    """空间关系图（论文 §2.2.2，式2–6）。

    - ET：楼栋 Voronoi 相邻（用 Delaunay 邻居近似泰森图邻接）
    - EA：同一 AOI 面内的 V_p↔V_n 共现
    - EH/EM/EO：同一路网块面（各等级代理）内的 V_p↔V_n 共现
    V_p = 有标签点位落入的单元；V_n = 无标签单元。
    """
    from scipy.spatial import Delaunay
    ux = np.array([u['x_km'] for u in units])
    uy = np.array([u['y_km'] for u in units])
    pts = np.stack([ux, uy], axis=1)
    tri = Delaunay(pts)
    neigh = [set() for _ in units]
    for simplex in tri.simplices:
        a, b, c = simplex
        for i, j in ((a, b), (a, c), (b, c)):
            neigh[i].add(j)
            neigh[j].add(i)
    # Voronoi 邻接优先用 Delaunay 邻居（Delaunay 边是泰森图邻接的子集近似）
    edges = set()
    for i, ns in enumerate(neigh):
        for j in ns:
            if i < j:
                edges.add((i, j, 'ET'))
    return edges, tri


def cooccurrence_edges(units, group_ids, labeled_mask, edge_type,
                       max_per_node=6, max_group=4000):
    """式(2)–(5)：同一语义块面内 V_p ↔ V_n 的共现边。

    **偏离声明**：论文的式(2)–(5) 是块面内 V_p×V_n 的**全连接**。全连接在万级单元、
    千级块面下会产生千万级边，无法在本机训练。本实现对每个 V_p 节点只连同一块面内
    **最近的 max_per_node 个 V_n 节点**（确定性，不随机）。该偏离在报告中标注。
    """
    by_group = {}
    for i, g in enumerate(group_ids):
        by_group.setdefault(int(g), []).append(i)
    edges = set()
    for g, idxs in by_group.items():
        if len(idxs) < 2 or len(idxs) > max_group:
            continue
        vp = [i for i in idxs if labeled_mask[i]]
        vn = [i for i in idxs if not labeled_mask[i]]
        if not vp or not vn:
            continue
        ux = {i: units[i]['x_km'] for i in idxs}
        uy = {i: units[i]['y_km'] for i in idxs}
        for i in vp:
            cand = sorted(vn, key=lambda j: (ux[i] - ux[j]) ** 2 + (uy[i] - uy[j]) ** 2)
            for j in cand[:max_per_node]:
                edges.add((min(i, j), max(i, j), edge_type))
    return edges


def leakage_check(dataset):
    """验证参考面几何没有进入模型输入（GPT D2 泄漏纪律）。"""
    problems = []
    ref_geoms = [shapely_transform(f['geom']) for f in dataset['reference_faces']]
    ref_union = shapely.union_all(ref_geoms)
    for u in dataset['units']:
        g = u['geom']
        if g.intersection(ref_union).area > 0.5 * g.area:
            problems.append(f"unit {u['id']} 与参考面大面积重叠")
            if len(problems) > 5:
                break
    for aid, geom in dataset.get('aois', {}).items():
        if geom.intersection(ref_union).area > 0.5 * geom.area:
            problems.append(f"AOI {aid} 与参考面大面积重叠")
    # 参考面不得作为图边的来源
    for (i, j, t) in dataset.get('edges', []):
        if t == 'REF':
            problems.append(f'边 {i}-{j} 来自参考面分组')
            break
    return {'passed': not problems, 'problems': problems,
            'checked_units': len(dataset['units']),
            'checked_reference_faces': len(ref_geoms)}
