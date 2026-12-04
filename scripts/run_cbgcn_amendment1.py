#!/usr/bin/env python3
"""Amendment-1 v2（修正实现缺陷）：面内留出协议下的方法对比。

**v1 的实现缺陷（已撤回其结果）**：`build_dataset` 在切分**之前**用**全部标签**构造了
  - `h0`（每个留出单元直接获得自己类别的 one-hot）→ 标签泄漏；
  - `cooccurrence_edges(..., labeled_mask, ...)` 的 `labeled_mask` 也含留出单元 → 标签相关结构泄漏。
而 NASUP / AOI 只拿到训练标签 → 比较不公平（v1 的 GCN 分数被抬高）。

v2 的修法（对全部方法共享同一个**训练锚集**）：
  1. 切分只做一次：面内 70% 训练 / 30% 留出（种子控制）；
  2. `counts` / `h0` **只**用训练标签构造；
  3. `labeled_mask` **只**含训练单元 → 共现边只用训练锚；
  4. 断言：留出单元在 `counts` 中为 0、在 `labeled_mask` 中为 False；
  5. 基准方法（NASUP / AOI）使用**同一份**训练标签；
  6. 每次运行记录「有训练标签的类别数」，避免「78 类全部监督」这类未核实的说法。

产物：build-output/changsha-pilot-v1/alt-task/amendment1-inface-holdout-v2.json
"""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import run_cbgcn_benchmark as RB  # noqa: E402
from cbgcn_baselines import aoi_vote_groups, nasup  # noqa: E402
from cbgcn_evaluate import aggregate, per_reference_metrics  # noqa: E402
from cbgcn_model import CBGCN, PlainGCN, build_h0, train_model  # noqa: E402
from cbgcn_task import build_graph, cooccurrence_edges  # noqa: E402

ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
OUT = ALT / 'amendment1-inface-holdout-v2.json'
MAX_PER_NODE_COOCC = 3


def unit_labels(labels, n_units):
    lab = np.full(n_units, -1, dtype=np.int64)
    for l in labels:
        lab[l['unit_idx']] = l['community']
    return lab


def inface_split(lab, seed, frac=0.7):
    rng = np.random.default_rng(seed)
    tr = lab.copy()
    held = np.zeros(len(lab), dtype=bool)
    for c in np.unique(lab[lab >= 0]):
        idxs = np.where(lab == c)[0]
        keep = rng.random(len(idxs)) < frac
        for k, i in enumerate(idxs):
            if not keep[k]:
                tr[i] = -1
                held[i] = True
    return tr, held


def build_graph_from_train(lab_tr, units, aoi_id, road_id, n_comm):
    """只用**训练标签**构造 h0 / labeled_mask / 边（无留出标签进入任何一步）。"""
    counts = np.zeros((len(units), n_comm), dtype=np.float32)
    for i in range(len(units)):
        if lab_tr[i] >= 0:
            counts[i, lab_tr[i]] += 1.0
    h0 = build_h0(counts, n_comm)
    labeled_mask = counts.sum(axis=1) > 0
    et, _tri = build_graph(units, aoi_id, road_id)
    edges = set(et)
    edges |= cooccurrence_edges(units, aoi_id, labeled_mask, 'EA',
                                max_per_node=MAX_PER_NODE_COOCC)
    edges |= cooccurrence_edges(units, road_id, labeled_mask, 'EH',
                                max_per_node=MAX_PER_NODE_COOCC)
    if not edges:
        edges = et
    src = np.array([e[0] for e in edges], dtype=np.int64)
    dst = np.array([e[1] for e in edges], dtype=np.int64)
    ux = np.array([u['x_km'] for u in units])
    uy = np.array([u['y_km'] for u in units])
    d = np.hypot(ux[src] - ux[dst], uy[src] - uy[dst])
    dmax = d.max() if len(d) else 1.0
    return h0, labeled_mask, np.stack([src, dst]), (d / dmax).astype(np.float32), counts


def area_eval(units, faces, pred_or_geom, n_comm):
    if isinstance(pred_or_geom, dict):
        geom = pred_or_geom
    else:
        geom = RB.faces_geometry(faces, [u['geom'] for u in units], pred_or_geom, n_comm)
    per = [per_reference_metrics(geom.get(fi), faces[fi]['geom']) for fi in range(n_comm)]
    agg = aggregate(per)
    return {k: float(agg[k]) for k in ('f1', 'iou', 'precision', 'recall')}


