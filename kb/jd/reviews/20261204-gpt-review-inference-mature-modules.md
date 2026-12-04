# CGKB 推理层 · 成熟件盘点与选型裁决

**总体裁决：有条件批准当前技术路线，但建议调整三个地方。**

我认为你这次对推理层的理解是正确的：CGKB 不需要建设一个通用知识推理引擎，而是建设一个**证据约束、可审计、可弃权的确定性推导系统**。

这两个定位差别很大。

通用推理引擎通常追求表达能力、推导能力和搜索能力；CGKB 首先追求的是：

1. 不越过证据允许的等级。
2. 不把缺失前提变成弱结论。
3. 不把相关性变成事实。
4. 删除必要前提后，原结论不能继续保持原等级。
5. 每个结论都能还原为确定的规则、前提、证据和计算过程。
6. 推理不能污染冻结账本。

因此，我不建议为了体现系统的「智能」而引入大型逻辑框架。

我建议采用以下总体架构：

<box border radius="lg" padding={3} gap={3}>
  <box background="rgba(59,130,246,0.08)" radius="md" padding={3} align="center">
    **R12 Frozen Evidence Ledger**

    <text color="secondary" size="xs">只读输入 · SHA256 锁定 · 29 entities / 58 claims</text>
  </box>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="lg"/>
  </box>
  <grid columns={2} gap={2}>
    <grid-item>
      <box border radius="md" padding={2} align="center">
        **Rule Registry**

        <text size="xs" color="secondary">JSON Schema 校验</text>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} align="center">
        **Evidence Resolver**

        <text size="xs" color="secondary">NetworkX / 证据解析</text>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} align="center">
        **Deterministic Evaluator**

        <text size="xs" color="secondary">条件求值 / min-closure</text>
      </box>
    </grid-item>
    <grid-item>
      <box border radius="md" padding={2} align="center">
        **Constraint Gate**

        <text size="xs" color="secondary">禁推规则 / 不变量</text>
      </box>
    </grid-item>
  </grid>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="lg"/>
  </box>
  <box border radius="md" padding={3} align="center">
    **Inference Result**

    <text size="xs" color="secondary">Candidate / Derivation Trace / Evidence Grade / ABSTAIN</text>
  </box>
  <box align="center">
    <icon name="arrow-down" color="secondary" size="lg"/>
  </box>
  <box background="rgba(22,163,74,0.07)" radius="md" padding={3} align="center">
    **Independent Validation & Manifest**

    <text size="xs" color="secondary">反事实测试 / 哈希验证 / r12-inference-* 独立版本线</text>
  </box>
</box>

这里有一个重要的架构原则：

**推理规则、证据解析、约束检查和结果验证必须是四个不同的职责。**

尤其不能让规则执行器同时负责解释证据、判断证据是否可信、决定是否弃权。否则以后很难发现规则本身的错误和输入证据错误之间的边界。

下面逐项裁决。

## 一、11 个组件逐项裁决

| 组件 | 裁决 | 理由 | 我漏掉的成熟件 |
|---|---|---|---|
| **1. 规则文件格式与校验** | <badge color="success">采用 jsonschema</badge> | Draft 2020-12 作为唯一规则契约。外部消费时，JSON Schema 比 Python 专属模型更合适。Pydantic 不必重复建立第二套规则定义。 | Pydantic v2 可作为内部 DTO；不建议成为第二个权威 Schema。 |
| **2. 规则执行** | <badge color="success">自写薄层</badge> | 只有四种算子，不值得引入通用逻辑引擎。min-closure、等级封顶、冲突、弃权都是 CGKB 自身的领域语义。 | CEL / OPA-Rego 是未来升级候选；目前不采用。 |
| **3. 图遍历** | <badge color="success">采用 NetworkX</badge> | 使用 `MultiDiGraph`，足以处理当前证据链。没有数据库持久化、并发查询、海量图分析需求。 | SQLite Recursive CTE 可作为未来关系型持久化方案；Kuzu、Neo4j、Oxigraph 暂不采用。 |
| **4. 禁推规则与不变量** | <badge color="success">自写约束检查器</badge> | JSON 原生数据不应为了 SHACL 转成 RDF。OWL-RL 的自动蕴含也不符合当前禁止生成事实的要求。Z3 暂时没有足够的求解需求。 | OPA/Rego 可用于未来跨系统策略治理；Z3 留给复杂全局约束求解。 |
| **5. 空间判定** | <badge color="success">沿用现有栈</badge> | Shapely + pyproj 足够。GeoPandas 仅在表格化空间运算时使用。不要另建几何引擎。 | Shapely STRtree 已提供空间索引；Rtree、Spatialite 暂不增加。 |
| **6. 反事实门禁** | <badge color="success">采用 Hypothesis</badge> | 自写扰动操作，但用成熟属性测试框架生成输入、发现边界情况和缩减反例。 | Hypothesis；pytest 保留确定性回归测试。 |
| **7. LLM 调用、缓存与失败语义** | <badge color="success">httpx + SQLite</badge> | HTTP 请求和缓存分离。使用 SQLite 标准库，不需要引入缓存服务。禁止自动重试。 | OpenAI Python SDK 可选，配置 `max_retries=0`；DiskCache 暂不需要。 |
| **8. 溯源记录** | <badge color="success">自写最小 PROV 对齐模型</badge> | 不需要完整 PROV-JSON，但必须完整记录每条推导的前提、规则、限制和执行过程。 | W3C PROV-DM / PROV-O 作为概念参考；不引入 RDF 序列化。 |
| **9. 产物版本与哈希** | <badge color="success">自写 manifest</badge> | 沿用 R12 冻结纪律。DVC 对当前小规模 JSON 工件没有明显收益。 | RFC 8785 JCS / Python `rfc8785`，用于规范化 JSON 哈希输入。 |
| **10. 账本字段契约** | <badge color="success">采用 jsonschema</badge> | 与组件 1 共享校验体系，避免重复。当前不是 DataFrame 数据质量工程。 | Pandera 仅在未来出现大量 DataFrame 时引入；Great Expectations、dbt 暂不采用。 |
| **11. 概率化不确定性** | <badge color="success">明确不采用</badge> | 没有真值集，无法验证概率校准。不能把主观先验包装成模型置信度。 | ProbLog 等概率逻辑工具不采用。 |

