"""WP4–WP6 可控替代任务实验驱动（ALTERNATIVE-DATA 机制研究）。

预注册实验矩阵（GPT F1，第一轮取代表性组合）：
  点位密度 n/参考面 ∈ {0, 1, 3, 10, 30}
  标签噪声   ∈ {0%}（第二轮加 5%/10%/20%）
  点位分布   ∈ {uniform}（第二轮加 clustered / edge_missing）
  种子      ∈ {0,1,2}（报告配对差异与置信区间）
  模型      = NASUP / DBSCAN凸包 / AOI投票 / 核密度 / G-RoI / PlainGCN / CB-GCN

评价：Reference-Reconstruction（式12–15 面积指标），**不得**称真实社区边界准确率。
"""
import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import Point
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from cbgcn_baselines import (aoi_vote_groups, dbscan_hull, g_roi,  # noqa: E402
                             kde_grid, nasup)
from cbgcn_evaluate import (aggregate, cdf, per_reference_metrics,  # noqa: E402
                            stratified_by_density)
from cbgcn_model import CBGCN, PlainGCN, build_h0, train_model  # noqa: E402
from cbgcn_task import (ALT_DIR, PROJ, STUDY_BBOX, assign_aoi,  # noqa: E402
                        assign_road_blocks, build_graph, build_grid_units,
                        build_spatial_units, cooccurrence_edges, leakage_check,
                        load_reference_faces, sample_labels)

OUT_DIR = ROOT / 'build-output/changsha-pilot-v1'
MAX_PER_NODE_COOCC = 3     # 同一语义块面内每个有标签节点最多连的无标签节点数（工程上限，偏离论文全连接）
PAPER_EPOCHS = 500


def build_dataset(n_per_face, distribution, noise, seed, units, faces, aoi_id,
                  road_id, graph_mode='full'):
    """构造单个配置的图与标签。"""
    labels = sample_labels(faces, units, n_per_face, distribution=distribution,
                           noise_ratio=noise, seed=seed)
    n_comm = len(faces)
    counts = np.zeros((len(units), n_comm), dtype=np.float32)
    for lab in labels:
        counts[lab['unit_idx'], lab['community']] += 1.0
    h0 = build_h0(counts, n_comm)
    labeled_mask = counts.sum(axis=1) > 0

    et_edges, _tri = build_graph(units, aoi_id, road_id)
    edges = set(et_edges)
    if graph_mode != 'voronoi_only':
        # 图级消融：去掉 AOI / 路网块面的共现边，只剩泰森（Voronoi）邻接
        edges |= cooccurrence_edges(units, aoi_id, labeled_mask, 'EA',
                                    max_per_node=MAX_PER_NODE_COOCC)
        edges |= cooccurrence_edges(units, road_id, labeled_mask, 'EH',
                                    max_per_node=MAX_PER_NODE_COOCC)
    if not edges:
        edges = et_edges
    # 边表
    src = np.array([e[0] for e in edges], dtype=np.int64)
    dst = np.array([e[1] for e in edges], dtype=np.int64)
    ux = np.array([u['x_km'] for u in units])
    uy = np.array([u['y_km'] for u in units])
    d = np.hypot(ux[src] - ux[dst], uy[src] - uy[dst])
    dmax = d.max() if len(d) else 1.0
    dist = (d / dmax).astype(np.float32)
    return {'labels': labels, 'h0': h0, 'counts': counts,
            'labeled_mask': labeled_mask, 'edge_index': np.stack([src, dst]),
            'dist': dist, 'n_comm': n_comm}


def faces_geometry(faces, unit_geoms, pred, n_comm):
    """式(11)：b_c = ∪ {i.g | p_i = c}"""
    groups = defaultdict(list)
    for i, c in enumerate(pred):
        if 0 <= c < n_comm:
            groups[int(c)].append(unit_geoms[i])
    return {c: shapely.union_all(gs) for c, gs in groups.items()}


