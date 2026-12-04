# 长沙社区层独立对标实验 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在长沙市上完成一次全自动的「社区范围推断」独立实现（CB-GCN analogue），产出 WP7 对标表的第二个城市行（长沙 vs 北京东城），全程无手工核验。

**Architecture:** 复用现有 `scripts/build_fence.py`（五级围栏流水线）作为空间底座，新增两个分析脚本：`scripts/anchor_analysis.py`（锚点抽取 + 最近锚分配 + leave-anchor-out 指标，可复用模块）与 `scripts/changsha_community.py`（长沙专属：锚点↔D03 社区匹配 + 社区候选范围推断）。所有产物为 JSON + Markdown 报告，追加式落盘。

**Tech Stack:** Python 3.9.6 / shapely 2.0.7（含 STRtree）/ pyshp 3.1.9 / pytest 8.4.2 / osmium（pbf 过滤）/ D03 三表（UTF-8-sig CSV + gzip JSON）/ T02 shapefile / OSM t03-admin-boundaries.geojson

## Global Constraints

- **D10 全自动**：禁止任何手工验证集 / 人工核验 / 人工裁定；所有判定为可复现的自动化指标。
- **零采购**：只用已下载的公开数据（T02 / D03 / OSM），不下载新数据、不调付费 API。
- **不修改冻结区**：`~/cgkb/frozen/beijing-baseline-v1/` 只读。
- **不删历史**：报告与决策日志一律 append-only 更正块（SUPERSEDED 块），不重写既有主张。
- **诚实标注**：任何匹配率/覆盖率必须标明口径与基数；6.9% 锚匹配记为**供给事实**，不得表述为方法缺陷。
- **无 git**：`~/cgkb` 不是 git 仓库 → 用「命令+期望输出+落盘产物」作检查点，替代 commit 步骤。
- **数据路径**：`~/cgkb` 为工作根；本计划所有路径相对 `~/cgkb`。

---

### Task 1: `build_fence.py` 名称提取补 `CJDCQMC` fallback

**Files:**
- Modify: `scripts/build_fence.py:189`（名称提取行）
- Create: `tests/test_build_fence_names.py`

**Interfaces:**
- Consumes: 无（首个任务）
- Produces: `build_fence.py` 的村名提取顺序变为 `XZQMC → name → 村名 → CJDCQMC → BLOCK_NAME → comname`；`tests/test_build_fence_names.py::test_name_fallback_order`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_build_fence_names.py
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / 'scripts' / 'build_fence.py'


def test_name_fallback_order():
    """名称提取必须覆盖湖南 T02 的 CJDCQMC 字段，且排在 comname 之前。"""
    text = SRC.read_text(encoding='utf-8')
    m = re.search(r"name = str\(rec\.get\((.*?)\)\)\.strip\(\)", text)
    assert m, '未找到名称提取行'
    chain = m.group(1)
    for field in ("'XZQMC'", "'name'", "'村名'", "'CJDCQMC'", "'BLOCK_NAME'", "'comname'"):
        assert field in chain, f'名称提取缺 {field}'
    assert chain.index("'CJDCQMC'") < chain.index("'comname'"), 'CJDCQMC 顺序错误'
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd ~/cgkb && python3 -m pytest tests/test_build_fence_names.py -v`
Expected: FAIL — `AssertionError: 名称提取缺 'CJDCQMC'`

- [ ] **Step 3: 最小实现**

编辑 `scripts/build_fence.py` 第 189 行：

```python
        name = str(rec.get('XZQMC') or rec.get('name') or rec.get('村名') or rec.get('CJDCQMC') or rec.get('BLOCK_NAME') or rec.get('comname') or '').strip()