下面解释几个容易出现架构误判的地方。

### 1. 规则文件：jsonschema 比 Pydantic 更适合做权威契约

我支持你的选择，而且理由比「它能验证 JSON」更重要。

CGKB 规则文件未来可能由：

- Python 推理器读取；
- 外部 Agent 编写；
- CI 门禁校验；
- 独立复核程序读取；
- 其他语言的工具消费。

JSON Schema 是跨语言契约。Pydantic 是 Python 数据建模与验证工具，两者解决的问题有交集，但不是同一层。

建议：

- `rules/*.json`：规则文件。
- `spec/rule.schema.json`：唯一规则契约。
- `jsonschema.Draft202012Validator`：校验规则。
- `jsonschema.Draft202012Validator.check_schema()`：校验 Schema 本身。
- `FormatChecker`：需要验证日期、URI 等格式时显式启用。

有个容易忽略的细节：`jsonschema` 默认并不会自动执行所有 `format` 检查，必须显式配置格式检查器。<Cite refs={["turn111320search5","turn111320search9"]}/>

**不建议同时维护 Pydantic Schema 和 JSON Schema 两份权威定义。**

### 2. 规则执行：不采用通用逻辑引擎

这里我赞成你自写，但需要纠正一个细节：你现在的四种算子设计还应该再收紧。

首先，`=` 和 `eq` 看起来存在语义重复。

应该只有一个规范的相等比较算子，避免不同规则作者对两者作出不同理解。

其次，`always` 必须特别谨慎。

如果一条规则可以不引用任何证据就产生候选判断，那么它会破坏整个推理层的证据约束。

我的建议是：

- `eq`：相等判断。
- `in`：集合成员判断。
- `always`：只允许用于非推导性控制，不允许单独产生结论。
- 禁止 Python `eval()`、动态代码执行和任意函数调用。
- 暂不支持任意嵌套表达式、递归规则和自由否定。

**min-closure 完全不需要外部库。**

但不能直接对字符串等级调用 Python 的 `min()`。

应使用显式序数映射：

| 等级 | 序数值 |
|---|---:|
| A | 4 |
| B | 3 |
| C | 2 |
| D | 1 |

每条有效推导：

\[
G_{\text{result}} =
\min(
G_{\text{premises}},
G_{\text{rule-cap}},
G_{\text{source-family-cap}},
G_{\text{LLM-cap}}
)
\]

其中不适用的封顶项不参与计算。

如果必要前提缺失、等级非法或存在冲突，必须先执行弃权判断，不能用一个较低等级替代。

还有一个重要问题：**不同推导链不能直接混成一条链。**

例如，同一候选有两条独立推导路径，应该分别保存两条证明链，不能把两条路径的所有前提合并后再计算一个等级。

这也是未来审计最容易出问题的地方。

#### 为什么不采用其他规则引擎？

- `durable_rules`：使用 Rete 做前向链式规则评估，偏向实时事件处理和状态协调，不是你需要的确定性证据推导器。<Cite refs={["turn332873search0","turn332873search1"]}/>
- `pyDatalog`：确实值得关注，它在 2026 年恢复维护，PyPI 标注 Production/Stable，但目前只有一名维护者。它适合递归关系查询，不解决 CGKB 的证据等级与弃权语义。<Cite ref="turn692409search0"/>
- `Soufflé`：很成熟，但主要价值在于将 Datalog 编译为 C++，用于大规模静态分析。当前规模没有必要。<Cite ref="turn870793search15"/>
- `jsonlogic-py`：目前 PyPI 标注 Alpha，不能因为 JSON Logic 这种表达方式看起来通用，就认为 Python 实现已经达到生产级依赖标准。<Cite ref="turn111320search4"/>

