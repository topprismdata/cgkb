"""式(12)–(15) 面积评价 + 图5 CDF + 分层与压力实验统计。

指标定义（论文 §3.1）：
  Precision = S(b^g_c) ∩ S(b^r_c) / S(b^r_c)
  Recall    = S(b^g_c) ∩ S(b^r_c) / S(b^g_c)
  F1        = 2PR/(P+R)
  IoU       = S(b^r_c ∩ b^g_c) / S(b^r_c ∪ b^g_c)

**命名纪律**：本项目用 T02 面作参考几何，故指标一律称 `Reference-Reconstruction`，
**不得**表述为"真实社区边界准确率"（见 WP0 §6）。
"""
import numpy as np


def per_reference_metrics(pred_geom, ref_geom, pred_area=None, ref_area=None):
    """单个参考面的一组指标（面积制）。pred/ref 为 shapely 几何或 None。

    **实现说明**：IoU 用面积恒等式 `|A∩B| / (|A| + |B| - |A∩B|)`，不显式求并集——
    显式 union 在"预测面 = 数千 Voronoi 单元的并集"这种复杂几何上极慢（实测把
    单配置评测从秒级拖到分钟级）。数学上完全等价。
    """
    a_ref = ref_geom.area if ref_area is None else ref_area
    if pred_geom is None or pred_geom.is_empty:
        return {'precision': 0.0, 'recall': 0.0, 'f1': 0.0, 'iou': 0.0,
                'pred_area': 0.0, 'ref_area': a_ref}
    a_pred = pred_geom.area if pred_area is None else pred_area
    inter = pred_geom.intersection(ref_geom).area
    p = inter / a_pred if a_pred > 0 else 0.0
    r = inter / a_ref if a_ref > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    union = a_pred + a_ref - inter
    iou = inter / union if union > 0 else 0.0
    return {'precision': p, 'recall': r, 'f1': f1, 'iou': iou,
            'pred_area': a_pred, 'ref_area': a_ref}


def aggregate(per_ref):
    """逐参考面指标 → 汇总（论文表1 的口径：逐社区算完再平均）。"""
    if not per_ref:
        return {}
    out = {}
    for k in ('precision', 'recall', 'f1', 'iou'):
        vals = [m[k] for m in per_ref]
        out[k] = float(np.mean(vals))
        out[k + '_median'] = float(np.median(vals))
        out[k + '_p10'] = float(np.percentile(vals, 10))
        out[k + '_p90'] = float(np.percentile(vals, 90))
    out['n_reference_areas'] = len(per_ref)
    out['n_with_zero_iou'] = sum(1 for m in per_ref if m['iou'] == 0.0)
    out['n_with_zero_precision'] = sum(1 for m in per_ref if m['precision'] == 0.0)
    # 拒绝率（GPT 预注册指标）：模型**未能为该面产出任何有效归属**的比例。
    # 论文原文没有拒绝机制（原始 CB-GCN 不具备自动发现新社区的能力），
    # 故此处只作扩展指标，不算论文组件。
    out['rejection_rate_pct'] = round(
        sum(1 for m in per_ref if m['iou'] == 0.0) / max(1, len(per_ref)) * 100, 2)
    return out


def cdf(values):
    """图5 的累积分布函数（升序分位）。"""
    if not len(values):
        return {'x': [], 'y': []}
    v = np.sort(np.asarray(values, dtype=float))
    y = np.arange(1, len(v) + 1) / len(v)
    return {'x': [float(t) for t in v], 'y': [float(t) for t in y]}


def stratified_by_density(per_ref, density_by_id, median_split=True):
    """图6–8：按参考面内楼栋密度中位数分两类（高/低密度）。"""
    ids = sorted(per_ref)
    dens = [density_by_id.get(i, 0.0) for i in ids]
    if not dens:
        return {}
    thr = float(np.median(dens)) if median_split else None
    low = [per_ref[i] for i, d in zip(ids, dens) if thr is not None and d < thr]
    high = [per_ref[i] for i, d in zip(ids, dens) if thr is not None and d >= thr]
    return {'density_threshold': thr,
            'low_density': aggregate(low), 'high_density': aggregate(high)}


def pressure_summary(runs):
    """压力实验（点位密度 / 噪声 / 分布）汇总：逐配置的均值与配对差异。"""
    out = []
    for cfg, methods in runs.items():
        row = {'config': cfg}
        for mname, per_ref in methods.items():
            agg = aggregate(per_ref)
            for k in ('precision', 'recall', 'f1', 'iou'):
                row[f'{mname}.{k}'] = agg.get(k)
        out.append(row)
    return out
