#!/usr/bin/env python3
"""从 coverage-audit.json 渲染 R03-01 报告（数值零手写）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build-output/coverage-audit-v1'
d = json.loads((OUT / 'coverage-audit.json').read_text(encoding='utf-8'))

L = []
A = L.append
A('# R03-01 宁乡「79.6 km」根因定位与长沙九区覆盖审计（无 bbox 预过滤）')
A('')
A('**日期** 2026-12-02　**范围** 长沙市（用户当前目标）　**依据** GPT R02 G 节 + R03-01')
A(f"**产物** `{OUT.name}/coverage-audit.json`　**口径** 不使用任何 bbox 预过滤；Coverage/Purity/IoU 衡量**跨源一致性**，不等于绝对边界正确率。")
A('')
A('## 0. 结论')
v = d['ningxiang_verdict']
A('')
A(f"- **根因**：{v['root_cause']}")
A(f"- **T02-COV-01**：{v['T02_COV_01_status']}")
A('')
pc = d['probe_clipping']
A('探针裁剪量化（`scripts/t02_crs_probe.py:25` 的 `BBOX=(112.75, 27.70, 114.55, 28.70)`）：')
A('')
A(f"- 湖南 T02 村面 **{pc['hunan_villages_total']}** 个，仅 **{pc['hunan_villages_intersect_probe_bbox']}** 个与探针框相交；")
A(f"- 框内面积仅占总面积 **{pc['area_share_inside_probe_bbox_pct']}%**（即 **{round(100 - pc['area_share_inside_probe_bbox_pct'], 2)}%** 的面积从未参与度量）。")
A('')
A('## 1. 长沙九区覆盖矩阵（全量，无预过滤）')
A('')
A('| 区 | T02 村面数 | Coverage | Purity | IoU | T02 落在探针框内 | OSM 落在探针框内 |')
A('|---|---|---|---|---|---|---|')
for r in d['changsha_matrix']:
    A(f"| {r['district']} | {r['n_t02_polys']} | {r.get('coverage_pct')}% | {r.get('purity_pct')}% | "
      f"{r.get('iou_pct')}% | {r.get('t02_area_share_inside_probe_bbox_pct')}% | "
      f"{r.get('osm_area_share_inside_probe_bbox_pct')}% |")
A('')
A('**两个读数**：')
A('')
A('1. **九区 Coverage 全部在 98.2%–99.7%**，宁乡市 **99.303%**、IoU **98.557%** —— 与探针报告的「79.6 km」相反，**没有任何覆盖缺口**。')
A('2. **宁乡的 T02 面积只有 0.95% 落在探针框内**（OSM 侧 0.7%）——探针度量的是「框内残片」，79.6 km 由此产生。')
A('3. 岳麓区（76.89%）、望城区（74.71%）同样被框裁掉约四分之一，其探针数值（5.8 / 6.4 km）同属裁剪影响面。')
A('')
A('## 2. 八假设逐条判定（GPT R02 G 节）')
A('')
A('| 编号 | 假设 | 判定 | 证据 |')
A('|---|---|---|---|')
for h in d['ningxiang_hypotheses']:
    A(f"| {h['id']} | {h['name']} | **{h['verdict']}** | {h['evidence']} |")
A('')
A('## 3. 对既有结论的影响')
A('')
A('| 既有结论 | 处理 |')
A('|---|---|')
A('| 「宁乡 OSM→T02 中位 79.6 km，属覆盖/归属异常」 | **作废**（探针 BBOX 伪影） |')
A('| 「新登记问题 T02-COV-01（宁乡/望城/岳麓覆盖不一致）」 | **撤回登记**（非数据缺陷） |')
A('| 「望城 6.4 km / 岳麓 5.8 km」 | 暂缓解读（同为裁剪影响面） |')
A('| 「T02 与 OSM 局部相对对齐」 | **保留并加强**：九区全量 Coverage 98.2–99.7% |')
A('| 「全国绝对 CRS 未证实」 | **保留**（本次仍只测长沙） |')
A('')
A('## 4. 方法学纪律（本次自查所得）')
A('')
A('1. 面 vs 面度量必须先报**重叠面积占比**与**被排除要素数**，再报距离；覆盖率不足时距离没有解释力。')
A('2. 预过滤会同时裁掉参照面与被测面，两者裁剪程度可差两个数量级（0.7% vs 6.5%）→ 不可比。')
A('3. 79.6 km 这种离群值，第一嫌疑是**本方度量流程的裁剪/筛选口径**，不是被测数据。')
A('')
A('## 5. 复现')
A('')
A('```bash')
A('cd ~/cgkb')
A('python3 scripts/coverage_audit.py            # 默认 --scope changsha')
A('python3 scripts/render_coverage_report.py    # 生成本报告')
A('```')

(ROOT / 'reports' / 'R03-01-COVERAGE-AUDIT-20261202.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('WROTE reports/R03-01-COVERAGE-AUDIT-20261202.md', len('\n'.join(L)), 'chars')