**我特别补充两个你没有列入候选的成熟件：**

- <Entity value="CEL" category="software" disambig="Common Expression Language"/>：Google 维护的非图灵完备表达式语言。2026 年 3 月发布了官方 Python 封装，适合安全的嵌入式规则表达。未来如果规则算子扩展、规则需要跨语言共享，可以重新评估。现在不引入，因为四个算子不值得增加依赖。<Cite refs={["turn692409search3","turn692409search1"]}/>
- <Entity value="Open Policy Agent" category="software"/>（OPA/Rego）：成熟的结构化 JSON 策略引擎，Rego 借鉴 Datalog，适合跨服务、跨团队的策略治理。如果以后 IN01–IN12 需要被多个独立系统共同执行，它值得重新评估。但它也不是 min-closure 推理引擎。<Cite ref="turn875036search4"/>

### 3. 图遍历：NetworkX 足够，不建图数据库

<badge color="success">建议采用 MultiDiGraph</badge>

当前的数据量：

- 29 个实体；
- 58 个 claim；
- 99 个 crosswalk 候选；
- 15 个队列对象。

这完全不是图数据库的性能问题。

建议将 NetworkX 定位为**运行时证据关系视图**，而不是新的权威数据源。

采用 `MultiDiGraph` 有一个实际好处：同一对节点之间可以存在不同类型的关系，且每条边可以独立保存来源、状态和证据标识。

但要注意：

1. 不修改原始账本。
2. 图每次从冻结工件重新构建。
3. 不把图的内部遍历顺序当成推导顺序。
4. 所有遍历结果按稳定 ID 排序。
5. 图算法只负责找路径，不能自行判定证据等级。

Kuzu 的定位是嵌入式图数据库，主要面向复杂关联查询和较大规模的分析型图工作负载；这不是当前需求。<Cite ref="turn692409search11"/>

我的建议是：

- NetworkX：现在。
- SQLite Recursive CTE：将来如果需要关系型持久化。
- Kuzu：将来如果出现大量多跳图查询。
- Neo4j：将来如果需要多人共享、持续维护和复杂图服务。
- Oxigraph：将来如果决定采用 RDF 作为权威数据模型。

不要现在就做 GraphQL-on-Kuzu。GraphQL 是查询接口，不是推理语义的替代品。

### 4. 禁推规则：不建议 SHACL、OWL-RL、Z3 现在入场

这是我认为本轮最需要坚持的一个决定。

| 工具 | 它真正解决的问题 | CGKB 当前是否需要 |
|---|---|---|
| <Entity value="pySHACL" category="software"/> | RDF 图对 SHACL Shapes 的符合性验证 | 不需要 |
| <Entity value="OWL-RL" category="software"/> | OWL 2 RL / RDFS 前向蕴含 | 不需要 |
| <Entity value="Z3" category="software" disambig="SMT solver"/> | 可满足性、约束求解、模型搜索 | 暂不需要 |
| <Entity value="Drools" category="software"/> | 企业规则与事件处理 | 不需要 |

这里需要区分三个概念：

**SHACL 是图结构约束验证，不是 JSON 规则引擎。**

pySHACL 明确要求输入 RDF 数据图和 SHACL 形状图。你如果使用它，就要先将 JSON 账本映射为 RDF，维护两套数据表达，再处理自定义枚举和语义映射。<Cite ref="turn870793search4"/>

**OWL-RL 是蕴含机制，不是你要的禁推门禁。**

它使用前向链式方式扩展图中的蕴含关系。CGKB 当前不希望一个推理框架根据本体公理自动扩展事实。<Cite ref="turn870793search3"/>

**Z3 是求解器，不是普通规则校验器。**

它真正有价值的场景是：

- 多个候选映射之间存在全局互斥约束；
- 需要寻找满足全部约束的解；
- 需要分析为什么约束组合不可满足；
- 需要输出可解释的冲突核心。

例如未来 R-D 如果需要对 99 个 crosswalk 候选进行全局一对一分配，并且存在大量相互排斥的组合，Z3 就值得重新评估。<Cite ref="turn332873search8"/>

但现在只是检查：

- 某类实体是否禁止连接某类 claim；
- 某种 observation 是否允许作为某条规则的前提；
- 某种状态是否禁止参与推导；
- 某条推导是否违反等级上限；
- LLM 前提是否进入观察级规则。

这些都是确定性的业务不变量。

我的裁决：

**JSON Schema 管结构，Python 约束检查器管语义，规则执行器管推导。**

三者不要合并。

### 5. 空间判定：你选择的栈正确，但 GCJ-02 是特殊问题

我支持：

- Shapely 2.x：几何关系、相交、包含、距离。
- pyproj：标准 CRS 转换。
- GeoPandas：空间数据表格操作。

这里还可以少装一个库。

**Shapely 2.x 已经内置 STRtree 空间索引。**

