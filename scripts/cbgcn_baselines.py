"""论文 §3.1 的四种非学习基线 + 本项目的 NASUP 基线。

1. DBSCAN 凸包法（论文：核心点数量 3、聚类距离 100 m）
2. AOI 投票法（论文：区域内各社区关联点位占比最高者为该 AOI 所属社区）
3. 核密度分析法（论文：网格划分 + 半径 λ=100 m 的高斯核密度取最大者）
4. G-RoI（论文：采用 Belcastro 等的相同设置）—— **本实现为近似**，
   见 `g_roi()` 的 docstring：原方法面向社交媒体 geotagged 用户集合，
   本任务只有"带社区标签的点位"，无法复刻其用户去重与时间衰减项，
   因此实现为"密度峰 + 阈值邻域凸包"，并在报告中显式标注为偏离。
5. NASUP（最近锚空间代理分区）—— 本项目方法，作为**论文基线之外的额外基线**。

所有方法统一输入：
  points: (N,3) [x_km, y_km, community_id]
  units:  空间单元（几何 + 所属 AOI id）
  aois:   {aoi_id: 几何}
输出：{community_id: shapely 几何}（社区面）
"""
import numpy as np
from collections import defaultdict
from shapely.geometry import MultiPoint, Point, Polygon, box
import shapely
from sklearn.cluster import DBSCAN


def _points_by_community(points):
    out = defaultdict(list)
    for x, y, c in points:
        out[int(c)].append((x, y))
    return out


def dbscan_hull(points, eps=100.0, min_samples=3):
    """DBSCAN 凸包法：每社区点位做 DBSCAN 去噪，取各簇凸包并集。"""
    out = {}
    for cid, pts in _points_by_community(points).items():
        xy = np.array(pts, dtype=float)
        if len(xy) < min_samples:
            continue
        labels = DBSCAN(eps=eps, min_samples=min_samples).fit(xy).labels_
        geoms = []
        for lab in set(labels):
            if lab == -1:
                continue
            sub = xy[labels == lab]
            if len(sub) >= 3:
                geoms.append(MultiPoint(sub).convex_hull)
        if geoms:
            out[cid] = shapely.union_all(geoms)
    return out


def aoi_vote(points, aois):
    """AOI 投票法：每个 AOI 内按点位占比最高的社区归属该 AOI。"""
    counts = defaultdict(lambda: defaultdict(int))
    for x, y, c in points:
        p = Point(x, y)
        for aid, geom in aois.items():
            if geom.contains(p):
                counts[aid][int(c)] += 1
                break
    assign = {}
    for aid, per_c in counts.items():
        assign[aid] = max(per_c.items(), key=lambda kv: kv[1])[0]
    out = defaultdict(list)
    for aid, cid in assign.items():
        out[cid].append(aois[aid])
    return {cid: shapely.union_all(gs) for cid, gs in out.items() if gs}


def kde_grid(points, bounds, cell=100.0, lam=100.0, chunk=512):
    """核密度分析法：网格 + 高斯核密度（半径 λ）argmax 社区。

    **实现说明**：按格网分块向量化（每块 chunk 行 × 全部点位一次广播），
    避免 O(格网数 × 点位数) 的 Python 循环 —— 在 7,800 点位 × 15,600 格网规模下，
    逐格循环需要数分钟，向量化后 < 1 秒。
    """
    x0, y0, x1, y1 = bounds
    xs = np.arange(x0, x1, cell)
    ys = np.arange(y0, y1, cell)
    pts = np.array([(p[0], p[1]) for p in points], dtype=float) if len(points) else np.zeros((0, 2))
    comms = np.array([int(p[2]) for p in points]) if len(points) else np.zeros((0,), dtype=int)
    out = defaultdict(list)
    if len(pts) == 0:
        return {}
    grid = np.array([(gx, gy) for gx in xs for gy in ys], dtype=float)
    centers = grid + cell / 2.0
    uc = np.unique(comms)
    best_idx = np.full(len(centers), -1, dtype=np.int64)
    best_val = np.zeros(len(centers))
    for s in range(0, len(centers), chunk):
        e = min(s + chunk, len(centers))
        cx = centers[s:e, 0][:, None]
        cy = centers[s:e, 1][:, None]
        dx = cx - pts[None, :, 0]
        dy = cy - pts[None, :, 1]
        d2 = dx * dx + dy * dy
        w = np.exp(-0.5 * (d2 / (lam * lam))) * (d2 <= lam * lam)
        for c in uc:
            v = w[:, comms == c].sum(axis=1)
            upd = v > best_val[s:e]
            best_val[s:e] = np.where(upd, v, best_val[s:e])
            best_idx[s:e] = np.where(upd, c, best_idx[s:e])
    for k in range(len(centers)):
        c = int(best_idx[k])
        if c < 0:
            continue
        gx, gy = grid[k]
        out[c].append(box(gx, gy, gx + cell, gy + cell))
    return {cid: shapely.union_all(gs) for cid, gs in out.items() if gs}


