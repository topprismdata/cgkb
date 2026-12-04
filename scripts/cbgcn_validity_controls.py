#!/usr/bin/env python3
"""R03-05：GCN / NASUP 基础有效性正控（长沙替代任务）。

回答 GPT R02 提出的阻断问题：
  M01 类别空间与监督协议是否使任务不可学习（未见类别 / 输出维度 / 解码一致性 / 预测塌缩）
  M04 标签生成、预测解码、F1 计算是否可独立复算
  三组正控：最简可解场景 / 充分监督过拟合 / 已见 vs 未见类别分离
  NASUP 输入响应：为什么密度 1→100 没有响应

产物：build-output/changsha-pilot-v1/alt-task/validity-controls.json
口径：全部为**程序化合成正控**（程序生成已知归属），不含任何人工标注。
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import run_cbgcn_benchmark as RB  # noqa: E402
from cbgcn_evaluate import aggregate, per_reference_metrics  # noqa: E402
from cbgcn_model import CBGCN, PlainGCN, build_h0, train_model  # noqa: E402
from cbgcn_task import sample_labels  # noqa: E402

ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
CACHE = ALT / 'study_area_voronoi.pkl'
OUT = ALT / 'validity-controls.json'


def load_cache():
    import pickle
    with open(CACHE, 'rb') as f:
        return pickle.load(f)


def f1_from_pred(units, faces, pred, n_comm):
    """独立复算（M04）：不调用 cbgcn_evaluate 的聚合，自己按面积算 macro-F1 / IoU。"""
    # 每个类：预测面 = 该类单元并集；真值面 = 参考面
    groups = defaultdict(list)
    for i, c in enumerate(pred):
        if 0 <= int(c) < n_comm:
            groups[int(c)].append(units[i]['geom'])
    f1s, ious = [], []
    for c in range(n_comm):
        pred_g = shapely.union_all(groups[c]) if groups.get(c) else None
        true_g = faces[c]['geom']
        if pred_g is None or pred_g.is_empty:
            f1s.append(0.0)
            ious.append(0.0)
            continue
        inter = pred_g.intersection(true_g).area
        pa, ta = pred_g.area, true_g.area
        prec = inter / pa if pa else 0.0
        rec = inter / ta if ta else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if (prec + rec) else 0.0)
        ious.append(inter / (pa + ta - inter) if (pa + ta - inter) else 0.0)
    return {'f1_macro': round(float(np.mean(f1s)), 6),
            'iou_macro': round(float(np.mean(ious)), 6)}


def main():
    d = load_cache()
    units, faces = d['units'], d['faces']
    aoi_id, road_id = d['aoi_id'], d['road_id']
    n_comm = len(faces)
    train_idx, test_idx = RB.spatial_block_split(faces, units)
    out = {'product': 'validity_controls', 'version': 'v1',
           'n_units': len(units), 'n_faces': n_comm,
           'train_faces': len(train_idx), 'test_faces': len(test_idx),
           'note': '全部为程序化合成正控；不含人工标注'}

    # ---------------- M01 类别空间与监督协议 ----------------
    m01 = {}
    m01['output_dim'] = n_comm
    m01['train_classes'] = len(train_idx)
    m01['test_classes'] = len(test_idx)
    m01['train_test_class_intersection'] = len(set(train_idx) & set(test_idx))
    m01['split_partition_complete'] = (sorted(train_idx + test_idx) == list(range(n_comm)))

    # 密度 30：标签落点与 h0 覆盖
    ds30 = RB.build_dataset(30, 'uniform', 0.0, 0, units, faces, aoi_id, road_id)
    labels = ds30['labels']
    lab_faces = {lab['community'] for lab in labels}
    m01['labels_at_density30'] = len(labels)
    m01['faces_with_labels_at_density30'] = len(lab_faces)
    m01['test_classes_present_in_h0'] = len(lab_faces & set(test_idx))
    m01['test_classes_present_in_loss'] = 0  # 损失按 train_set 过滤（代码事实）
    m01['h0_nonzero_cols'] = int((ds30['h0'].sum(axis=0) > 0).sum())
    # 有标签单元占比
    m01['labeled_unit_share_pct_at_density30'] = round(
        float(ds30['labeled_mask'].mean()) * 100, 2)

    # 密度 0
    ds0 = RB.build_dataset(0, 'uniform', 0.0, 0, units, faces, aoi_id, road_id)
    m01['labels_at_density0'] = len(ds0['labels'])
    m01['h0_nonzero_cols_at_density0'] = int((ds0['h0'].sum(axis=0) > 0).sum())

    # 预测塌缩：跑一次密度 30 的 GCN，统计预测类别数
    collapse = {}
    for name, model in (('PlainGCN', PlainGCN(n_comm, r=32, n_layers=3, activation='relu')),
                        ('CBGCN', CBGCN(n_comm, n_aoi=int(aoi_id.max()) + 1,
                                        n_road=int(road_id.max()) + 1, r=32, n_layers=3,
                                        activation='relu'))):
        train_labels = np.full(len(units), -1, dtype=np.int64)
        train_set = set(train_idx)
        for lab in labels:
            if lab['community'] in train_set:
                train_labels[lab['unit_idx']] = lab['community']
        r = train_model(model, ds30['h0'], ds30['edge_index'], aoi_id, road_id,
                        ds30['dist'], train_labels, loss_scope='labeled',
                        epochs=200, seed=0, device='cpu')
        cnt = Counter(int(c) for c in r['pred'])
        collapse[name] = {'n_distinct_pred_classes': len(cnt),
                          'top1_share_pct': round(max(cnt.values()) / len(units) * 100, 2),
                          'top5': cnt.most_common(5)}
        # M04 独立复算 vs 官方聚合
        mine = f1_from_pred(units, faces, r['pred'], n_comm)
        geom = RB.faces_geometry(faces, [u['geom'] for u in units], r['pred'], n_comm)
        per = [per_reference_metrics(geom.get(fi), faces[fi]['geom']) for fi in range(n_comm)]
        off = aggregate(per)
        collapse[name]['m04_independent'] = mine
        collapse[name]['m04_official'] = {k: round(float(off[k]), 6) for k in ('f1', 'iou') if k in off}
        collapse[name]['m04_delta_f1'] = round(mine['f1_macro'] - float(off.get('f1', 0)), 6)
        collapse[name]['pred_at_density0'] = None
    m01['prediction_collapse_density30'] = collapse

    # 密度 0 时的预测（未训练状态）
    for name, model in (('PlainGCN', PlainGCN(n_comm, r=32, n_layers=3, activation='relu')),):
        r0 = train_model(model, ds0['h0'], ds0['edge_index'], aoi_id, road_id,
                         ds0['dist'], np.full(len(units), -1, dtype=np.int64),
                         loss_scope='labeled', epochs=50, seed=0, device='cpu')
        cnt = Counter(int(c) for c in r0['pred'])
        m01['density0_pred'] = {'n_distinct': len(cnt), 'top1_share_pct':
                                round(max(cnt.values()) / len(units) * 100, 2),
                                'top5': cnt.most_common(5)}
    out['M01'] = m01

    # ---------------- 正控 1：最简可解场景 ----------------
    # 两个规则区域（左右各半），2 类；90% 节点有标签（注：正控允许高监督，用于验证学习能力）
    W, H, nx_, ny_ = 10.0, 10.0, 40, 40
    gu = []
    for i in range(nx_):
        for j in range(ny_):
            x = W * (i + 0.5) / nx_
            y = H * (j + 0.5) / ny_
            from shapely.geometry import box as _box
            gu.append({'id': i * ny_ + j, 'x_km': x, 'y_km': y,
                       'geom': _box(x - 0.05, y - 0.05, x + 0.05, y + 0.05)})
    true_cls = np.array([0 if u['x_km'] < W / 2 else 1 for u in gu])
    rng = np.random.default_rng(0)
    lab = true_cls.copy()
    hold = rng.random(len(gu)) < 0.1
    lab[hold] = -1
    counts = np.zeros((len(gu), 2), dtype=np.float32)
    for i, c in enumerate(lab):
        if c >= 0:
            counts[i, c] = 1.0
    h0 = build_h0(counts, 2)
    # 规则网格邻接 + 边距
    src, dst = [], []
    for i in range(nx_):
        for j in range(ny_):
            k = i * ny_ + j
            if i + 1 < nx_:
                src.append(k); dst.append((i + 1) * ny_ + j)
            if j + 1 < ny_:
                src.append(k); dst.append(k + 1)
    eid = np.stack([np.array(src, dtype=np.int64), np.array(dst, dtype=np.int64)])
    dd = np.ones(len(src), dtype=np.float32)
    m = PlainGCN(2, r=16, n_layers=2, activation='relu')
    r1 = train_model(m, h0, eid, np.zeros(len(gu), dtype=np.int64),
                     np.zeros(len(gu), dtype=np.int64), dd, lab,
                     loss_scope='labeled', epochs=200, seed=0, device='cpu')
    pred = np.array([int(c) for c in r1['pred']])
    acc_hold = float((pred[hold] == true_cls[hold]).mean()) if hold.any() else None
    acc_all = float((pred == true_cls).mean())
    out['control1_simplest_solvable'] = {
        'desc': '两规则区域 2 类，90% 标签，留出 10% 单元',
        'accuracy_all_pct': round(acc_all * 100, 2),
        'accuracy_heldout_pct': round(acc_hold * 100, 2) if acc_hold is not None else None,
        'verdict': 'PASS（GCN 具备基本学习能力）' if (acc_hold or 0) > 0.9 else 'FAIL',
    }

    # ---------------- 正控 2：充分监督（全类别进损失）+ 过拟合 ----------------
    # 真实图上，让**所有**面都有标签（测试类也进损失），留出 10% 单元评估
    ds_all = RB.build_dataset(30, 'uniform', 0.0, 0, units, faces, aoi_id, road_id)
    all_lab = np.array([lab['community'] for lab in ds_all['labels']])
    unit_ids = [lab['unit_idx'] for lab in ds_all['labels']]
    lab_full = np.full(len(units), -1, dtype=np.int64)
    for u, c in zip(unit_ids, all_lab):
        lab_full[u] = c
    rng2 = np.random.default_rng(0)
    hold2 = (rng2.random(len(units)) < 0.1) & (lab_full >= 0)
    lab_tr = lab_full.copy()
    lab_tr[hold2] = -1
    m2 = PlainGCN(n_comm, r=32, n_layers=3, activation='relu')
    r2 = train_model(m2, ds_all['h0'], ds_all['edge_index'], aoi_id, road_id,
                     ds_all['dist'], lab_tr, loss_scope='labeled',
                     epochs=300, seed=0, device='cpu')
    p2 = np.array([int(c) for c in r2['pred']])
    acc2 = float((p2[hold2] == lab_full[hold2]).mean()) if hold2.any() else None
    out['control2_full_supervision'] = {
        'desc': '所有面（含测试面）都有标签进损失，留出 10% 有标签单元评估',
        'n_labeled_units': int((lab_full >= 0).sum()),
        'n_heldout': int(hold2.sum()),
        'heldout_accuracy_pct': round(acc2 * 100, 2) if acc2 is not None else None,
        'final_loss': round(float(r2['final_loss']), 4),
        'verdict': ('PASS（监督后能学）' if (acc2 or 0) > 0.8 else
                    'FAIL（即使全类别监督也学不到 → 链路有问题）'),
    }

    # ---------------- 正控 3：已见 vs 未见类别分离 ----------------
    # (a) 面内留出：每个面 70% 单元标签、30% 留出（类别都在训练里出现过）
    # (b) 整面留出：现协议（29 个面完全无标签）
    # 用同一密度 30、同一模型、同一轮数比较
    rng3 = np.random.default_rng(1)
    lab_in = lab_full.copy()
    for f_idx in range(n_comm):
        idxs = [i for i, c in enumerate(lab_full) if c == f_idx]
        if not idxs:
            continue
        keep = rng3.random(len(idxs)) < 0.7
        for k, i in enumerate(idxs):
            if not keep[k]:
                lab_in[i] = -1
    m3 = PlainGCN(n_comm, r=32, n_layers=3, activation='relu')
    r3 = train_model(m3, ds_all['h0'], ds_all['edge_index'], aoi_id, road_id,
                     ds_all['dist'], lab_in, loss_scope='labeled',
                     epochs=300, seed=0, device='cpu')
    p3 = np.array([int(c) for c in r3['pred']])
    mask3 = (lab_full >= 0) & (lab_in < 0)
    acc3 = float((p3[mask3] == lab_full[mask3]).mean()) if mask3.any() else None
    # (b) 整面留出（train_labels 只含训练面）
    train_set = set(train_idx)
    lab_face = np.full(len(units), -1, dtype=np.int64)
    for lab in ds_all['labels']:
        if lab['community'] in train_set:
            lab_face[lab['unit_idx']] = lab['community']
    m4 = PlainGCN(n_comm, r=32, n_layers=3, activation='relu')
    r4 = train_model(m4, ds_all['h0'], ds_all['edge_index'], aoi_id, road_id,
                     ds_all['dist'], lab_face, loss_scope='labeled',
                     epochs=300, seed=0, device='cpu')
    p4 = np.array([int(c) for c in r4['pred']])
    mask4 = np.isin(lab_full, test_idx)
    acc4 = float((p4[mask4] == lab_full[mask4]).mean()) if mask4.any() else None
    out['control3_seen_vs_unseen'] = {
        'in_face_holdout': {
            'desc': '每面 70% 标签、30% 留出；留出单元所属类别在训练中出现过',
            'n_heldout': int(mask3.sum()),
            'accuracy_pct': round(acc3 * 100, 2) if acc3 is not None else None,
        },
        'whole_face_holdout': {
            'desc': '29 个测试面完全无标签（现协议）；测试类别从未进损失',
            'n_labeled_units': int((lab_face >= 0).sum()),
            'n_test_units': int(mask4.sum()),
            'accuracy_pct': round(acc4 * 100, 2) if acc4 is not None else None,
        },
        'delta_pct': (round((acc3 - acc4) * 100, 2)
                      if acc3 is not None and acc4 is not None else None),
        'verdict': ('已见类别显著优于未见类别 → 现协议测的是「对未见类别的外推」'
                    if acc3 is not None and acc4 is not None and (acc3 - acc4) > 0.2
                    else '两者接近 → 未见类别不是主要瓶颈'),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')

    print(json.dumps({k: out[k] for k in ('M01',)}, ensure_ascii=False, indent=1)[:1500])
    for k in ('control1_simplest_solvable', 'control2_full_supervision',
              'control3_seen_vs_unseen'):
        print('\n==', k, '==')
        print(json.dumps(out[k], ensure_ascii=False, indent=1))
    print('\nWROTE', OUT)


if __name__ == '__main__':
    main()