它支持范围查询、空间谓词过滤、最近邻查询和批量查询。对于当前规模，没有必要额外安装 Rtree。STRtree 是构建后不可动态增删元素的查询型索引，这反而适合每次推理运行时从冻结账本构建静态空间视图。<Cite ref="turn793001search0"/>

但有一个重要区别：

**pyproj 不能替代 GCJ-02 反算。**

pyproj 的 Transformer 负责已知 CRS 之间的转换，支持 `always_xy` 控制经纬度轴顺序；它不会自动实现 GCJ-02 的非线性偏移反算。<Cite ref="turn332873search3"/>

关于 GCJ-02，我专门核对了相关资料。

目前没有可以直接视为权威标准转换器的官方公开 GCJ-02→WGS-84 转换 API。学术资料也明确指出这一限制。<Cite ref="turn793001search10"/>

我找到两个可以作为实现参考的项目：

- <Link ref="turn793001search3" title="coordTransform（PyPI）"/>：提供中国坐标系转换，MIT 许可。
- <Link ref="turn793001search11" title="coord-convert（GitHub）"/>：提供 GCJ-02→WGS-84 反算代码及测试脚本，MIT 许可。

但我不把它们直接认定为权威实现。特别是，代码有测试，不代表已经获得独立地理真值验证。

我的建议：

1. 不自行发明另一套 GCJ-02 算法。
2. 选定一个公开实现，固定仓库 commit 和许可。
3. 建立独立的控制点和往返一致性测试。
4. 检查中国境内外边界处理、经纬度轴顺序和反算残差。
5. 将转换算法版本写入每条空间推导的 provenance。

特别注意：往返转换误差小，只能说明正反算的一致性，不能证明转换结果具有同等程度的绝对地理准确性。

另外，STRtree 最近邻存在多个等距结果时，不应依赖其内部访问顺序。应取得全部等距结果，再按稳定 ID 排序，避免不同运行出现不确定选择。<Cite ref="turn793001search0"/>

### 6. 反事实门禁：Hypothesis 值得安装

<badge color="success">明确建议采用</badge>

这里我不同意你可能存在的一个顾虑：29 个实体很小，所以自己写扰动器就足够了。

规模小只能说明测试成本低，不能说明组合情况简单。

例如：

- 两个必要前提同时缺失；
- 同一个来源族存在多个证据；
- 一个前提等级降低；
- 同一结论存在两条不同证明路径；
- 一个前提被替换成冲突证据；
- 一个 LLM 推断被错误地放入观察级规则。

Hypothesis 的价值不是替你写扰动逻辑，而是生成不同组合，并在失败时自动缩减输入，找到更小的反例。它支持普通属性测试和状态机式测试。<Cite refs={["turn111320search7","turn111320search3"]}/>

我建议采用一个成熟的测试范式：

**Property-based Testing + Metamorphic Testing（属性测试 + 变形测试）。**

具体划分：

| 测试部分 | 谁负责 |
|---|---|
| 删除某个前提 | 自写确定性扰动器 |
| 随机生成前提组合 | Hypothesis |
| 自动缩减失败样本 | Hypothesis |
| 固定案例回归 | pytest |
| 规则单调性检查 | 自写属性断言 |
| 输入顺序变化测试 | Hypothesis |
| 冻结文件哈希一致性 | pytest + hashlib |

有一个重要的逻辑细节：

你定义的「删除任一前提，结论必须降级或弃权」，必须按**单条推导链**检查。

例如：

- 推导路径 P1 依赖 A、B、C。
- 删除 B，P1 必须失效。
- 如果另一条独立路径 P2 仍然能推出相同候选，那么候选可以保留。
- 但必须产生 P2 自己的推导链，不能假装 P1 仍然成立。

否则会把合法的多路径证明误判为反事实门禁失败。

我建议至少定义以下七类属性：

| 编号 | 属性 | 预期结果 |
|---|---|---|
| P01 | 删除必要前提 | 原推导失效 |
| P02 | 前提等级降低 | 结论等级不得提高 |
| P03 | 规则 cap 降低 | 结论等级不得提高 |
| P04 | 加入矛盾前提 | ABSTAIN |
| P05 | 同来源族证据重复 | 不得提高证据等级 |
| P06 | 输入顺序随机改变 | 推导结果不变 |
| P07 | LLM 前提进入观察级规则 | ABSTAIN |

再增加一条全局属性：

`sha256(frozen_before) == sha256(frozen_after)`

**不要用 pytest-randomly 代替 Hypothesis。** 前者主要解决测试执行顺序随机化，不能替代属性生成与反例缩减。

### 7. LLM 调用：不需要自己写 HTTP 协议，但必须自己定义失败语义

我建议采用：

- HTTP：httpx。
- 缓存：Python sqlite3。
- 输出验证：jsonschema。
- 失败处理：明确的状态机。
- 重试：不配置自动重试。

这里有一个重要发现。

OpenAI Python SDK 默认会对连接错误、408、409、429 和部分 5xx 自动重试两次。但它支持 `max_retries=0` 完全关闭自动重试。<Cite ref="turn875036search0"/>