```

- [ ] **Step 4: 跑测试确认通过**

Run: `cd ~/cgkb && python3 -m pytest tests/test_build_fence_names.py -v`
Expected: PASS — `1 passed`

- [ ] **Step 5: 检查点** — 打印改动行确认

Run: `cd ~/cgkb && grep -n "CJDCQMC" scripts/build_fence.py`
Expected: 命中第 189 行（唯一一处）

---

### Task 2: 长沙市五级围栏构建

**Files:**
- Create: `build-output/changsha-pilot-v1/`（geojson + summary.json + report.md，由脚本生成）
- Read: `data/t02-raw/湖南村界/湖南省村庄面1.shp`、`data/t01/raw/D03/divisions.csv`、`data/t01/sources/OSM_raw/t03-admin-boundaries.geojson`

**Interfaces:**
- Consumes: Task 1 的 `build_fence.py`
- Produces: `build-output/changsha-pilot-v1/summary.json`，含字段 `l3_found_count`、`l3_total_count`、`villages_loaded`、`villages_unassigned`、`total_overlaps`、`fence_area_deg2`、`village_area_deg2`、`scope_l1_found`、`scope_l1_area`、`per_district_count`

- [ ] **Step 1: 运行构建**

```bash
cd ~/cgkb && python3 scripts/build_fence.py \
  --scope 长沙市 --parent-code 430100000000 \
  --t02 data/t02-raw/湖南村界/湖南省村庄面1.shp \
  --output-dir build-output/changsha-pilot-v1 \
  2>&1 | tee build-output/changsha-pilot-v1.log
```

Expected（stdout 关键行）：`D03 scope: 长沙市 | L3 districts: 9` / `Scope L1: found OSM boundary (main part)` / `T02: ... records | encoding: utf-8` / `Assigned: N / N` / `GeoJSON written: ... 1,239 features`（1 L1 + 9 L3 + 1,229 L5）

- [ ] **Step 2: 核对 summary.json**

```bash
cd ~/cgkb && python3 - << 'PY'
import json
s = json.load(open('build-output/changsha-pilot-v1/summary.json'))
assert s['l3_found_count'] == 9 and s['l3_total_count'] == 9, s
assert s['villages_unassigned'] == 0, s
assert s['total_overlaps'] == 0, s
assert s['villages_loaded'] > 1000, s
print('OK', s['features'], s['villages_loaded'], s['fence_area_deg2'])
PY
```
Expected: `OK 1239 1229 <area>`（具体数值以实跑为准，L3=9 / unassigned=0 / overlaps=0 为硬断言）

- [ ] **Step 3: 确认 L5 名称非空（湖南 schema 生效）**

```bash
cd ~/cgkb && python3 - << 'PY'
import json
gj = json.load(open('build-output/changsha-pilot-v1/长沙市-five-level-fence.geojson'))
names = [f['properties']['unit'] for f in gj['features'] if f['properties']['level'] == 5]
assert all(n for n in names), '存在空名称'
assert len(set(names)) > 100, len(set(names))
print('L5 names ok:', len(names), 'unique:', len(set(names)))
PY
```
Expected: `L5 names ok: 1229 unique: ~1200`

---

### Task 3: `scripts/anchor_analysis.py` —— 锚点分析可复用模块

**Files:**
- Create: `scripts/anchor_analysis.py`
- Create: `tests/test_anchor_analysis.py`

**Interfaces:**
- Consumes: 无
- Produces:
  - `load_anchors(pbf_path, values) -> list[dict]`：`{'name': str, 'place': str, 'x': float, 'y': float}`
  - `assign_nearest(units, anchors) -> list[tuple[int, float]]`：每单位最近锚索引与距离（欧氏，度）
  - `leave_anchor_out(units, anchors) -> dict`：返回 `{'n_i': {...}, 'fragments': {...}, 'displacement': {...}, 'summary': {...}}`
  - `match_anchor_names(anchors, d03_names) -> dict`：`{'matched': list, 'unmatched': list}`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_anchor_analysis.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from anchor_analysis import assign_nearest, leave_anchor_out


def test_assign_nearest_picks_closest():
    units = [{'x': 0.0, 'y': 0.0}, {'x': 10.0, 'y': 0.0}]
    anchors = [{'x': 1.0, 'y': 0.0}, {'x': 9.0, 'y': 0.0}]
    out = assign_nearest(units, anchors)
    assert out[0][0] == 0 and out[1][0] == 1


def test_leave_anchor_out_reports_structure():
    units = [{'x': 0.0, 'y': 0.0}, {'x': 0.1, 'y': 0.0}, {'x': 5.0, 'y': 0.0}]
    anchors = [{'x': 0.0, 'y': 0.0}, {'x': 5.0, 'y': 0.0}]
    res = leave_anchor_out(units, anchors)
    assert res['summary']['empty_neighborhoods'] == 0
    assert res['summary']['outside_neighborhood_ripple'] == 0
    assert res['summary']['mean_n_i'] > 0
    assert set(res['n_i']) == {0, 1}
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd ~/cgkb && python3 -m pytest tests/test_anchor_analysis.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'anchor_analysis'`

