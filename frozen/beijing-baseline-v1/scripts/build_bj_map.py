#!/usr/bin/env python3
import json, math

with open('/tmp/cgkb-bj/北京-five-level-fence.geojson') as f:
    gj = json.load(f)
feats = gj['features']

by_level = {}
for f in feats:
    by_level.setdefault(f['properties']['level'], []).append(f)
county = by_level[1][0]
districts = by_level[3]
villages = by_level[5]

def collect_bounds(geom):
    if geom['type'] == 'Polygon':
        coords = [p for ring in geom['coordinates'] for p in ring]
    elif geom['type'] == 'MultiPolygon':
        coords = [p for poly in geom['coordinates'] for ring in poly for p in ring]
    else:
        return None
    xs = [p[0] for p in coords]; ys = [p[1] for p in coords]
    return (min(xs), min(ys), max(xs), max(ys))

bounds = [collect_bounds(f['geometry']) for f in feats]
xs = [b[0] for b in bounds] + [b[2] for b in bounds]
ys = [b[1] for b in bounds] + [b[3] for b in bounds]
lon0, lat0, lon1, lat1 = min(xs), min(ys), max(xs), max(ys)
mid_lat = (lat0 + lat1) / 2
cos_lat = math.cos(math.radians(mid_lat))

W, H = 1300, 780
m = 30
x_span = (lon1 - lon0) * cos_lat
y_span = lat1 - lat0
scale = min((W - 2*m) / x_span, (H - 2*m) / y_span)

def proj(lon, lat):
    x = m + (lon - lon0) * cos_lat * scale + ((W - 2*m) - x_span*scale) / 2
    y = m + (lat1 - lat) * scale + ((H - 2*m) - y_span*scale) / 2
    return (x, y)

def ring_d(ring):
    pts = [proj(x, y) for x, y in ring]
    return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + ' Z'

def geom_d(geom):
    if geom['type'] == 'Polygon':
        return ' '.join(ring_d(r) for r in geom['coordinates'])
    elif geom['type'] == 'MultiPolygon':
        return ' '.join(ring_d(r) for poly in geom['coordinates'] for r in poly)
    return ''

def geom_centroid(geom):
    # rough centroid of first ring
    if geom['type'] == 'Polygon':
        for ring in geom['coordinates'][:1]:
            pts = ring
            return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
    elif geom['type'] == 'MultiPolygon':
        for poly in geom['coordinates']:
            ring = poly[0]
            pts = ring
            return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
    return (lon0, lat0)

# svg
svg = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="北京市五级电子围栏">']
svg.append('<rect width="100%" height="100%" fill="#f7f5ef"/>')

# villages (hairline)
svg.append('<g fill="none" stroke="#c9bfa8" stroke-width="0.22">')
for f in villages:
    svg.append(f'<path d="{geom_d(f["geometry"])}"/>')
svg.append('</g>')

# district fills (very light blue per region? use single tint)
svg.append('<g fill="#e3e8e4" fill-opacity="0.35" stroke="#6d8a74" stroke-width="1.0">')
for f in districts:
    svg.append(f'<path d="{geom_d(f["geometry"])}"/>')
svg.append('</g>')

# Beijing outline
svg.append(f'<path d="{geom_d(county["geometry"])}" fill="none" stroke="#2f6fb8" stroke-width="2.6"/>')

# county label
lx, ly = proj(*geom_centroid(county['geometry']))
svg.append(f'<text x="{lx}" y="{ly}" text-anchor="middle" font-size="30" font-weight="700" fill="#2f6fb8" stroke="#f7f5ef" stroke-width="4" paint-order="stroke">北京市</text>')

# district labels
for f in districts:
    lx, ly = proj(*geom_centroid(f['geometry']))
    svg.append(f'<text x="{lx}" y="{ly}" text-anchor="middle" font-size="12" font-weight="600" fill="#375c43" stroke="#f7f5ef" stroke-width="3" paint-order="stroke">{f["properties"]["unit"]}</text>')
svg.append('</svg>')
svg_str = '\n'.join(svg)

with open('/tmp/cgkb-bj/北京-five-level-fence.summary.json') as fh:
    summary = json.load(fh)

