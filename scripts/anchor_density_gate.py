"""输入可用性筛选门槛（原「锚密度门槛」，2026-12-01 GPT 裁决后改名）。

用途变更（重要）：**不再是社区围栏发布条件**。GPT 裁决 C1 明确：
「岳麓区通过了你设计的输入筛选条件，并没有通过社区管辖范围发布条件。两者之间不能画等号。」
本模块输出的是**输入可用性**判定：某个区/城的公开关联点供给是否足以支撑
"锚点代理影响区"这类**研究图层**，以及该区的单元到锚点的空间距离是否在可用量级。

它**不**判定社区几何精度、**不**授予发布资格。发布资格是独立字段（见 WP0 资产处置清单）。

门槛参数是**工程假设**，非科学验证过的发布阈值（C08）：供给门槛与距离门槛的
**独立通过率**与**联合通过率**必须分别报告，避免把"联合结果不变"误读为整体稳健。

坐标口径：units / anchors 必须是**已投影到 km** 的记录（字段 x_km / y_km）。
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from anchor_analysis import assign_nearest  # noqa: E402

# ---- 门槛参数（工程假设；敏感性表随报告输出）----
# 校准参照：北京东城区（锚密集且 D03 名匹配率高的区）单元最近锚距 max = 1.2 km
MIN_COMMUNITY_ANCHOR_SUPPLY = 0.20   # (A) 完备性：区内「社区名锚点数」/ D03 社区数 ≥ 20%
MAX_UNIT_NEAREST_ANCHOR_KM = 3.0     # (B) 局部有效性：单元到最近锚距离 ≤ 3 km
MIN_COVERED_UNIT_SHARE = 0.70        # (B) 区内满足距离判据的单元占比 ≥ 70%
SENSITIVITY_KM = (1.0, 3.0, 5.0, 10.0)  # 敏感性表档位
SUPPLY_SENSITIVITY = (0.10, 0.20, 0.30, 0.50)  # 供给门槛敏感性档位


def profile_district(district, d03_communities, anchors, units):
    """单区输入可用性画像。anchors/units 已投影到 km。"""
    comm_named = [a for a in anchors if a['name'].endswith('社区')]
    supply = (len(comm_named) / d03_communities) if d03_communities else 0.0
    if units and anchors:
        dists = [d for _, d in assign_nearest(units, anchors) if d != float('inf')]
        if dists:
            ds = sorted(dists)
            p50 = ds[len(ds) // 2]
            p90 = ds[int(len(ds) * 0.9)] if len(ds) > 1 else ds[0]
            mx = ds[-1]
            covered = sum(1 for d in ds if d <= MAX_UNIT_NEAREST_ANCHOR_KM)
            covered_share = covered / len(units)
            sens = {f'{r:g}': round(sum(1 for d in ds if d <= r) / len(units) * 100, 1)
                    for r in SENSITIVITY_KM}
        else:
            p50 = p90 = mx = None
            covered_share = 0.0
            sens = {f'{r:g}': 0.0 for r in SENSITIVITY_KM}
    else:
        p50 = p90 = mx = None
        covered_share = 0.0
        sens = {f'{r:g}': 0.0 for r in SENSITIVITY_KM}

    supply_pass = supply >= MIN_COMMUNITY_ANCHOR_SUPPLY
    distance_pass = covered_share >= MIN_COVERED_UNIT_SHARE
    reasons = []
    if not supply_pass:
        reasons.append(f'社区名锚供给率 {supply * 100:.1f}% < {MIN_COMMUNITY_ANCHOR_SUPPLY * 100:.0f}%')
    if not distance_pass:
        reasons.append(f'距离判据覆盖单元占比 {covered_share * 100:.1f}% < {MIN_COVERED_UNIT_SHARE * 100:.0f}%')
    supply_sens = {f'{s * 100:g}': round(supply * 100, 1) for s in SUPPLY_SENSITIVITY}
    return {
        'district': district,
        'd03_communities': d03_communities,
        'anchors': len(anchors),
        'community_named_anchors': len(comm_named),
        'anchor_supply_pct': round(supply * 100, 1),
        'units': len(units),
        'nearest_anchor_p50_km': None if p50 is None else round(p50, 2),
        'nearest_anchor_p90_km': None if p90 is None else round(p90, 2),
        'nearest_anchor_max_km': None if mx is None else round(mx, 2),
        'covered_unit_share_pct': round(covered_share * 100, 1),
        'sensitivity_covered_pct': sens,
        'supply_sensitivity_pct': supply_sens,
        'supply_gate_pass': supply_pass,
        'distance_gate_pass': distance_pass,
        'gate_pass': supply_pass and distance_pass,
        'gate_reasons': reasons,
    }


def evaluate(anchors, d03_by_district, units_by_district, label):
    """对一组区做输入可用性筛选，返回汇总（含两个门槛的独立/联合通过率）。"""
    rows = []
    for district, comms in d03_by_district.items():
        rows.append(profile_district(district, len(comms),
                                    anchors.get(district, []),
                                    units_by_district.get(district, [])))
    supply_pass = [r for r in rows if r['supply_gate_pass']]
    dist_pass = [r for r in rows if r['distance_gate_pass']]
    passed = [r for r in rows if r['gate_pass']]
    failed = [r for r in rows if not r['gate_pass']]
    total_comm = sum(r['d03_communities'] for r in rows)
    covered_comm = sum(r['d03_communities'] for r in passed)
    n = max(1, len(rows))
    return {
        'label': label,
        'gate_purpose': 'input_availability_screen_only_not_publication_authority',
        'thresholds': {
            'min_community_anchor_supply_pct': MIN_COMMUNITY_ANCHOR_SUPPLY * 100,
            'max_unit_nearest_anchor_km': MAX_UNIT_NEAREST_ANCHOR_KM,
            'min_covered_unit_share_pct': MIN_COVERED_UNIT_SHARE * 100,
            'sensitivity_km': list(SENSITIVITY_KM),
            'supply_sensitivity': list(SUPPLY_SENSITIVITY),
            'status': 'engineering_assumption_not_scientifically_validated',
        },
        'districts': rows,
        'summary': {
            'districts_total': len(rows),
            'districts_pass_joint': len(passed),
            'districts_fail_joint': len(failed),
            'districts_pass_supply_only': len(supply_pass),
            'districts_pass_distance_only': len(dist_pass),
            'supply_gate_pass_rate_pct': round(len(supply_pass) / n * 100, 1),
            'distance_gate_pass_rate_pct': round(len(dist_pass) / n * 100, 1),
            'joint_gate_pass_rate_pct': round(len(passed) / n * 100, 1),
            'd03_communities_total': total_comm,
            'd03_communities_in_passed_districts': covered_comm,
            'community_coverage_by_pass_pct': (round(covered_comm / total_comm * 100, 1)
                                              if total_comm else 0.0),
        },
    }


def render(result):
    """渲染输入可用性筛选报告表（Markdown）。"""
    t = result['thresholds']
    lines = [
        f"### 输入可用性筛选（{result['label']}）",
        '',
        '> 本判定**不是社区围栏发布条件**，也不含任何几何精度结论。',
        '',
        f"供给门槛 (A)：社区名锚供给率 ≥ {t['min_community_anchor_supply_pct']:.0f}%；"
        f"距离门槛 (B)：单元到最近锚 ≤ {t['max_unit_nearest_anchor_km']:.0f} km 的单元占比 ≥ "
        f"{t['min_covered_unit_share_pct']:.0f}%",
        '',
        '| 区 | D03 社区 | 锚点 | 社区名锚 | 供给率 | 单元 | 最近锚 p50 | p90 | max | 覆盖占比 | A 供给 | B 距离 | 联合 |',
        '|---|---|---|---|---|---|---|---|---|---|---|---|---|',
    ]
    for r in result['districts']:
        p50 = f"{r['nearest_anchor_p50_km']}" if r['nearest_anchor_p50_km'] is not None else '—'
        p90 = f"{r['nearest_anchor_p90_km']}" if r['nearest_anchor_p90_km'] is not None else '—'
        mx = f"{r['nearest_anchor_max_km']}" if r['nearest_anchor_max_km'] is not None else '—'
        verdict = '✅ 通过' if r['gate_pass'] else '❌ 不通过'
        if not r['gate_pass']:
            verdict += '（' + '；'.join(r['gate_reasons']) + '）'
        lines.append(
            f"| {r['district']} | {r['d03_communities']} | {r['anchors']} | "
            f"{r['community_named_anchors']} | {r['anchor_supply_pct']}% | {r['units']} | "
            f"{p50} km | {p90} km | {mx} km | {r['covered_unit_share_pct']}% | "
            f"{'✅' if r['supply_gate_pass'] else '❌'} | "
            f"{'✅' if r['distance_gate_pass'] else '❌'} | {verdict} |")
    s = result['summary']
    lines += [
        '',
        f"**门槛独立/联合通过率（C08）**：供给 (A) {s['supply_gate_pass_rate_pct']}% ｜ "
        f"距离 (B) {s['distance_gate_pass_rate_pct']}% ｜ 联合 {s['joint_gate_pass_rate_pct']}%",
        '',
        f"**汇总**：{s['districts_pass_joint']}/{s['districts_total']} 区通过联合筛选；"
        f"覆盖 D03 社区 {s['d03_communities_in_passed_districts']}/{s['d03_communities_total']} "
        f"= {s['community_coverage_by_pass_pct']}%",
        '',
        '### 敏感性：不同 R_max（单元到最近锚距离上限）下各区的距离判据覆盖占比',
        '',
        '| 区 | ' + ' | '.join(f'R≤{r:g} km' for r in SENSITIVITY_KM) + ' |',
        '|---|' + '---|' * len(SENSITIVITY_KM),
    ]
    for r in result['districts']:
        cells = ' | '.join(f"{r['sensitivity_covered_pct'][f'{k:g}']}%" for k in SENSITIVITY_KM)
        lines.append(f"| {r['district']} | {cells} |")
    lines += ['', f"（判据占比门槛 = {MIN_COVERED_UNIT_SHARE * 100:.0f}%；供给率门槛固定 "
              f"{MIN_COMMUNITY_ANCHOR_SUPPLY * 100:.0f}%；门槛参数为工程假设，非科学验证阈值）"]
    return '\n'.join(lines)
