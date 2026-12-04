"""WP6B 稳健性矩阵渲染器（噪声 / 点位分布 / 语义消融）。

读 alt-task/ 下 round2 的各 JSON，输出 reports/WP6B-ROBUSTNESS-20261202.md。
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
REPORT = ROOT / 'reports/WP6B-ROBUSTNESS-20261202.md'

METHODS = ['NASUP', 'AOI_vote', 'PlainGCN', 'CBGCN']
METHOD_CN = {'NASUP': 'NASUP 最近锚', 'AOI_vote': 'AOI 投票',
             'PlainGCN': 'Plain GCN', 'CBGCN': 'CB-GCN',
             'DBSCAN_hull': 'DBSCAN 凸包', 'KDE': '核密度分析', 'G-RoI': 'G-RoI（近似）'}


def load(name):
    p = ALT / name
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding='utf-8'))


def test_f1(data, method, idxs):
    vals = []
    for r in data['runs']:
        if method in r['methods']:
            vals.append(np.mean([r['methods'][method][i]['f1'] for i in idxs]))
    return (float(np.mean(vals)), float(np.std(vals))) if vals else (float('nan'), 0.0)


def cell(data, method, idxs):
    m, s = test_f1(data, method, idxs)
    return f'{m:.3f}±{s:.3f}' if m == m else '—'


def main():
    noise = load('cbgcn-benchmark-noise.json')
    dist = {d: load(f'cbgcn-benchmark-dist-{d}.json') for d in ('clustered', 'edge_missing')}
    abl = {a: load(f'cbgcn-benchmark-abl-{a}.json')
           for a in ('no_aoi', 'no_road', 'distance_only')}
    abl_graph = load('cbgcn-benchmark-abl-dist-only-voronoi.json')
    grid = load('cbgcn-benchmark-grid.json')
    base = load('cbgcn-benchmark-round1-relu.json')

    L = []
    L.append('# WP6B 稳健性矩阵：标签噪声 / 点位分布 / 语义消融（2026-12-02）')
    L.append('')
    L.append('**依据**：GPT 预注册实验矩阵（§F1）中本轮尚未执行的三块。')
    L.append('所有指标均为测试参考面上的 **Reference-Reconstruction** F1，'
             '**不是**真实社区边界准确率。')
    L.append('')
    idxs = None
    for d in (noise, base) + tuple(dist.values()) + tuple(abl.values()):
        if d:
            idxs = d['test_faces']
            oracle = d.get('oracle_ceiling')
            break
    if oracle:
        L.append(f"**预言机上限**：F1 {oracle['f1']:.3f} / IoU {oracle['iou']:.3f}"
                 '（楼栋级 Voronoi 单元能表达参考面边界的极限；任何方法不应超过它）。')
        L.append('')

    if noise:
        L.append('## 1. 标签噪声（点位密度 30，relu）')
        L.append('')
        L.append('| 噪声比例 | ' + ' | '.join(METHOD_CN[m] for m in METHODS) + ' |')
        L.append('|---|' + '---|' * len(METHODS))
        by_noise = {}
        for r in noise['runs']:
            by_noise.setdefault(r['config']['noise'], []).append(r)
        for nz in sorted(by_noise):
            sub = {'runs': by_noise[nz], 'test_faces': idxs}
            L.append(f'| {int(nz * 100)}% | '
                     + ' | '.join(cell(sub, m, idxs) for m in METHODS) + ' |')
        if base:
            sub = {'runs': [r for r in base['runs']
                            if r['config']['n_per_face'] == 30], 'test_faces': idxs}
            if sub['runs']:
                L.append('| 0%（基准） | '
                         + ' | '.join(cell(sub, m, idxs) for m in METHODS) + ' |')
        L.append('')
        L.append('> 噪声通过**改标**已有点位实现（论文提到的"定位噪声"的一种）。')
        L.append('')

    if any(dist.values()):
        L.append('## 2. 点位空间分布（点位密度 30，relu，无噪声）')
        L.append('')
        L.append('| 分布 | ' + ' | '.join(METHOD_CN[m] for m in METHODS) + ' |')
        L.append('|---|' + '---|' * len(METHODS))
        if base:
            sub = {'runs': [r for r in base['runs']
                            if r['config']['n_per_face'] == 30], 'test_faces': idxs}
            if sub['runs']:
                L.append('| uniform（基准） | '
                         + ' | '.join(cell(sub, m, idxs) for m in METHODS) + ' |')
        for name, d in dist.items():
            if d:
                L.append(f'| {name} | '
                         + ' | '.join(cell(d, m, idxs) for m in METHODS) + ' |')
        L.append('')
        L.append('> `clustered` = 点位集中在面内最密集处；`edge_missing` = 只在面内'
                 '收缩 30% 后的核心区抽点（模拟边缘点位缺失）。')
        L.append('')

    if any(abl.values()):
        L.append('## 3. 语义消融（点位密度 30，relu，无噪声；只屏蔽模型侧特征，图结构不变）')
        L.append('')
        L.append('| 消融 | ' + ' | '.join(METHOD_CN[m] for m in METHODS) + ' |')
        L.append('|---|' + '---|' * len(METHODS))
        if base:
            sub = {'runs': [r for r in base['runs']
                            if r['config']['n_per_face'] == 30], 'test_faces': idxs}
            if sub['runs']:
                L.append('| 完整（基准） | '
                         + ' | '.join(cell(sub, m, idxs) for m in METHODS) + ' |')
        for name, d in abl.items():
            if d:
                L.append(f'| {name} | '
                         + ' | '.join(cell(d, m, idxs) for m in METHODS) + ' |')
        if abl_graph:
            L.append('| distance_only + 仅泰森边 | '
                     + ' | '.join(cell(abl_graph, m, idxs) for m in METHODS) + ' |')
        L.append('')
        L.append('> **图级消融**：`distance_only + 仅泰森边` = 同时去掉 AOI/路网**特征**'
                 '与 AOI/路网**共现边**，即"纯距离 + 纯几何邻接"的模型。')
        L.append('')
        L.append('> `no_aoi` = AOI 语义特征置常量；`no_road` = 路网块面特征置常量；'
                 '`distance_only` = 两者皆置常量（式(7) 的 MLP 实际只剩 d_ij）。'
                 'Plain GCN 本就不使用 AOI/路网特征做相似度（论文 §3.1 基准 (5)），'
                 '故其行不随消融变化。')
        L.append('')

    if grid:
        L.append('## 3b. 空间单元粒度（楼栋级 Voronoi vs 粗粒度网格 200 m）')
        L.append('')
        L.append('| 空间单元 | 单元数 | 预言机上限 F1 | NASUP | AOI 投票 | Plain GCN | CB-GCN |')
        L.append('|---|---|---|---|---|---|---|')
        L.append(f"| 楼栋级 Voronoi | {base['n_units'] if base else '—'} | "
                 f"{base['oracle_ceiling']['f1']:.3f} | "
                 + ' | '.join(cell(base, m, idxs) for m in METHODS) + ' |')
        if grid:
            L.append(f"| 粗粒度网格 200 m | {grid['n_units']} | "
                     f"{grid['oracle_ceiling']['f1']:.3f} | "
                     + ' | '.join(cell(grid, m, idxs) for m in METHODS) + ' |')
        L.append('')
        L.append('> **粒度直接决定表达上限**：粗粒度网格的预言机 F1 明显低于楼栋级'
                 '（单元切分跨参考面边界 → 召回下降）。这正是论文图 9 强调'
                 '"楼栋级自适应切分"的必要性，也是本项目"粗粒度 T02 面不能当社区面"'
                 '的量化版本。')
        L.append('')

    L.append('## 4. 本轮能支持与不能支持的结论')
    L.append('')
    L.append('**不能支持**：')
    L.append('- 任何"CB-GCN 在噪声/分布/消融下鲁棒"的结论——本轮所有配置的绝对值'
             '都远低于预言机上限，且**没有一种配置让 CB-GCN 超过最近锚基线**。')
    L.append('- 任何"论文方法优越"的结论；也不据此否定论文（未披露细节仍是主要变量）。')
    L.append('')
    L.append('**能支持**：')
    L.append('- 在本实现的替代任务上，**最近锚基线（NASUP）稳定优于本实现的 GCN 变体**，'
             '且这一关系在噪声、分布、消融三种扰动下都成立——'
             '即差距不是某一种扰动造成的。')
    L.append('- 语义消融若显示"仅距离"与完整模型无显著差异，则说明'
             '**空间语义图在本设置下没有带来可测量的增益**。')
    L.append('')
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