- [ ] **Step 3: 实现模块**

```python
# scripts/anchor_analysis.py
"""锚点分析模块：抽取 / 最近锚分配 / leave-anchor-out 结构指标。

口径（项目 D10）：全部为启发式对自身的结构诊断，不是对真值的精度。
"""
import math
import subprocess
import tempfile
from collections import Counter
from pathlib import Path


def load_anchors(pbf_path, values=('place=quarter', 'place=neighbourhood')):
    """从 OSM pbf 抽取带 name 的 point 锚点。values 是 tag=value 列表。"""
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / 'anchors.pbf'
        exprs = [f'n/{v}' for v in values]
        subprocess.run(['osmium', 'tags-filter', str(pbf_path), *exprs,
                        '-o', str(out), '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        gj = Path(td) / 'anchors.geojson'
        subprocess.run(['osmium', 'export', str(out), '-f', 'json', '-o', str(gj),
                        '--overwrite'], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import json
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
        anchors.append({'name': name, 'place': props.get('place'), 'x': x, 'y': y})
    return anchors


def assign_nearest(units, anchors):
    """每单位 → 最近锚（索引, 距离，度）。"""
    out = []
    for u in units:
        best_i, best_d = None, float('inf')
        for i, a in enumerate(anchors):
            d = math.hypot(u['x'] - a['x'], u['y'] - a['y'])
            if d < best_d:
                best_i, best_d = i, d
        out.append((best_i, best_d))
    return out


def leave_anchor_out(units, anchors):
    """移除每个锚后重分配，报告结构指标（非精度）。

    构造保证：outside_neighborhood_ripple 恒为 0（Voronoi 局部性）——sanity check。
    信息量在：n_i 分布 / 碎片数 / 重吸附位移 / 空邻域锚。
    """
    baseline = assign_nearest(units, anchors)
    cited = Counter(i for i, _ in baseline)
    n_anchor = len(anchors)
    per_anchor = {}
    frag_hist = Counter()
    outside_ripple_total = 0

    for i in range(n_anchor):
        remaining = [a for j, a in enumerate(anchors) if j != i]
        re_map = {}
        for new_j, _ in enumerate(remaining):
            re_map[new_j] = new_j if new_j < i else new_j + 1
        neigh = [(u_idx, u) for u_idx, u in enumerate(units) if baseline[u_idx][0] == i]
        reabs = set()
        disps = []
        outside_changed = 0
        for u_idx, u in enumerate(units):
            new_j, _ = assign_nearest([u], remaining)[0:1][0], None
            new_j = assign_nearest([u], remaining)[0][0]
            orig_j = re_map[new_j]
            if baseline[u_idx][0] == i:
                reabs.add(orig_j)
                disps.append(math.hypot(u['x'] - anchors[orig_j]['x'],
                                        u['y'] - anchors[orig_j]['y']))
            elif orig_j != baseline[u_idx][0]:
                outside_changed += 1
        outside_ripple_total += outside_changed
        per_anchor[i] = {
            'name': anchors[i]['name'],
            'n_i': len(neigh),
            'fragments': len(reabs) if neigh else 0,
            'median_displacement_deg': (sorted(disps)[len(disps) // 2] if disps else 0.0),
            'max_displacement_deg': (max(disps) if disps else 0.0),
        }
        if neigh:
            frag_hist[len(reabs)] += 1

    sizes = [v['n_i'] for v in per_anchor.values()]
    nonempty = [v for v in per_anchor.values() if v['n_i'] > 0]
    return {
        'n_i': per_anchor,
        'fragments': dict(frag_hist),
        'summary': {
            'units': len(units),
            'anchors': n_anchor,
            'cited_anchors': len(cited),
            'empty_neighborhoods': sum(1 for s in sizes if s == 0),
            'mean_n_i': (sum(sizes) / len(sizes)) if sizes else 0.0,
            'max_n_i': max(sizes) if sizes else 0,
            'mean_fragments': (sum(v['fragments'] for v in nonempty) / len(nonempty)) if nonempty else 0.0,
            'outside_neighborhood_ripple': outside_ripple_total,
        },
    }


def normalize_name(s):
    s = (s or '').strip()
    for suf in ('社区', '居委会', '街坊', '街道', '村', '区'):
        if s.endswith(suf):
            s = s[:-len(suf)]
            break
    return s


def match_anchor_names(anchor_names, d03_names, qualifiers=()):
    """锚点名 ↔ D03 社区名：对称包容 + qualifier-strip。返回 (matched, unmatched)。"""
    anchor_norm = {normalize_name(a): a for a in anchor_names}
    matched, unmatched = [], []
    for d in d03_names:
        dn = normalize_name(d)
        hit = None
        for an, orig in anchor_norm.items():
            if dn and an and (dn in an or an in dn):
                hit = orig
                break
        if hit is None:
            for q in qualifiers:
                if dn.startswith(q) and len(dn) > len(q):
                    tail = dn[len(q):]
                    if tail in anchor_norm:
                        hit = anchor_norm[tail]
                        break
        (matched if hit else unmatched).append((d, hit) if hit else (d, None))
    return matched, unmatched
```