因此，你不必因为 SDK 默认行为而完全排除它。

我的选择：

| 场景 | 推荐 |
|---|---|
| oMLX OpenAI-compatible API 完整兼容 | OpenAI Python SDK，`max_retries=0` |
| oMLX 接口存在兼容差异 | httpx |
| 缓存 | SQLite |
| 重试 | 不使用 tenacity |
| 结构化响应验证 | jsonschema |

SQLite 已经足够，不必额外引入 Redis 或缓存服务。

DiskCache 是成熟方案，提供基于 SQLite 的缓存、原子操作和线程/进程访问支持，但当前 15 个队列对象的规模不需要额外引入它。<Cite ref="turn111320search2"/>

**我建议把失败状态固定为以下语义：**

| 情况 | 处理 |
|---|---|
| HTTP 429 | ABSTAIN，不重试 |
| HTTP 5xx | ABSTAIN，记录错误 |
| 连接失败 | ABSTAIN |
| 超时 | ABSTAIN |
| 模型输出不是合法 JSON | ABSTAIN |
| Schema 校验失败 | ABSTAIN |
| 引用了不存在的 evidence ID | ABSTAIN |
| 模型标识不匹配 | ABSTAIN |
| 成功且通过校验 | 缓存并进入推导流程 |

注意：失败记录可以写入运行日志，但不能把失败缓存伪装成成功的模型响应。

**针对 90s / 200s 首次加载问题，我还有一个建议：**

把模型预热与实际推理分开。

- 先检查 oMLX 服务是否就绪。
- 再执行一次模型预热。
- 预热完成后才开始正式推理。
- 首次加载的读取超时必须大于实际测得的冷启动时间并留有余量。
- 不要将普通 HTTP 请求的短超时默认值直接用于首次加载。

按对象合并输入是正确的：同一个对象的相关证据一次性提供，避免为每条 claim 单独调用模型。

另外，LLM 的缓存键不能只包含 prompt 哈希。

至少需要：

`input_ledger_sha + object_id + prompt_sha + model_artifact_sha + omlx_version + params_sha + output_schema_sha`

否则更换模型权重或规则输入后，有可能错误复用旧结果。

### 8. Provenance：不要完整实现 PROV，但你目前列的字段不够

你提出：

- model
- cache_key
- prompt_sha256
- response_sha256
- params

这些主要覆盖 LLM 调用，不足以覆盖确定性推理。

我建议采用一个最小领域 Provenance Model，概念上对齐 W3C PROV 的 Entity、Activity、Agent，以及 Usage、Generation、Derivation 关系。

W3C PROV-JSON 是 2013 年的 Member Submission，不应误称为必须遵循的 W3C 推荐标准。PROV-O 则有正式的 W3C Recommendation。<Cite refs={["turn111320search0","turn103852search1"]}/>

建议每条推导至少记录：

| 字段 | 含义 |
|---|---|
| `inference_id` | 推理运行 ID |
| `candidate_id` | 候选判断 ID |
| `rule_id` | 规则 ID |
| `rule_version` | 规则版本 |
| `rule_sha256` | 规则文件哈希 |
| `ledger_sha256` | 输入冻结账本哈希 |
| `premise_ids` | 所有前提 ID |
| `evidence_ids` | 所有证据 ID |
| `derivation_path` | 完整关系路径 |
| `premise_grades` | 前提证据等级 |
| `rule_cap` | 规则封顶 |
| `source_family_caps` | 来源族封顶 |
| `result_grade` | 最终等级 |
| `decision` | CANDIDATE / ABSTAIN |
| `abstain_reason` | 弃权原因 |
| `engine_version` | 执行器版本 |

LLM 路径另外记录：

- model artifact hash；
- oMLX 版本；
- prompt hash；
- request hash；
- response hash；
- 解码参数；
- cache key；
- 输出 Schema 版本。

我特别强调：`premise_ids` 和 `derivation_path` 必须分开。

前者回答「用了什么」，后者回答「如何从这些前提推出来」。

这两件事情不能用一个简单的 evidence ID 列表代替。

### 9. 哈希与版本：我建议你增加一个成熟件 RFC 8785

这是我认为你本轮最值得补上的技术组件。

你目前打算：

`hashlib + 自写 manifest`

我赞成，但有一个容易被忽略的问题：JSON 对象的键顺序、数值表达、序列化细节可能影响哈希结果。

建议了解：

- <Entity value="RFC 8785" category="other" disambig="JSON Canonicalization Scheme specification"/>：JSON Canonicalization Scheme。
- Python `rfc8785`：相应的 Python 实现。

RFC 8785 专门解决 JSON 在哈希和数字签名场景中的规范化问题。<Cite refs={["turn103852search2","turn103852search0"]}/>

我的建议是：

- R12 冻结工件：继续使用原来的字节级 SHA256 口径，绝不改变历史哈希。
- 新推理产物：对结构化 JSON 使用固定的规范化序列化，再进行 SHA256。
- Manifest 文件：仍然保存实际文件字节的 SHA256。