def spatial_block_split(faces, units, n_train_frac=0.38, block_km=1.2):
    """空间分块留出：按参考面位置的网格分块，测试面与训练面在空间上分开。"""
    xs = [f['x_km'] for f in faces]
    ys = [f['y_km'] for f in faces]
    x0, y0 = min(xs), min(ys)
    blocks = defaultdict(list)
    for i, (x, y) in enumerate(zip(xs, ys)):
        b = (int((x - x0) / block_km), int((y - y0) / block_km))
        blocks[b].append(i)
    order = sorted(blocks.items(), key=lambda kv: -len(kv[1]))
    n_train = max(1, int(len(faces) * n_train_frac))
    train, test = [], []
    for b, idxs in order:
        if len(train) + len(idxs) <= n_train:
            train.extend(idxs)
        else:
            test.extend(idxs)
    if not test:
        test = train[:]
    return sorted(train), sorted(test)


def run_config(n_per_face, noise, seed, distribution, units, faces, aoi_id,
               road_id, epochs, device, train_idx, activation='sigmoid',
               ablation='none', graph_mode='full'):
    t0 = time.time()
    ds = build_dataset(n_per_face, distribution, noise, seed, units, faces,
                       aoi_id, road_id, graph_mode)
    n_comm = ds['n_comm']
    unit_geoms = [u['geom'] for u in units]

    # 训练标签：**仅训练社区**的有标签单元参与损失（论文 §3.1：30 社区训练）
    # 测试社区的点位仍然是输入特征（V_p），但不进损失 —— 与论文的 transductive 设置一致
    train_set = set(train_idx)
    train_labels = np.full(len(units), -1, dtype=np.int64)
    for lab in ds['labels']:
        if lab['community'] in train_set:
            train_labels[lab['unit_idx']] = lab['community']

    # 点位级真值（有标签单元的真社区）
    unit_true = {}
    for lab in ds['labels']:
        unit_true.setdefault(lab['unit_idx'], lab['community'])

    # ---- 语义消融（GPT 预注册矩阵）：只屏蔽**模型侧特征**，图结构不变 ----
    # no_aoi       ：AOI 特征置为常量 → 模型看不到 AOI 语义
    # no_road      ：路网块面特征置为常量 → 模型看不到路网语义
    # distance_only：AOI 与路网同时置常量 → 式(7) 的 MLP 实际只看到 d_ij
    aoi_feat = np.zeros_like(aoi_id) if ablation in ('no_aoi', 'distance_only') else aoi_id
    road_feat = np.zeros_like(road_id) if ablation in ('no_road', 'distance_only') else road_id

    # ---- 学习模型 ----
    results = {}
    point_metrics = {}
    for name, model in (
            ('PlainGCN', PlainGCN(n_comm, r=32, n_layers=3, activation=activation)),
            ('CBGCN', CBGCN(n_comm, n_aoi=int(aoi_id.max()) + 1,
                            n_road=int(road_id.max()) + 1, r=32, n_layers=3,
                            activation=activation))):
        out = train_model(model, ds['h0'], ds['edge_index'], aoi_feat, road_feat,
                          ds['dist'], train_labels, loss_scope='labeled',
                          epochs=epochs, seed=seed, device=device)
        geom = faces_geometry(faces, unit_geoms, out['pred'], n_comm)
        results[name] = geom
        results[name + '_loss'] = out['final_loss']
        # 点位级分类：预测是否命中该单元的真社区（GPT 预注册指标）
        hit = tot = 0
        for ui, tc in unit_true.items():
            tot += 1
            if int(out['pred'][ui]) == int(tc):
                hit += 1
        point_metrics[name] = {'point_accuracy': (hit / tot) if tot else 0.0,
                               'n_labeled_units': tot}

    # ---- 点基线 ----
    pts = [(l['x_km'], l['y_km'], l['community']) for l in ds['labels']]
    if pts:
        results['DBSCAN_hull'] = dbscan_hull(pts, eps=100.0, min_samples=3)
        results['AOI_vote'] = aoi_vote_groups(unit_geoms, aoi_id, ds['labels'])
        results['KDE'] = kde_grid(pts, (min(u['x_km'] for u in units),
                                        min(u['y_km'] for u in units),
                                        max(u['x_km'] for u in units),
                                        max(u['y_km'] for u in units)),
                                  cell=100.0, lam=100.0)
        results['G-RoI'] = g_roi(pts)
    results['NASUP'] = nasup([{'x': u['x_km'], 'y': u['y_km'], 'geom': u['geom']}
                              for u in units], pts) if pts else {}

    # ---- 评价（式12–15）----
    from shapely.strtree import STRtree
    ref_geoms = [f['geom'] for f in faces]
    ref_areas = [g.area for g in ref_geoms]
    ref_tree = STRtree(ref_geoms)
    per_method = {}
    for mname, geom in results.items():
        if mname.endswith('_loss'):
            continue
        per_ref = [None] * len(faces)
        for fi, g in geom.items():
            if g is None or g.is_empty:
                continue
            ga = g.area
            for hit in ref_tree.query(g):
                hi = int(hit)
                per_ref[hi] = per_reference_metrics(g, ref_geoms[hi], ga, ref_areas[hi])
        for fi in range(len(faces)):
            if per_ref[fi] is None:
                per_ref[fi] = per_reference_metrics(None, ref_geoms[fi], 0.0, ref_areas[fi])
        per_method[mname] = per_ref
    return {'config': {'n_per_face': n_per_face, 'noise': noise, 'seed': seed,
                       'distribution': distribution, 'epochs': epochs,
                       'activation': activation, 'ablation': ablation,
                       'graph_mode': graph_mode},
            'n_labels': len(ds['labels']),
            'n_units': len(units), 'n_faces': n_comm,
            'n_edges': int(ds['edge_index'].shape[1]),
            'methods': per_method,
            'point_metrics': point_metrics,
            'seconds': round(time.time() - t0, 1)}