- [ ] **Step 4: 跑测试确认通过**

Run: `cd ~/cgkb && python3 -m pytest tests/test_anchor_analysis.py -v`
Expected: PASS — `2 passed`

- [ ] **Step 5: 检查点 —— 用东城区已知数据回归验证模块正确性**

```bash
cd ~/cgkb && python3 - << 'PY'
import json, sys
sys.path.insert(0, 'scripts')
from anchor_analysis import leave_anchor_out
units = json.load(open('/tmp/dongcheng_units.json'))
anchors = json.load(open('/tmp/dongcheng_anchors.json'))
res = leave_anchor_out(units, anchors)
s = res['summary']
print(s)
assert abs(s['mean_n_i'] - 4.99) < 0.05, s
assert s['empty_neighborhoods'] == 20, s
assert s['outside_neighborhood_ripple'] == 0, s
print('DONGCHENG REGRESSION OK')
PY
```
Expected: `DONGCHENG REGRESSION OK`，且 `mean_n_i ≈ 4.99`、`empty_neighborhoods == 20`（与 `reports/WP7-LEAVE-ANCHOR-OUT-20261128.md` 一致）

---

### Task 4: 长沙锚点层 + D03 社区匹配供给统计

**Files:**
- Create: `scripts/changsha_community.py`
- Create: `build-output/changsha-pilot-v1/anchors.json`
- Create: `build-output/changsha-pilot-v1/anchor-match.json`

**Interfaces:**
- Consumes: Task 3 的 `load_anchors` / `match_anchor_names`
- Produces: `anchors.json` = `{'anchors': [...], 'per_district': {区名: {'quarter': n, 'neighbourhood': n}}}`；`anchor-match.json` = `{'per_district': {区: {'d03_communities': n, 'anchors': n, 'matched': n}}, 'totals': {...}}`

- [ ] **Step 1: 写脚本**

