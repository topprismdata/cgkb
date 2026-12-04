# COMMUNITY REPRESENTATION INTEGRITY（2026-12-03）

**产物**：`build-output/changsha-pilot-v1/community-representation-integrity-v1.json`（sha256 `451b84336886019163d5f2e89294b6f277089c563a2e4739cc6ba82d58829339`）
**决策依据**：GPT 2026-12-03 独立裁决（社区实体层 / 锚点候选层 / 图监督层三层结构；状态不能互相替代；`ENTITY_PRESENT ≠ ANCHOR_CANDIDATE_FOUND ≠ GRAPH_REPRESENTED ≠ GEOMETRY_GENERATED ≠ GEOMETRY_VALIDATED ≠ RELEASE_ELIGIBLE`）
**d10**：无人工真值集

## 摘要
| 指标 | 数量 |
|------|------|
| D03 社区（居委会） | 841 |
| entity_present | 841 |
| anchor_candidate_found | 667 |
| no_anchor_candidate | 174 |
| anchor_conflict | 10（丢失锚点） |
| path_conflict | 38（36 street + 6 adname，42 条标记） |
| graph_represented | 246 |
| geometry_generated | 246 |
| geometry_validated | 0（P0-B 未启动，待完成） |
| release_eligible | 0（生产边界 HOLD） |

## 状态机（每行不可合并，按顺序）
- ENTITY_PRESENT：841 行（D03 entity_evidence.jsonl）
- ANCHOR_CANDIDATE_FOUND：667 行（anchors-v2.json / anchor-evidence-v1.json，667 唯一 community_id）
- ANCHOR_CONFLICTED：10 行（丢失锚点：荷晏/彩霞/中岭/史家坡/井湘/香樟路/麻塘桥/井圭路/井湾子/新雨）
- GRAPH_REPRESENTED：246 行（图 slot 有节点）
- GEOMETRY_GENERATED：246 行（frozen 面生成，`faces-selfsup-v2.geojson`）
- GEOMETRY_VALIDATED：0 行（P0-B 未启动）
- RELEASE_ELIGIBLE：0 行（生产边界 HOLD）

## 10 个丢失锚点社区的状态
| 社区 | 槽 | 冲突 | 图 | 面 | 发布 |
|------|------|------|----|----|------|
| 荷晏社区 | 48 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 彩霞社区 | 172 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 中岭社区 | 146 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 史家坡社区 | 154 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 井湘社区 | 241 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 香樟路社区 | 232 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 麻塘桥社区 | 227 | ANCHOR_CONFLICTED + PATH_STREET_MISMATCH（双队列） | NO | NO | HOLD |
| 井圭路社区 | 236 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 井湾子社区 | 231 | ANCHOR_CONFLICTED | NO | NO | HOLD |
| 新雨社区 | 224 | ANCHOR_CONFLICTED | NO | NO | HOLD |

## 边界与不得声称
- 667 个候选最多登记 C 级（old/street 同源高德 POI，不能算独立证据）
- 246 个面不是 246 个已验证社区；它们只是"有面"，不是"已验证"
- 38 个路径冲突锚点保留原始证据；5 个城区纯路径冲突社区（登仁桥/毛家垅/歇马亭/新星/沙湾）进入敏感性实验；32 个非城区冲突保留治理账本；麻塘桥双队列
- 174 个社区无锚点候选：不得宣称有围栏