def main():
    import pickle
    with open(ALT / 'study_area_voronoi.pkl', 'rb') as f:
        d = pickle.load(f)
    units, faces = d['units'], d['faces']
    aoi_id, road_id = d['aoi_id'], d['road_id']
    n_comm = len(faces)
    unit_geoms = [u['geom'] for u in units]

    runs, violations = [], []
    for dens in (1, 10, 30):
        for seed in (0, 1, 2):
            t0 = time.time()
            ds_src = RB.build_dataset(dens, 'uniform', 0.0, seed, units, faces, aoi_id, road_id)
            lab_full = unit_labels(ds_src['labels'], len(units))
            lab_tr, held = inface_split(lab_full, seed)

            h0, labeled_mask, edge_index, dist, counts = build_graph_from_train(
                lab_tr, units, aoi_id, road_id, n_comm)

            # ---- 断言：留出单元不得进入任何输入 ----
            v = {
                'held_units_in_counts': int(counts[held].sum() != 0),
                'held_units_in_labeled_mask': int(bool(labeled_mask[held].any())),
            }
            if v['held_units_in_counts'] or v['held_units_in_labeled_mask']:
                violations.append({'density': dens, 'seed': seed, **v})

            n_classes_train = int(len(set(int(c) for c in lab_tr if c >= 0)))
            train_lab_list = [{'unit_idx': i, 'community': int(lab_tr[i])}
                              for i in range(len(units)) if lab_tr[i] >= 0]
            train_pts = [(units[i]['x_km'], units[i]['y_km'], int(lab_tr[i]))
                         for i in range(len(units)) if lab_tr[i] >= 0]

            res = {}
            for name, model in (
                ('PlainGCN', PlainGCN(n_comm, r=32, n_layers=3, activation='relu')),
                ('CBGCN', CBGCN(n_comm, n_aoi=int(aoi_id.max()) + 1,
                                n_road=int(road_id.max()) + 1, r=32, n_layers=3,
                                activation='relu'))):
                out = train_model(model, h0, edge_index, aoi_id, road_id, dist, lab_tr,
                                  loss_scope='labeled', epochs=300, seed=seed, device='cpu')
                pred = np.array([int(c) for c in out['pred']])
                acc = float((pred[held] == lab_full[held]).mean()) if held.any() else None
                res[name] = {'area': area_eval(units, faces, pred, n_comm),
                             'point_accuracy_heldout': round(acc * 100, 2) if acc is not None else None,
                             'final_loss': round(float(out['final_loss']), 4)}
            if train_pts:
                res['NASUP'] = {'area': area_eval(
                    units, faces,
                    nasup([{'x': u['x_km'], 'y': u['y_km'], 'geom': u['geom']} for u in units],
                          train_pts), n_comm)}
                res['AOI_vote'] = {'area': area_eval(
                    units, faces, aoi_vote_groups(unit_geoms, aoi_id, train_lab_list), n_comm)}
            runs.append({'density': dens, 'seed': seed,
                         'n_labels_total': int((lab_full >= 0).sum()),
                         'n_train_labels': int((lab_tr >= 0).sum()),
                         'n_classes_with_train_labels': n_classes_train,
                         'n_heldout_units': int(held.sum()),
                         'n_edges': int(edge_index.shape[1]),
                         'leak_checks': v,
                         'methods': res, 'seconds': round(time.time() - t0, 1)})
            print(f"dens={dens} seed={seed} train_labels={int((lab_tr>=0).sum())} "
                  f"classes={n_classes_train}/{n_comm} held={int(held.sum())} "
                  f"CBGCN={res['CBGCN']['area']['f1']:.3f} NASUP={res['NASUP']['area']['f1']:.3f} "
                  f"leak={v} ({runs[-1]['seconds']}s)", flush=True)

    OUT.write_text(json.dumps({'amendment': 'R03-07', 'implementation': 'v2 (leak-free)',
                               'protocol': 'in-face 70/30 holdout; shared training-anchor set',
                               'epochs': 300, 'runs': runs,
                               'leak_violations': violations}, ensure_ascii=False, indent=1),
                   encoding='utf-8')
    print('\nleak violations:', violations)
    print('WROTE', OUT)


if __name__ == '__main__':
    main()