def g_roi(points, peak_ratio=0.5):
    """G-RoI **近似**：密度峰 + 阈值邻域凸包。

    与 Belcastro 等(2018)的偏离（必须记录）：
    - 原方法面向社交媒体 geotagged 用户流，依赖用户去重与时间衰减；
      本任务无用户维度，只有带社区标签的点位。
    - 因此这里以 KDE 密度峰定位 ROI 中心，取密度 ≥ peak_ratio × 峰值的点集凸包。
    """
    out = {}
    for cid, pts in _points_by_community(points).items():
        xy = np.array(pts, dtype=float)
        if len(xy) < 3:
            continue
        dens = np.zeros(len(xy))
        for i, p in enumerate(xy):
            d = np.hypot(xy[:, 0] - p[0], xy[:, 1] - p[1])
            dens[i] = np.exp(-0.5 * (d / 100.0) ** 2).sum()
        peak = dens.max()
        if peak <= 0:
            continue
        keep = xy[dens >= peak_ratio * peak]
        if len(keep) >= 3:
            out[cid] = MultiPoint(keep).convex_hull
    return out


def aoi_vote_groups(unit_geoms, aoi_id, labels):
    """AOI 投票法（按**块面分组**实现）：每个 AOI 组内按点位占比最高的社区归属该组，
    该组全部空间单元并入该社区面。

    与论文的差异：论文的 AOI 是 OSM 的兴趣面多边形；本实现用"共享同一 AOI 归属的
    空间单元集合"作为 AOI 组（AOI 面 ≈ 单元并集），属工程化近似，已在报告标注。
    """
    from collections import defaultdict as _dd
    counts = _dd(lambda: _dd(int))
    unit_labels = _dd(list)
    for lab in labels:
        unit_labels[int(lab['unit_idx'])].append(int(lab['community']))
    groups = _dd(list)
    for i, a in enumerate(aoi_id):
        groups[int(a)].append(i)
    out = _dd(list)
    for a, idxs in groups.items():
        per_c = _dd(int)
        for i in idxs:
            for c in unit_labels.get(i, []):
                per_c[c] += 1
        if not per_c:
            continue
        win = max(per_c.items(), key=lambda kv: kv[1])[0]
        out[win].extend(unit_geoms[i] for i in idxs)
    return {cid: shapely.union_all(gs) for cid, gs in out.items() if gs}


def nasup(units, points):
    """NASUP 最近锚空间代理分区（论文基线之外的额外基线）。

    units: [{'x','y','geom'}]；points: [(x, y, community_id)]
    每个空间单元归给最近的带标签点位所属社区。
    """
    if not len(points):
        return {}
    pa = np.array([(p[0], p[1]) for p in points], dtype=float)
    pc = np.array([int(p[2]) for p in points])
    out = defaultdict(list)
    for u in units:
        d = np.hypot(pa[:, 0] - u['x'], pa[:, 1] - u['y'])
        out[int(pc[int(np.argmin(d))])].append(u['geom'])
    return {cid: shapely.union_all(gs) for cid, gs in out.items() if gs}
