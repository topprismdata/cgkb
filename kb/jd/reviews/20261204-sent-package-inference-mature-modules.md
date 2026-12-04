# CGKB 推理层 · 成熟件盘点与选型投送（2026-12-04）

**投送目的**：按用户长期要求「我做的所有功能、模块，都要先让 GPT 看看有没有成熟的模块可以直接使用，不要自己手写替代品」，在写推理层代码前，请就下列组件给出**选型裁决**与**我漏掉的成熟件**。

**背景**：CGKB R12 研究基线已冻结（账本 v3.4 + 词表 v3.8，GPT 十轮复审 APPROVED · FREEZE）。下一步建设**证据约束推理层**：在冻结账本（29 实体 / 58 claim / 关系 / 空间观测）之上做受证据约束的推导，产出候选判断 + 推导链 + 明确弃权，不产出事实、不产出地理面。

**硬约束**（会影响选型，请在此前提下建议）：

- 无人工真值集；禁止任何"精度 / 准确率 / 召回率"口径；只允许推导链完整率、弃权率、覆盖率、稳定性、可复现性。
- 冻结层**只读**：推理运行前后冻结工件 sha256 必须不变；推理产物不得写回 `entities` / `relation_status` / `observation_status`。
- 行政证据等级是**序数**（A>B>C>D），推理结论等级取前提最小值（min-closure），再与规则 cap、来源族 cap 取最小。
- 前提缺失/冲突 → 必须弃权（ABSTAIN），不允许输出弱结论。
- LLM 只允许本地 oMLX `Qwen3.8-27B-oQ4e-mtp`；LLM 结论封顶 C 级，且只能作**推断级前提**（观察级规则拒用 LLM 前提并弃权）。
- 本机 Python 3 + pytest 8.4.2；已装 jsonschema / networkx 3.2.1 / rdflib 7.6.0 / shapely / geopandas / pyproj；**未装** hypothesis / pyshacl / owlrl2。
- 数据规模：29 实体、58 claim、99 条未裁决 crosswalk 候选映射、15 个队列对象。**小**。

## 一、组件清单与候选成熟件（请逐项裁决）

| # | 组件 | 候选成熟件 | 我的倾向 | 需要你裁决的点 |
|---|---|---|---|---|
| 1 | 规则文件格式与校验 | jsonschema (Draft 2020-12) / pydantic / cerberus | jsonschema | 若将来规则要被外部消费，pydantic 是否更值？ |
| 2 | **规则执行**（条件求值 + 序数等级 min-closure + 弃权） | 自写薄层 / JSON Logic (jsonlogic) / durable_rules / python-logic / PyDatalog / Souffle / Prolog 求解器 | 自写薄层（DSL 只支持 `=`、`in`、`eq`、`always` 四种算子） | 引入 Datalog/JSON Logic 引擎的收益是否覆盖映射成本？min-closure 用现成库有没有坑？ |
| 3 | 图遍历（实体↔claim↔evidence↔关系） | networkx / igraph / SQL 递归 CTE / rdflib SPARQL | networkx | 本项目 29 实体规模是否值得引入图库（kuzu / neo4j / oxigraph）？还是 networkx 就够？ |
| 4 | **禁推规则与不变量的可执行化** | pySHACL (SHACL shapes) / OWL-RL (owlrl2) / RDFLib / Z3 / pySMT / Drools | 待裁决 | 我们的账本是 JSON + 自定义枚举（entity_layer / observation_status / 等级），不是 RDF。把 prohibition 写成 SHACL shapes 或 Z3 约束的映射成本 vs 收益？请给明确建议（含"不建议"的结论） |
| 5 | 空间判定（点在面 / 相交 / 距离 / GCJ-02→WGS84） | shapely 2.x + pyproj + geopandas（仓库已用）/ s2geometry / GEOS | 沿用 shapely + pyproj | 是否有更合适的成熟件（尤其 GCJ-02 反算的正确实现来源）？ |
| 6 | **反事实门禁**（删任一前提 → 结论必须降级或转弃权） | hypothesis（属性测试）/ 自写扰动器 / pytest-randomly | hypothesis | 29 实体规模自写扰动器是否就够？hypothesis 的 shrinking 有没有价值？ |
| 7 | LLM 调用 + 缓存 + 失败语义 | openai-python / httpx / requests + 自写缓存 / litellm / tenacity（重试） | httpx/requests + 自写缓存 | tenacity 的重试语义与本项目"429 不重试、直接弃权"纪律冲突 → 是否应完全手写？缓存要不要用 diskcache/sqlitecache？ |
| 8 | 溯源记录 | W3C PROV-JSON / rdflib PROV / 自写最小字段 | 自写最小字段 | 我们的 provenance 需求（model / cache_key / prompt_sha256 / response_sha256 / params）是否够，是否必须 PROV？ |
| 9 | 产物版本与哈希清单 | hashlib + 自写 manifest / DVC / git-annex | 自写 manifest（沿用 R12 冻结线做法） | DVC 是否有增量价值？ |
| 10 | 账本字段契约校验 | jsonschema / pandera / great_expectations | jsonschema | pandera/great_expectations 是否值得？ |
| 11 | 概率化不确定性（若要做"候选排序置信度"） | pyuncertainty / credibatch / pystan / emcee / problog / pyke | 暂不做 | 无真值下是否根本不该引入概率建模？ |

## 二、我特别想问的五个问题

1. **组件 2 与 4**：本项目的"推理"本质是**受约束的枚举 + 弃权**，不是通用逻辑求解。用 Datalog / SHACL / Z3 这类求解器来表达"禁推规则"，是我的过度设计，还是正解？
2. **组件 6 的必要性**：反事实门禁是本项目自创的评估手段（删前提 → 必须降级/弃权）。hypothesis 能提供什么额外价值？有没有更成熟的"扰动 + 单调性检查"范式？
3. **组件 11**：无真值、无标注时，**是否应该**引入任何概率/不确定性建模？我倾向"不引入"，请确认这个判断。
4. **有没有我漏掉的成熟件**：尤其是——持久化规则执行（durable_rules / Drools / durabletask）、概率逻辑（Problog / pyke）、本体工具（Protégé / OWL API / ontobee）、图查询（GraphQL-on-Kuzu）、几何索引（rtree / spatialite）、数据契约（dbt / great_expectations / pandera）。
5. **本项目最该警惕的"自写"风险点在哪**：如果只能保留三处自写（其余全用成熟件），应该是哪三处？

## 三、已定的部分（不必再议）

- 推理产物是**新版本线** `r12-inference-*`，引用冻结账本哈希；进入实体层必须走与 R12 相同的外部复审 + 冻结流程。
- 12 条门禁 IN01–IN12 已定义（契约见 `spec/schema-v2.yaml` 的 `observation_claim_entity_inference_model` 段）。
- 首批工作负载：**R-B 可推断性分级**（15 队列对象，四轴判定）+ **R-C 时间线断言**（该名称形式在 t 出现为行政单位）。
- 后续规则：R-A 同名消歧、R-D crosswalk 99 条候选排序、R-E 供给缺口归因、R-L LLM 推断演示。
- LLM 通道：本地 oMLX `Qwen3.8-27B-oQ4e-mtp`，首次调用需加载权重（实测 90s / 200s 两次探针超时），因此调用必须**按对象合并**并全程缓存。

## 四、请按此格式回复

| 组件 | 裁决（用/不用/改用 X） | 理由 | 我漏掉的成熟件 |
|---|---|---|---|
| 1..11 | | | |

以及上面五个问题的编号回答。若某处你认为我判断错了，直接指出并给替代方案。