def oracle_ceiling(units, faces):
    """预言机上限：用"每个单元按质心落在哪个参考面"构造分区，
    评测其 P/R/F1/IoU。这是**楼栋级 Voronoi 单元**能表达参考面边界的上限
    ——任何方法都不应超过它（单元切分会跨参考面边界）。
    """
    from shapely.geometry import Point
    from cbgcn_task import PROJ
    pred = np.full(len(units), -1, dtype=np.int64)
    for i, u in enumerate(units):
        lon = u['x_km'] / PROJ.km_per_deg_lon + PROJ.lon0
        lat = u['y_km'] / PROJ.km_per_deg_lat + PROJ.lat0
        p = Point(lon, lat)
        for fi, f in enumerate(faces):
            if f['geom'].contains(p):
                pred[i] = fi
                break
    n_unassigned = int((pred < 0).sum())
    pred[pred < 0] = 0
    geom = faces_geometry(faces, [u['geom'] for u in units], pred, len(faces))
    per = [per_reference_metrics(geom.get(fi), f['geom'])
           for fi, f in enumerate(faces)]
    agg = aggregate(per)
    agg['units_outside_all_faces'] = n_unassigned
    return agg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--densities', default='0,1,3,10,30')
    ap.add_argument('--noise', default='0.0')
    ap.add_argument('--seeds', default='0,1,2')
    ap.add_argument('--distribution', default='uniform')
    ap.add_argument('--epochs', type=int, default=PAPER_EPOCHS)
    ap.add_argument('--device', default='cpu')
    ap.add_argument('--out', default='cbgcn-benchmark-round1.json')
    ap.add_argument('--rebuild', action='store_true')
    ap.add_argument('--activation', default='sigmoid', choices=['sigmoid', 'relu'])
    ap.add_argument('--ablation', default='none',
                    choices=['none', 'no_aoi', 'no_road', 'distance_only'])
    ap.add_argument('--unit-mode', default='voronoi', choices=['voronoi', 'grid'])
    ap.add_argument('--graph-mode', default='full', choices=['full', 'voronoi_only'])
    ap.add_argument('--grid-cell-km', type=float, default=0.2)
    args = ap.parse_args()

    densities = [int(x) for x in args.densities.split(',')]
    noises = [float(x) for x in args.noise.split(',')]
    seeds = [int(x) for x in args.seeds.split(',')]

    ALT_DIR.mkdir(parents=True, exist_ok=True)
    import pickle
    cache = ALT_DIR / f'study_area_{args.unit_mode}.pkl'
    if cache.exists() and not args.rebuild:
        with open(cache, 'rb') as f:
            blob = pickle.load(f)
        units, faces, aoi_id, road_id = blob['units'], blob['faces'], blob['aoi_id'], blob['road_id']
        print(f'loaded cached study area: units={len(units)} faces={len(faces)}')
    else:
        print('building spatial units ...')
        faces = load_reference_faces()
        # 研究区 = 参考面并集（论文：研究区 = 社区并集，区内单元全部归属某社区）
        region = shapely.union_all([f['geom'] for f in faces])
        if args.unit_mode == 'grid':
            units = build_grid_units(region, cell_km=args.grid_cell_km)
        else:
            units = build_spatial_units(region=region)
        aoi_id, n_aoi = assign_aoi(units)
        road_id, n_road = assign_road_blocks(units, 'H')
        with open(cache, 'wb') as f:
            pickle.dump({'units': units, 'faces': faces, 'aoi_id': aoi_id,
                         'road_id': road_id}, f)
        print('research region area (deg2):', round(region.area, 8))
        print(f'units={len(units)} faces={len(faces)} aoi_groups={n_aoi} road_blocks={n_road}')

    leak = leakage_check({'units': units, 'reference_faces': faces, 'aois': {}})
    print('leakage check:', leak)
    oracle = oracle_ceiling(units, faces)
    print('ORACLE CEILING:', {k: round(v, 4) for k, v in oracle.items()
                               if k in ('precision', 'recall', 'f1', 'iou')})

    train_idx, test_idx = spatial_block_split(faces, units)
    print(f'train_faces={len(train_idx)} test_faces={len(test_idx)}')

    runs = []
    for dens in densities:
        for noise in noises:
            for seed in seeds:
                r = run_config(dens, noise, seed, args.distribution, units, faces,
                               aoi_id, road_id, args.epochs, args.device,
                               train_idx, args.activation, args.ablation,
                               args.graph_mode)
                r['train_faces'] = train_idx
                r['test_faces'] = test_idx
                runs.append(r)
                agg = aggregate(r['methods']['CBGCN'])
                print(f"n={dens} noise={noise} seed={seed} labels={r['n_labels']} "
                      f"edges={r['n_edges']} CBGCN_f1={agg.get('f1', 0):.3f} "
                      f"({r['seconds']}s)")

    payload = {
        'study_bbox': STUDY_BBOX,
        'metric_name': 'Reference-Reconstruction',
        'metric_disclaimer': '以 T02 参考面为参照的重构指标，不得称真实社区边界准确率',
        'epochs': args.epochs, 'device': args.device,
        'activation': args.activation, 'ablation': args.ablation,
        'unit_mode': args.unit_mode, 'grid_cell_km': args.grid_cell_km,
        'graph_mode': args.graph_mode,
        'activation': args.activation,
        'n_units': len(units), 'n_faces': len(faces),
        'train_faces': train_idx, 'test_faces': test_idx,
        'leakage_check': leak,
        'oracle_ceiling': oracle,
        'oracle_ceiling_note': '楼栋级 Voronoi 单元能表达参考面边界的上限；'
                               '任何方法不应超过它',
        'runs': runs,
    }
    (ALT_DIR / args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                    encoding='utf-8')
    print('WROTE', ALT_DIR / args.out)


if __name__ == '__main__':
    main()
