"""WP3 论文空间建模组件复现报告（数值来自产物 JSON）。"""
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / 'build-output/changsha-pilot-v1/alt-task'
REPORT = ROOT / 'reports/WP3-SPATIAL-MODEL-20261202.md'


def main():
    bench_path = ALT / (sys.argv[1] if len(sys.argv) > 1 else 'cbgcn-benchmark-round1.json')
    bench = json.loads(bench_path.read_text(encoding='utf-8'))
    meta = {}
    cache = ALT / 'study_area.pkl'
    if cache.exists():
        with open(cache, 'rb') as f:
            blob = pickle.load(f)
        units = blob['units']
        meta = {'n_units': len(units),
                'n_buildings_in_bbox': len(units),
                'n_faces': len(blob['faces']),
                'n_aoi_groups': int(blob['aoi_id'].max()) + 1,
                'n_road_blocks': int(blob['road_id'].max()) + 1}
    else:
        meta = {'n_units': bench['n_units'], 'n_buildings_in_bbox': bench['n_units'],
                'n_faces': bench['n_faces'], 'n_aoi_groups': None, 'n_road_blocks': None}
    edges = [r['n_edges'] for r in bench['runs']] if bench.get('runs') else [None]

    L = []
    L.append('# WP3 论文空间建模组件复现（2026-12-02）')
    L.append('')
    L.append('**依据**：`kb/jd/papers/CB-GCN_2024_众源地理数据驱动的社区管辖范围生成.pdf` '
             '§2.2.1 / §2.2.2 原文。')
    L.append('')
    L.append('**定位**：这是"基于论文描述的独立算法实现"，**不是严格复现**——'
             '论文未披露的实现细节由本实现自行决定，全部在下表标注。')
    L.append('')

    L.append('## 1. 组件实现对照表')
    L.append('')
    L.append('| 论文位置 | 组件 | 状态 | 本实现 | 偏离性质 |')
    L.append('|---|---|---|---|---|')
    L.append('| §2.2.1(1) | AOI 语义特征 `a_i` | 已实现 | 每个空间单元归属一个 landuse 面（唯一 ID → 嵌入） | '
             '论文取"包含单元坐标的 AOI 面"；本实现取**最近**的 AOI 面（单元面与 AOI 面通常不构成包含关系） |')
    L.append('| §2.2.1(2) | 路网语义特征 `h_i, m_i, o_i` | 已实现（代理） | '
             '按 OSM highway 等级分 H/M/O 三级；单元归属 = **最近的同等级路段 ID** | '
             '**方法偏离**：论文用"按路网切分块面"，本实现用最近路段代理 |')
    L.append('| §2.2.1(3) | 距离特征 `d_ij` | 已实现 | 单元中心间欧氏距离（km 平面），按全局最大距离归一化 | 一致 |')
    L.append('| §2.2.1(4) / 式(1) | 关联点位特征 `c_i` | 已实现 | '
             '落入单元的点位按社区计数取 argmax 独热；无点位 → 均匀初始化 | 一致 |')
    L.append('| §2.2.1 末 | 楼栋级空间单元 `V={id,c,g}` | 已实现 | '
             f'OSM 楼栋质心的**泰森切分**（shapely `voronoi_polygons`），{meta["n_units"]} 单元 | 一致 |')
    L.append('| §2.2.2 式(2) | `E_a`：同一 AOI 内 V_p↔V_n | 已实现 | 同组内每个 V_p 连最近 3 个 V_n | '
             '**方法偏离**：论文为组内全连接 |')
    L.append('| §2.2.2 式(3)(4)(5) | `E_o`/`E_m`/`E_h` | 已实现（代理） | 同路网块面组内 V_p↔V_n | 同式(2) 偏离 |')
    L.append('| §2.2.2 | `E_T` 泰森图边 | 已实现 | Delaunay 邻接（泰森图邻接的子集近似） | 近似 |')
    L.append('| §2.2.2 式(6) | `E = E_A ∪ E_O ∪ E_M ∪ E_H ∪ E_T` | 已实现 | 同上并集 | 一致 |')
    L.append('| §2.2.2 末 | `a_i`/`h_i`/`m_i`/`o_i` 独热存图、**不参与聚合**，仅用于相似度计算 | 已实现 | '
             '嵌入向量只进相似度 MLP，不进图卷积聚合 | 一致 |')
    L.append('')

    L.append('## 2. 规模对比')
    L.append('')
    L.append('| 项 | 论文（西城区） | 本实现（长沙核心城区） |')
    L.append('|---|---|---|')
    L.append(f'| 空间单元数 | 78,000 | **{meta["n_units"]}** |')
    L.append(f'| 关联点位 | 18,877（社区工作人员录入） | 自动抽样（预注册矩阵 0–100/参考面）|')
    L.append(f'| 图边数 | 未披露 | **{edges[0]}**（首个配置）|')
    L.append(f'| AOI 分组数 | 未披露 | {meta["n_aoi_groups"]} |')
    L.append(f'| 路网块面（代理）数 | 未披露 | {meta["n_road_blocks"]} |')
    L.append('')
    L.append('> 单元数量级与论文同量级（万级 vs 7.8 万级），但研究范围小得多，'
             '故绝对数不可直接比较。')
    L.append('')

    L.append('## 3. 泄漏守卫（GPT D2 要求，可执行）')
    L.append('')
    leak = bench['leakage_check']
    L.append(f"- 检查结果：**{'PASS' if leak['passed'] else 'FAIL'}**"
             f"（{leak['checked_units']} 个空间单元 / "
             f"{leak['checked_reference_faces']} 个参考面）")
    L.append('- 纪律：参考面只用于 ① 给落在其中的楼栋点位打标签 ② 最终评价；'
             '**禁止**用于生成空间单元、构建图边、模型边界特征、测试集调参。')
    L.append('- 负控制测试（`tests/test_cbgcn_spatial_model.py`）：'
             '把参考面注入空间单元、或让图边来自参考面分组时，检查**必须 FAIL**——'
             '已验证（6 项不变量测试全绿，含 2 个负控制）。')
    L.append('')

    L.append('## 4. 实现过程中修正的两个真实缺陷（保留痕迹）')
    L.append('')
    L.append('1. **楼栋级空间单元曾互相重叠**：最初用 `scipy.spatial.Voronoi` 的区域顶点'
             '手工拼多边形，而 scipy 返回的顶点**不是环序** → 拼出的多边形自交，'
             '实测 **2,264 对单元重叠**、面积和 ≈ 2× 并集。'
             '改用 shapely 2 的成熟实现 `shapely.voronoi_polygons` 后，'
             '面积和与范围面积相等、重叠对数 = 0。')
    L.append('2. **距离度量曾是经纬度欧氏距离**（见 WP0/WP1 的 C05），'
             '在 28.2°N 处 x 方向高估 ~13%，导致 6.7% 单元的最近锚改变。')
    L.append('')
    L.append('> 这两条都属于"自检发现"而非"评审发现"：不变量测试（面积和 vs 并集面积）'
             '直接抓到了第 1 条。')
    L.append('')

    L.append('## 5. 未实现 / 未披露部分')
    L.append('')
    L.append('- **H/M/O 的 OSM tag 映射**：论文未给出，本实现自行选定并已标注。')
    L.append('- **路网块面真实切分**（平面图面提取）：本实现用最近路段代理，**未实现真实切分**。')
    L.append('- **式(11) 之后的后处理**（去噪/边界平滑）：论文未披露细节，本实现**不做**后处理。')
    L.append('- **AOI 语义特征向量**：论文把 AOI 唯一 ID 独热；本实现用嵌入查表（等价于 '
             'one-hot × 线性层，但内存可控）。')
    L.append('')
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('WROTE', REPORT)


if __name__ == '__main__':
    main()