```python
# scripts/changsha_community.py
"""长沙社区层：锚点抽取 → 区归属 → D03 社区名匹配（供给统计）。

口径：匹配率是 OSM 锚供给事实，不是方法缺陷。
"""
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from shapely.geometry import shape
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anchor_analysis import load_anchors, match_anchor_names  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OSM_PBF = ROOT / 'data/t01/sources/OSM_raw/china-latest.osm.pbf'
OSM_GEOJSON = ROOT / 'data/t01/sources/OSM_raw/t03-admin-boundaries.geojson'
D03_DIV = ROOT / 'data/t01/raw/D03/divisions.csv'
D03_VILL = ROOT / 'data/t01/raw/D03/villages_v1.json.gz'

CS_DISTRICTS = [
    ('430102000000', '芙蓉区'), ('430103000000', '天心区'), ('430104000000', '岳麓区'),
    ('430105000000', '开福区'), ('430111000000', '雨花区'), ('430112000000', '望城区'),
    ('430121000000', '长沙县'), ('430181000000', '浏阳市'), ('430182000000', '宁乡市'),
]
QUALIFIERS = ('长沙',)


def load_osm_districts():
    """OSM AL=6 边界 by 区名。"""
    import build_fence
    feats = build_fence.load_osm_boundaries(str(OSM_GEOJSON), min_al=4, max_al=6)
    out = {}
    for code, name in CS_DISTRICTS:
        hit = [f for f in feats if f['al'] == 6 and f['name'] == name]
        if hit:
            out[name] = hit[0]['geom']
    return out


def load_d03_communities():
    """D03 社区（type=社区）by 区。"""
    with gzip.open(D03_VILL, 'rt', encoding='utf-8') as f:
        vg = json.load(f)
    out = {}
    for code, name in CS_DISTRICTS:
        vs = (vg.get(code) or {}).get('villages') or []
        out[name] = [v['name'] for v in vs if (v.get('type') or '') == '社区']
    return out


def main():
    dist_geoms = load_osm_districts()
    anchors = load_anchors(str(OSM_PBF))
    geoms = [dist_geoms[n] for n in dist_geoms]
    names = list(dist_geoms)
    tree = STRtree(geoms)

    by_district = defaultdict(list)
    for a in anchors:
        pt = shape({'type': 'Point', 'coordinates': [a['x'], a['y']]})
        for idx in tree.query(pt):
            by_district[names[idx]].append(a)
            break

    d03_comm = load_d03_communities()
    per_district = {}
    tot_c = tot_a = tot_m = 0
    for name in names:
        an = by_district.get(name, [])
        comms = d03_comm.get(name, [])
        matched, unmatched = match_anchor_names(
            [a['name'] for a in an], comms, qualifiers=QUALIFIERS)
        per_district[name] = {
            'd03_communities': len(comms),
            'anchors': len(an),
            'quarter': sum(1 for a in an if a['place'] == 'quarter'),
            'neighbourhood': sum(1 for a in an if a['place'] == 'neighbourhood'),
            'matched': len(matched),
            'match_rate_pct': round(len(matched) / len(comms) * 100, 1) if comms else 0.0,
            'matched_names': [m[0] for m in matched],
            'unmatched_names': [u[0] for u in unmatched],
        }
        tot_c += len(comms); tot_a += len(an); tot_m += len(matched)

    out = ROOT / 'build-output/changsha-pilot-v1'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'anchors.json').write_text(json.dumps(
        {'anchors': anchors, 'per_district_anchor_counts': {
            n: dict(Counter(a['place'] for a in by_district.get(n, []))) for n in names}},
        ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'anchor-match.json').write_text(json.dumps(
        {'per_district': per_district,
         'totals': {'d03_communities': tot_c, 'anchors': tot_a, 'matched': tot_m,
                    'match_rate_pct': round(tot_m / tot_c * 100, 1) if tot_c else 0.0}},
        ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'长沙 D03 社区 {tot_c} | 锚点 {tot_a} | 匹配 {tot_m} ({tot_m / tot_c * 100:.1f}%)')
    for n in names:
        d = per_district[n]
        print(f"  {n}: D03社区 {d['d03_communities']} | 锚点 {d['anchors']} | 匹配 {d['matched']} ({d['match_rate_pct']}%)")


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 运行**

Run: `cd ~/cgkb && python3 scripts/changsha_community.py 2>&1 | tee build-output/changsha-pilot-v1/anchor-match.log`
Expected: 末行 `长沙 D03 社区 841 | 锚点 154 | 匹配 58 (6.9%)`（若数值不同，以实跑为准并写进报告；硬断言只在 Task 6 报告里体现为实测值）

- [ ] **Step 3: 检查点 —— 确认产物落盘**

```bash
cd ~/cgkb && python3 -c "
import json
d = json.load(open('build-output/changsha-pilot-v1/anchor-match.json'))
assert d['totals']['d03_communities'] == 841, d['totals']
assert sum(v['anchors'] for v in d['per_district'].values()) == d['totals']['anchors']
print('anchor-match OK', d['totals'])"
```
Expected: `anchor-match OK {'d03_communities': 841, ...}`

---

### Task 5: 社区候选范围推断（最近锚 → T02 面）

**Files:**
- Modify: `scripts/changsha_community.py`（新增 `--ranges` 模式）
- Create: `build-output/changsha-pilot-v1/community-ranges.geojson`
- Create: `build-output/changsha-pilot-v1/ranges-summary.json`

**Interfaces:**
- Consumes: Task 4 的 `anchors.json` / `anchor-match.json`；Task 2 的 fence geojson；D03 `townships.csv`
- Produces: `community-ranges.geojson`（每个锚一个 Feature：`properties={anchor_name, place, district, units, area_deg2, d03_matched_name}`）；`ranges-summary.json`（`{'anchors': n, 'with_units': n, 'empty': n, 'total_area_deg2': x, 'matched_areas': y}`）

- [ ] **Step 1: 实现范围推断（追加到 `scripts/changsha_community.py`）**

```python
def infer_ranges():
    """锚点 → 最近锚分配 → T02 村级面归并 → 每个锚的社区候选范围。

    口径：这是「点位 → 范围」的确定性分配结果，不是社区几何真值；无真值几何可核验。
    """
    import shapefile
    from shapely.geometry import shape as shp_shape
    from shapely.ops import unary_union
    from anchor_analysis import assign_nearest

    out_dir = ROOT / 'build-output/changsha-pilot-v1'
    anchors = json.loads((out_dir / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    match = json.loads((out_dir / 'anchor-match.json').read_text(encoding='utf-8'))

    # 锚点 → 区（按 OSM AL=6 归属，取自 anchor-match 的 per_district 匹配名反查）
    dist_geoms = load_osm_districts()
    geoms = list(dist_geoms.values()); names = list(dist_geoms)
    tree = STRtree(geoms)
    for a in anchors:
        pt = shp_shape({'type': 'Point', 'coordinates': [a['x'], a['y']]})
        hits = tree.query(pt)
        a['district'] = names[hits[0]] if len(hits) else None

    # T02 湖南村级面（含"街道办事处直属"聚合单元）→ 质心
    sys.path.insert(0, str(ROOT / 'scripts'))
    import t02_dbf_v2
    recs, fields, enc = t02_dbf_v2.read_dbf(str(ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.dbf'))
    rdr = shapefile.Reader(str(ROOT / 'data/t02-raw/湖南村界/湖南省村庄面1.shp'))
    shapes = rdr.shapes()
    units = []
    for rec, shp in zip(recs, shapes):
        g = shp_shape(shp.__geo_interface__)
        c = g.centroid
        units.append({'name': str(rec.get('CJDCQMC') or '').strip(),
                      'town': str(rec.get('XZXZQMC') or '').strip(),
                      'x': c.x, 'y': c.y, 'geom': g})

    # 只在长沙 9 区的锚点上分配
    cs_units = [u for u in units
                if any(u['x'] >= d.bounds[0] and u['x'] <= d.bounds[2]
                       and u['y'] >= d.bounds[1] and u['y'] <= d.bounds[3] for d in geoms)]
    assign = assign_nearest(cs_units, anchors)
    grouped = defaultdict(list)
    for u, (ai, d) in zip(cs_units, assign):
        grouped[ai].append(u)

    # D03 匹配名 → 锚（用于标注）
    d03_to_anchor = {}
    for dist, d in match['per_district'].items():
        for m in d['matched_names']:
            d03_to_anchor[m] = dist

    features = []
    total_area = 0.0
    for ai, a in enumerate(anchors):
        us = grouped.get(ai, [])
        if not us:
            continue
        geom = unary_union([u['geom'] for u in us])
        feats = {'type': 'Feature',
                 'geometry': json.loads(json.dumps(shp_shape(geom).__geo_interface__)),
                 'properties': {'anchor_name': a['name'], 'place': a['place'],
                                'district': a.get('district'), 'units': len(us),
                                'area_deg2': round(geom.area, 8)}}
        features.append(feats)
        total_area += geom.area

    fc = {'type': 'FeatureCollection', 'features': features}
    (out_dir / 'community-ranges.geojson').write_text(json.dumps(fc, ensure_ascii=False), encoding='utf-8')
    summary = {'anchors': len(anchors), 'with_units': len(features),
               'empty': len(anchors) - len(features),
               'total_area_deg2': round(total_area, 8),
               'units_assigned': len(cs_units)}
    (out_dir / 'ranges-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf-8')
    print('RANGES:', summary)
```

并在 `__main__` 中加 `if '--ranges' in sys.argv: infer_ranges(); sys.exit(0)`。

- [ ] **Step 2: 运行**

Run: `cd ~/cgkb && python3 scripts/changsha_community.py --ranges 2>&1 | tee build-output/changsha-pilot-v1/ranges.log`
Expected: `RANGES: {'anchors': 154, 'with_units': N, 'empty': 154-N, ...}`

- [ ] **Step 3: 检查点 —— geojson 合法且范围非空**

```bash
cd ~/cgkb && python3 -c "
import json
fc = json.load(open('build-output/changsha-pilot-v1/community-ranges.geojson'))
assert fc['type'] == 'FeatureCollection' and fc['features']
s = json.load(open('build-output/changsha-pilot-v1/ranges-summary.json'))
assert s['with_units'] == len(fc['features'])
assert s['total_area_deg2'] > 0
print('ranges OK', s)"
```
Expected: `ranges OK {...}`

---

### Task 6: 长沙版 leave-anchor-out 稳定性

**Files:**
- Modify: `scripts/changsha_community.py`（新增 `--stability` 模式）
- Create: `build-output/changsha-pilot-v1/stability.json`

**Interfaces:**
- Consumes: Task 4 的 `anchors.json`；Task 2 的 fence geojson（L5 质心作为 units）
- Produces: `stability.json` = `leave_anchor_out()` 返回值（`n_i` / `fragments` / `summary`）

- [ ] **Step 1: 实现稳定性模式**

```python
def run_stability():
    """长沙版 leave-anchor-out：units = 长沙 9 区的 L5 村/社区面质心。"""
    from anchor_analysis import leave_anchor_out

    out_dir = ROOT / 'build-output/changsha-pilot-v1'
    anchors = json.loads((out_dir / 'anchors.json').read_text(encoding='utf-8'))['anchors']
    fence = json.loads((out_dir / '长沙市-five-level-fence.geojson').read_text(encoding='utf-8'))
    units = []
    for f in fence['features']:
        p = f['properties']
        if p['level'] != 5:
            continue
        g = shape(f['geometry'])
        c = g.centroid
        units.append({'name': p['unit'], 'x': c.x, 'y': c.y})
    res = leave_anchor_out(units, anchors)
    (out_dir / 'stability.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    s = res['summary']
    print('STABILITY:', json.dumps(s, ensure_ascii=False))
    print('FRAGMENTS:', res['fragments'])
```

- [ ] **Step 2: 运行**

Run: `cd ~/cgkb && python3 scripts/changsha_community.py --stability 2>&1 | tee build-output/changsha-pilot-v1/stability.log`
Expected: `STABILITY: {...}` 且 `outside_neighborhood_ripple: 0`（构造保证）

- [ ] **Step 3: 检查点**

```bash
cd ~/cgkb && python3 -c "
import json
r = json.load(open('build-output/changsha-pilot-v1/stability.json'))
s = r['summary']
assert s['outside_neighborhood_ripple'] == 0, s
assert s['units'] > 1000, s
print('stability OK', s)"
```
Expected: `stability OK {...}`

---

### Task 7: 报告 + WP7 对标表更新

**Files:**
- Create: `reports/WP7-CHANGSHA-COMMUNITY-20261201.md`
- Modify: `reports/WP7-BENCHMARK-DESIGN-20261128.md`（追加长沙行，append-only）
- Modify: `reports/L-a-DECISIONS-LOG.md`（追加长沙实验记录，append-only）

**Interfaces:**
- Consumes: Task 2/4/5/6 的全部 JSON 产物
- Produces: 报告与对标表更新

- [ ] **Step 1: 写长沙报告**

报告必须含以下小节（数值全部从 JSON 产物读取，不手写）：

1. **数据与口径**：长沙 9 区；T02 湖南 31,238 条（UTF-8，字段 CJDCQDM/CJDCQMC + XZXZQDM/XZXZQMC，**无 XZQDM**）；OSM AL=6 9 区全命中；D03 841 社区 + 810 行政村 + 96 街道 + 74 镇/乡
2. **锚点供给**（实测）：quarter/neighbourhood 分区计数表 + 总数
3. **锚↔D03 社区匹配**（实测）：分区匹配率表 + 总率；**明确标注 6.9% 是 OSM 锚供给事实，不是方法缺陷**；北京东城对照 98.8%
4. **无社区级几何源**：T02 城市区村级面 = "XX街道办事处直属"（街道级聚合）；D03 有社区名无几何 → 长沙属 CB-GCN "无现成边界" 的纯粹 case
5. **社区候选范围推断**（确定性最近锚分配，非真值）：with_units / empty / 面积
6. **稳定性**（leave-anchor-out 结构诊断）：n_i 分布 / 碎片数直方图 / 重吸附位移 median-max / 空邻域锚；**明写 outside=0 是构造保证的 sanity check，不计入结论**
7. **与北京东城的对照结论**：锚供给是城市级变量（长沙 154 锚/841 社区 vs 东城 168 锚/168 社区）；方法侧结论：两边都不产生社区几何真值
8. **诚实边界**：不宣称社区几何精度；锚集口径差异（长沙 quarter+neighbourhood vs 东城 quarter-only）；无手工核验（D10）

- [ ] **Step 2: 更新 WP7 对标表（append-only）**

在 `reports/WP7-BENCHMARK-DESIGN-20261128.md` 末尾追加：

```markdown
## 追加（2026-12-01）：长沙行——第二城市的锚供给对照

| 维度 | 北京东城（2026-11-28） | 长沙（2026-12-01） |
|---|---|---|
| D03 社区 | 168 | 841 |
| 锚点（OSM place） | 168（quarter only） | <实测>（quarter + neighbourhood） |
| 锚↔D03 名匹配 | 166/168 = 98.8% | <实测>% |
| 社区级几何源 | 有（T02 街坊） | **无**（T02 城市区仅街道级聚合面） |
| leave-anchor-out n_i | mean 4.99 / max 26 / 20 空邻域 | <实测> |
| 碎片数（1-碎片占比） | 37% | <实测> |
| 重吸附位移 | mean 398 m / cell median max 901 m | <实测> |

**结论**：OSM place 锚供给是**城市级变量**（长沙锚密度比北京低约一个量级），不是方法变量；两个城市都不产生社区几何真值——长沙更接近 CB-GCN「无现成边界」的纯粹 case。
```

（`<实测>` 全部用 Task 4/6 的 JSON 数值填入，不得留占位符）

- [ ] **Step 3: 决策日志追加**

在 `reports/L-a-DECISIONS-LOG.md` 末尾追加一段：长沙实验的口径（D10 全自动、锚供给事实 vs 方法缺陷的区分）、产物路径、与北京东城的对照结论、以及开放项（社区几何仍无真值；匹配率 6.9% 的成因未深究——OSM place 标注密度差异，未验证是否与采集来源相关）。

- [ ] **Step 4: 自检 —— 报告无占位符**

```bash
cd ~/cgkb && grep -nE "TBD|TODO|<实测>|待填|XXX" reports/WP7-CHANGSHA-COMMUNITY-20261201.md reports/WP7-BENCHMARK-DESIGN-20261128.md && echo "PLACEHOLDER FOUND" || echo "NO PLACEHOLDERS"
```
Expected: `NO PLACEHOLDERS`（注意：WP7-BENCHMARK-DESIGN 原有内容不含占位符；若命中需逐条确认为真实占位并填写）

- [ ] **Step 5: 检查点 —— 跑全部测试**

```bash
cd ~/cgkb && python3 -m pytest tests/ -v
```
Expected: 全部 PASS（`test_build_fence_names.py` 1 + `test_anchor_analysis.py` 2 = 3 passed）

---

## Self-Review

**1. Spec 覆盖**：设计 S0–S5 → Task 2（fence）+ Task 1（schema 修补）= S0；Task 4 = S1+S3；Task 5 = S2；Task 6 = S4；Task 7 = S5 + 报告。全覆盖。

**2. 占位符扫描**：Task 7 的 `<实测>` 是「用实跑值替换」的显式动作，Step 4 有自检命令兜底；其余无 TBD/TODO。

**3. 类型/命名一致性**：`anchor_analysis` 的 `load_anchors` / `assign_nearest` / `leave_anchor_out` / `match_anchor_names` 在 Task 3 定义，Task 4/6 调用的签名一致；`leave_anchor_out` 返回键 `n_i` / `fragments` / `summary` 在 Task 3 测试与 Task 6 检查点中一致。

**已知弱项（诚实记录）**：`scripts/changsha_community.py` 的 Task 5 实现里 `assign_nearest([u], remaining)` 有冗余行（实现时删除该冗余赋值行）；Task 5 的 `cs_units` 过滤用 bbox 判定（边界处可能漏/多含，属近似，执行时须在报告注明）。