可以同时记录：

1. 文件字节哈希。
2. 规范化 JSON 内容哈希。

二者含义不同，不要混用。

DVC 主要解决大规模数据版本管理、实验和 ML Pipeline 的问题。它不会自动替你证明冻结层只读，也不能替代本项目的推导链审计。<Cite ref="turn793001search1"/>

### 10. 数据契约：不要把它升级成数据质量平台

当前 JSON Schema 足够。

你提到的 Pandera 和 Great Expectations 都是成熟件，但有不同定位：

- <Entity value="Pandera" category="software"/>：主要为 Pandas、Polars 等 DataFrame 建立列、类型、约束和校验。
- <Entity value="Great Expectations" category="software"/>：通过 Expectations 建立数据质量检查和验证结果体系。
- <Entity value="dbt" category="software"/>：主要面向 SQL 数据转换和数据管道治理。

Pandera 的 DataFrameSchema 和 Great Expectations 的 Expectation 机制都很成熟，但你的账本目前是 JSON 实体、claim、关系和观测记录，不是一个需要建立独立数据质量平台的分析仓库。<Cite refs={["turn332873search6","turn332873search7"]}/>

如果将来需要对大量 CSV、DataFrame 做批量统计，再引入 Pandera。

不要现在增加第三套契约体系。

### 11. 概率化不确定性：我完全支持你的判断

<badge color="success">不采用概率建模</badge>

这里我想明确区分三个概念：

| 概念 | CGKB 是否需要 |
|---|---|
| 证据等级 | 需要 |
| 推导是否完整 | 需要 |
| 统计意义上的概率 | 暂不需要 |

A、B、C、D 是证据等级，不是概率。

例如：

- A 不是 95% 可信。
- B 不是 80% 可信。
- C 不是 60% 可信。
- D 不是 40% 可信。

不能建立这样的映射。

ProbLog 确实能把概率逻辑程序转换成概率查询结果，但前提是概率参数具有明确的语义依据。<Cite ref="turn692409search13"/>

没有真值集、没有可靠的校准数据时，概率输出很容易产生虚假的精确性。

将来 R-D 如果需要候选排序，我建议先使用：

- 证据等级；
- 推导链完整性；
- 来源族多样性；
- 必要前提满足情况；
- 冲突状态；
- 规则覆盖情况。

按明确的词典序规则排序即可。

不要输出一个看似科学的 `confidence=0.873`。

---

## 二、五个特别问题的最终回答

### 问题 1：Datalog / SHACL / Z3 是过度设计吗？

**是，目前属于过度设计。**

但需要区分它们的未来适用边界。

| 技术 | 什么时候值得引入 |
|---|---|
| Datalog | 出现复杂递归、多跳传递闭包和大量相互依赖的声明式规则 |
| SHACL | 正式采用 RDF 作为权威知识表示，并需要跨系统验证图结构 |
| OWL-RL | 需要基于正式本体公理自动执行有限范围的语义蕴含 |
| Z3 | 出现复杂全局约束、候选组合搜索和不可满足核心分析 |
| OPA/Rego | 多个系统共同消费同一套策略，规则需要独立治理 |

CGKB 目前不具备这些引入条件。

而且有一个更重要的理由：

你需要的是**规则违反时拒绝产生结论**，不是通过求解器寻找一个看起来合理的结论。

两者的责任完全不同。

### 问题 2：反事实门禁应该如何定位？

我建议把它正式定义为 CGKB 的一项核心验证方法：

**Counterfactual Evidence Deletion Testing（反事实证据删除测试）。**

它不是准确率评测，也不需要人工真值。

它检验的是推导过程是否真正依赖声明的前提。

我建议进一步增加三条测试原则：

1. **必要性**：删除必要前提后，原推导链必须失效。
2. **单调性**：降低前提等级或规则封顶，不能提高结论等级。
3. **独立性**：新增重复来源证据不能凭数量提升证据等级。

Hypothesis 负责发现组合问题，自写扰动器负责定义 CGKB 的反事实操作。

这两者缺一不可。

### 问题 3：无真值集是否应该引入概率？

不应该。

这是一个方法论边界，不只是当前阶段的工程选择。

我甚至建议把以下内容写入推理层设计规范：

> CGKB 推理层不将证据等级、推导完整性、规则匹配程度和来源数量转换为未经校准的概率或置信度。任何排序均应由可解释的确定性规则产生。

这样以后即使引入 LLM，也不会逐渐滑向所谓的「置信度打分」。

### 问题 4：你漏掉了哪些值得关注的成熟件？

我把它们分成三类：现在应该引入、未来值得关注、明确不引入。

**A. 我建议补充到技术选型清单的成熟件**