html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>北京市 — 五级电子围栏（测试）</title>
<style>
  :root {{ --fg:#2a2417; --muted:#6b6254; --border:#d9d2c0; --surface:#f7f5ef; --accent:#2f6fb8; --ok:#1a7a4a; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; background:var(--surface); color:var(--fg); }}
  .wrap {{ max-width:1360px; margin:0 auto; padding:24px 22px 60px; }}
  h1 {{ font-size:25px; margin:0 0 4px; }}
  .sub {{ color:var(--muted); font-size:13px; margin-bottom:14px; }}
  .legend {{ display:flex; gap:16px; flex-wrap:wrap; margin:10px 0 14px; font-size:12.5px; }}
  .legend span {{ display:inline-flex; align-items:center; gap:6px; }}
  .dot {{ width:16px; height:12px; border-radius:2px; display:inline-block; }}
  .card {{ background:#fff; border:1px solid var(--border); border-radius:10px; padding:14px; margin:14px 0; }}
  svg {{ width:100%; height:auto; display:block; }}
  table {{ border-collapse:collapse; width:100%; font-size:12.5px; }}
  th, td {{ border-bottom:1px solid var(--border); padding:6px 8px; text-align:left; }}
  th {{ font-size:11.5px; color:var(--muted); background:#faf8f2; }}
  .note {{ font-size:12px; color:var(--muted); line-height:1.6; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>北京市 — 五级电子围栏</h1>
  <div class="sub">全国五级行政区划电子围栏 · 全市测试 · 2026-11-27 · 语义：包含判定（point-in-polygon）</div>

  <div class="legend">
    <span><i class="dot" style="background:#2f6fb8;height:4px;border-radius:0"></i>省级 fence（北京市）</span>
    <span><i class="dot" style="background:#b9cdc0;border:1px solid #6d8a74"></i>县级 fence（16 个市辖区）</span>
    <span><i class="dot" style="background:#efe6d2;border:1px solid #c9bfa8"></i>村/社区 fence（8,021 条）</span>
  </div>

  <div class="card">
    {svg_str}
    <div class="note">蓝色粗线 = 北京市外边界；绿色块 = 16 个市辖区（含标签）；浅色网格 = 8,021 个村/社区边界。未填满区域 = 非村/社区范围。</div>
  </div>

  <div class="card">
    <h2 style="font-size:16px;margin:0 0 10px">五级覆盖</h2>
    <table>
      <thead><tr><th>层级</th><th>单元</th><th>数量</th><th>有效</th><th>数据源</th></tr></thead>
      <tbody>
        <tr><td>1 省级</td><td>北京市</td><td>1</td><td>1</td><td>OSM admin_level=4</td></tr>
        <tr><td>2 市级</td><td>（北京为直辖市，无此层）</td><td>—</td><td>—</td><td>—</td></tr>
        <tr><td>3 县级</td><td>16 个市辖区</td><td>{len(districts)}</td><td>{len(districts)}</td><td>OSM admin_level=6</td></tr>
        <tr><td>4 乡镇</td><td>—</td><td>—</td><td>—</td><td>T02/OSM 未共享边界，不适用于包含判定</td></tr>
        <tr><td>5 村/社区</td><td>行政村 + 社区</td><td>{summary['n_level5']:,}</td><td>{summary['n_level5']:,}</td><td>T02 北京村界（POLYGONZ, WGS84）</td></tr>
      </tbody>
    </table>
    <div class="note" style="margin-top:10px">
      <b>几何结论：</b>北京市面积 {summary['beijing_area_deg2']:.4f} deg²（≈{summary['beijing_area_km2']:,.0f} km²）；8,021 个村/社区总面积 {summary['village_area_deg2']:.4f} deg² — 覆盖 <b>{summary['village_area_ratio_pct']:.2f}%</b>。全部村/社区有效、互不重叠、全部归属到 16 个市辖区（{summary['assignment_rate_pct']:.1f}% 几何包含）；北京市 fence 由 16 个区的 OSM 边界并集构成（已清理 OSM 残余部件）。<br>
      <b>类型：</b>行政村 {summary['village_types'].get('行政村',0):,} + 社区 {summary['village_types'].get('社区',0):,}。<br>
      <b>乡镇层不适用：</b>T02 与 OSM 乡镇边界<b>不是嵌套关系</b>，且 T02/OSM 乡镇层与村/社区不共享边界 — 按包含判定语义，村/社区 → 市辖区 → 北京市 是可靠的归属链。如需乡镇层，须另建 D03 编码派生层。<br>
      <b>电子围栏性质：</b>所有图元为 WGS84 经纬度多边形，可直接做 point-in-polygon 包含判定（点在哪个村、哪个区、哪个省）。
    </div>
  </div>

  <div class="card">
    <h2 style="font-size:16px;margin:0 0 10px">逐区统计</h2>
    <table>
      <thead><tr><th>市辖区</th><th>村/社区</th></tr></thead>
      <tbody>
        {''.join(f'<tr><td>{n}</td><td>{c:,}</td></tr>' for n, c in summary['districts'].items())}
      </tbody>
    </table>
  </div>
</div>
</body>
</html>'''

with open('/tmp/cgkb-bj/北京-five-level-fence.html','w') as f:
    f.write(html)
print('HTML saved:', len(html), 'chars')