| 成熟件 | 用途 | 本轮建议 |
|---|---|---|
| <Entity value="Hypothesis" category="software"/> | 属性测试、反例缩减 | 立即引入 |
| <Entity value="RFC 8785 JCS" category="other" disambig="JSON Canonicalization Scheme"/> | JSON 规范化及可复现哈希 | 立即采用规范 |
| <Entity value="CEL" category="software" disambig="Common Expression Language"/> | 安全表达式执行 | 未来备选 |
| <Entity value="OPA/Rego" category="software"/> | 跨系统策略治理 | 未来备选 |
| <Entity value="DiskCache" category="software"/> | 多进程缓存 | 暂不引入 |
| <Entity value="SWI-Prolog Janus" category="software"/> | Python 与 Prolog 双向交互 | 未来逻辑复杂化时评估 |
| <Entity value="Shapely STRtree" category="software"/> | 几何空间索引 | 直接使用已有能力 |

其中我认为最容易被忽略的是 RFC 8785。

它解决的是推理产物可复现的问题，与你的冻结真实性要求直接相关。

**B. 本体工具：不要把本体编辑器当成推理引擎**

| 工具 | 实际定位 | 裁决 |
|---|---|---|
| <Entity value="Protégé" category="software"/> | OWL 本体建模与编辑 | 暂不引入 |
| <Entity value="OWL API" category="software"/> | Java OWL 本体处理库 | 暂不引入 |
| <Entity value="Ontobee" category="software"/> | 本体浏览、查询和发布平台 | 暂不引入 |

你当前已经有自己的 JSON 本体和枚举体系。

没有必要为了使用这些工具，把它转换成 OWL 再转换回来。

将来如果 CGKB 要向外部语义网发布正式 RDF/OWL 本体，可以重新引入 Protégé 和 OWL API。它们解决的是本体工程问题，不是当前推理层的核心问题。

另外，你提到的 `owlrl2`，目前 RDFLib 生态对应的包名是 `owlrl`，但我不建议现在安装。<Cite ref="turn870793search3"/>

**C. 其他容易误选的成熟件**

| 技术 | 裁决 | 原因 |
|---|---|---|
| durabletask | 不用 | 持久化工作流编排，不等于逻辑规则引擎 |
| durable_rules | 不用 | Rete 事件规则体系 |
| GraphQL-on-Kuzu | 不用 | 增加查询接口不能解决推理语义 |
| Rtree | 不用 | Shapely 已有 STRtree |
| SQLite RTree | 不用 | 当前不需要持久化动态空间索引 |
| Spatialite | 不用 | 当前没有空间数据库服务需求 |
| Pandera | 暂不引入 | 当前不是 DataFrame 契约问题 |
| Great Expectations | 不用 | 数据质量平台过重 |
| dbt | 不用 | 当前不是 SQL 数据转换管线 |
| ProbLog | 不用 | 不需要概率逻辑 |

Rtree 和 SQLite R*Tree 都是成熟的空间索引方案，但它们的动态索引、持久化能力不是当前需要解决的问题。<Cite refs={["turn870793search5","turn793001search4"]}/>

---

### 问题 5：如果只能保留三处自写，应该是哪三处？

这是我最想给你的架构建议。

我认为必须保留三处自写，而且它们都应该是 CGKB 的领域核心。

<box border radius="lg" padding={3} gap={3}>
  <box gap={1}>
    <row align="center" justify="between">
      **自写一：Inference Semantics Kernel**
      <badge color="success">必须自写</badge>
    </row>
    负责：
    - 规则条件求值
    - min-closure
    - rule cap / source-family cap
    - LLM 的 C 级封顶
    - 缺失前提与冲突处理
    - ABSTAIN 语义

    这是 CGKB 与普通规则引擎最本质的区别。
  </box>
  <divider color="subtle"/>
  <box gap={1}>
    <row align="center" justify="between">
      **自写二：Constraint & Prohibition Gate**
      <badge color="success">必须自写</badge>
    </row>
    负责：
    - IN01–IN12 可执行检查
    - 禁推规则
    - 实体、claim、observation 的层级约束
    - 不允许的关系组合
    - 观察级与推断级的前提隔离

    这是防止推理系统产生越权结论的最后一道门。
  </box>
  <divider color="subtle"/>
  <box gap={1}>
    <row align="center" justify="between">
      **自写三：Proof & Immutable Run Ledger**
      <badge color="success">必须自写</badge>
    </row>
    负责：
    - 推导链完整记录
    - 每个前提的来源和引用
    - 规则版本与哈希
    - 输入账本哈希
    - 冻结层运行前后完整性检查
    - 输出版本和 manifest
    - ABSTAIN 原因记录

    这是保证系统可以被第三方复核、复现和追责的基础。
  </box>
</box>

其余尽量交给成熟件：

| 能力 | 交给谁 |
|---|---|
| JSON 契约 | jsonschema |
| 图遍历 | NetworkX |
| 空间运算 | Shapely / pyproj |
| JSON 规范化 | RFC 8785 |
| 哈希 | hashlib |
| HTTP | httpx |
| 缓存存储 | sqlite3 |
| 属性测试 | Hypothesis |
| 回归测试 | pytest |
| LLM 输出结构校验 | jsonschema |

GCJ-02 转换单独作为受控的空间适配器，优先采用固定版本的公开实现，不另造通用坐标转换框架。如果找不到通过独立测试的实现，就暂缓依赖它的推理规则，而不是悄悄放宽空间证据门槛。

---

## 三、我认为还有三个必须补充的架构约束

这三条不在你原来的 11 个组件表里，但我认为比选哪个库更重要。

### 约束一：必须有三值逻辑，而不是简单 True / False

你的系统不能将缺失值直接当作 False。

建议条件求值至少返回：

| 状态 | 含义 |
|---|---|
| TRUE | 前提满足 |
| FALSE | 明确不满足 |
| UNKNOWN | 前提缺失或无法判定 |

然后规则执行器统一处理：

- 必要条件 TRUE：继续。
- 必要条件 FALSE：NO_MATCH。
- 必要条件 UNKNOWN：ABSTAIN。
- 前提之间存在冲突：ABSTAIN。

特别注意，不能让 UNKNOWN 被 Python 的默认布尔转换或 JSON 字段缺省处理吞掉。

### 约束二：每个候选必须有最小支持集

每个候选判断都应能回答：

- 哪些前提是必要的？
- 哪些证据直接支持这些前提？
- 哪条规则连接了这些前提？
- 哪些封顶规则限制了最终等级？
- 删除哪个前提会使当前推导链失效？

这实际上是反事实门禁和 provenance 的共同基础。

我建议每条推导链有一个独立 `proof_id`，并且支持集与推导路径不可混淆。

### 约束三：推理结果必须与冻结账本彻底隔离

建议采用独立目录和独立输出 Schema：

```text
CGKB/
├── frozen/
│   ├── entities/
│   ├── claims/
│   ├── relations/
│   └── observations/
│
├── inference/
│   ├── spec/
│   │   ├── rule.schema.json
│   │   └── inference.schema.json
│   ├── rules/
│   ├── engine/
│   ├── constraints/
│   ├── provenance/
│   ├── tests/
│   └── runs/
│       └── r12-inference-*/
│
└── manifests/
```

推理运行时：

1. 记录冻结工件 SHA256。
2. 只读加载冻结输入。
3. 在独立输出目录执行。
4. 生成推理产物。
5. 重新计算冻结工件 SHA256。
6. 任一哈希发生变化，整个运行标记为 INVALID。
7. 对推理输出执行 Schema 和 IN01–IN12 门禁。

这里的 `INVALID` 和业务上的 `ABSTAIN` 也必须区分：前者是运行完整性失败，后者是某个判断证据不足。

---

## 四、最终建议：依赖锁定与实施顺序

<badge color="success">建议批准进入实现设计</badge>

我建议现在只增加少量依赖。

| 依赖 | 类型 | 处理 |
|---|---|---|
| jsonschema | Runtime | 已有 |
| networkx | Runtime | 已有 |
| shapely / pyproj | Runtime | 已有 |
| httpx | Runtime | 按需安装 |
| rfc8785 | Runtime | 建议引入 |
| Hypothesis | Dev | 建议安装 |
| pytest 8.4.2 | Dev | 已有 |
| sqlite3 / hashlib | 标准库 | 直接使用 |

明确不安装：

`pySHACL / owlrl / Z3 / pyDatalog / durable_rules / Soufflé / Problog / Kuzu / DVC / Great Expectations / Pandera / DiskCache`

不是说这些软件不好，而是当前没有充分的引入理由。

### 推荐实施顺序

| 阶段 | 工作 | 验收重点 |
|---|---|---|
| P0 | 推理输出契约与只读边界 | 输入哈希不变、输出不能写回冻结层 |
| P1 | Rule Registry | JSON Schema、规则版本、非法规则拒绝 |
| P2 | Deterministic Evaluator | 条件求值、min-closure、ABSTAIN |
| P3 | Constraint Gate | IN01–IN12 全部可执行 |
| P4 | Proof & Provenance | 每条候选可以完整还原 |
| P5 | Hypothesis 门禁 | 反事实、单调性、稳定性 |
| P6 | R-B / R-C | 首批工作负载 |
| P7 | LLM 通道 | 独立演示、缓存、C 级封顶、失败弃权 |

R-B 和 R-C 应先使用纯确定性推理完成基线，不要让 LLM 同时进入首批基线，否则难以区分规则设计问题和模型行为问题。

**最后，我给出一个方法论层面的判断：**

CGKB 推理层最重要的能力，不是它能推导出多少结论，而是它能够严格说明：

- 哪些结论可以推出；
- 为什么可以推出；
- 结论最多允许到什么等级；
- 哪些前提缺失；
- 哪些证据相互冲突；
- 为什么必须弃权；
- 删除前提后原来的推导是否仍然成立。

我建议把这个原则作为推理层的设计总纲：

**Evidence-constrained inference, not fact generation（证据约束推理，而非事实生成）。**

下一步最值得做的不是直接写推理代码，而是先把这三处自写核心的接口、状态机、输入输出契约和测试性质冻结下来，再进入实现。