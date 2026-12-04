# CGKB 证据约束推理层 实施计划 **v2** — 2026-12-04

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在已冻结的 R12 实体/Claim/Evidence/Relation/Geometry 之上，建一层**受证据约束**的推理引擎：从既有证据推出新的候选判断，产出完整推导链、明确弃权，并在不触碰冻结层字节的前提下把结论送外部复审。

**总纲（GPT 第十一轮裁决原文）：** **Evidence-constrained inference, not fact generation（证据约束推理，而非事实生成）**。推理层最重要的能力不是能推出多少结论，而是能严格说明：哪些结论可以推出、为什么可以推出、结论最多允许到什么等级、哪些前提缺失、哪些证据冲突、为什么必须弃权、删除前提后原推导是否仍然成立。

**Tech Stack（依赖已锁定，GPT 裁决）**

| 依赖 | 类型 | 状态 |
|---|---|---|
| jsonschema 4.25.1 | Runtime | 已有 |
| networkx 3.2.1 | Runtime | 已有 |
| shapely 2.0.7 | Runtime | 已有 |
| httpx 0.28.1 | Runtime | 已有 |
| **rfc8785 0.1.4** | Runtime | **本轮新装**（JSON 规范化哈希） |
| **hypothesis 6.141.1** | Dev | **本轮新装**（属性测试） |
| pytest 8.4.2 | Dev | 已有 |
| sqlite3 / hashlib / json | 标准库 | 直接用 |
| **coordTransform** | Runtime（仅空间适配器） | **本轮新装**（GCJ-02 反算，MIT） |
| **Ornith-1.5-35B-A3B-MLX-4bit** | Runtime（推理模型，本地 oMLX） | **用户指定（2026-12-04 替换原 Qwen3.8-27B-oQ4e-mtp）** |

**明确不安装**（GPT 裁决）：pySHACL / owlrl / Z3 / pyDatalog / durable_rules / Soufflé / ProbLog / Kuzu / Neo4j / Oxigraph / DVC / Great Expectations / Pandera / DiskCache / Rtree / Spatialite / Protégé / OWL API / Ontobee / CEL / OPA-Rego / durabletask / GraphQL-on-Kuzu。
**未来再评估**：Datalog（递归/多跳闭包）、SHACL + OWL-RL（正式采用 RDF）、Z3（全局一对一分配与不可满足核心）、OPA/Rego（多系统共用策略）、DiskCache（多进程缓存）、CEL（算子扩展）。

**Architecture（v2 变更）:** 三处自写核心 + 其余成熟件：

| 自写核心 | 职责 | 为什么必须自写 |
|---|---|---|
| **① Inference Semantics Kernel** | 三值条件求值、min-closure、rule cap / source-family cap / LLM cap、冲突与缺失处理、ABSTAIN 语义 | CGKB 与通用规则引擎最本质的区别 |
| **② Constraint & Prohibition Gate** | IN01–IN14 可执行检查、禁推规则、层级约束、观察级/推断级前提隔离 | 防止推理产生越权结论的最后一道门 |
| **③ Proof & Immutable Run Ledger** | 推导链完整记录、前提引用、规则与账本哈希、冻结层前后完整性、manifest、弃权原因 | 第三方可复核、可复现、可追责 |

其余交给成熟件：JSON 契约 jsonschema / 图遍历 networkx / 空间运算 shapely+pyproj / JSON 规范化 RFC 8785 / 哈希 hashlib / HTTP httpx / 缓存 sqlite3 / 属性测试 hypothesis / 回归测试 pytest / LLM 输出校验 jsonschema。

## v1 → v2 变更表（GPT 选型裁决引起）

| # | 变更 | 来源 | 落点 |
|---|---|---|---|
| C1 | **三值逻辑**：条件求值返回 TRUE / FALSE / UNKNOWN；缺失 ≠ False | GPT 约束一 | `rules.py` 求值器 + 门禁 |
| C2 | **`always` 不得单独产结论**；无匹配 → ABSTAIN(`NO_CONDITION_MATCHED`) | GPT 组件 2 | 规则 DSL + schema |
| C3 | **算子收敛**：只保留 `{k: v}`（相等）与 `{k: {in: [...]}}`；禁 `eq`/嵌套/递归/自由否定/`eval()` | GPT 组件 2 | 规则 DSL + schema |
| C4 | **推导链不得合并**：同一候选的多条独立证明路径各自成链，各自 `proof_id` | GPT 组件 2 | 输出结构 |
| C5 | **最小支持集**：每链记录 `minimal_support_set`（删任一即令本链失效） | GPT 约束二 | 输出结构 |
| C6 | **provenance 字段扩充**（`rule_sha256` / `ledger_sha256` / `derivation_path` 与 `premise_ids` 分开 / `engine_version` / `source_family_caps` / `decision`） | GPT 组件 8 | `provenance` |
| C7 | **INVALID vs ABSTAIN 分离**：运行完整性失败 = INVALID（非业务弃权） | GPT 约束三 | 运行协议 + manifest |
| C8 | **目录隔离**：`frozen/` + `inference/{spec,rules,engine,constraints,provenance,tests,runs/}` + `manifests/` | GPT 约束三 | 目录布局 |
| C9 | **LLM 缓存键增强**：`input_ledger_sha + object_id + prompt_sha + model_artifact_sha + omlx_version + params_sha + output_schema_sha` | GPT 组件 7 | `llm_cache` |
| C10 | **LLM 失败状态机**（9 种情况 → ABSTAIN；禁止自动重试；失败不得缓存成成功） | GPT 组件 7 | `llm_claims` |
| C11 | **模型预热与推理分离**；首次加载超时须大于实测冷启动 | GPT 组件 7 | 通道探针 |
| C12 | **RFC 8785 JCS**：结构化 JSON 内容哈希用规范化序列化；manifest 同时记字节哈希与内容哈希（二者不混用） | GPT 组件 9 | manifest |
| C13 | **Hypothesis + 变形测试分工**：自写确定性扰动器（删除前提）+ Hypothesis（组合生成与反例缩减）+ pytest（固定回归） | GPT 组件 6 | 反事实门禁 |
| C14 | **GCJ-02 受控适配器**：不另造算法；固定 coordTransform 版本与许可；独立控制点 + 往返一致性测试；转换算法版本写入每条空间推导 provenance | GPT 组件 5 | 空间适配器 |
| C15 | **STRtree 等距结果须按稳定 ID 排序**（不依赖内部访问顺序） | GPT 组件 5 | 空间判定 |
| C16 | **NetworkX 定位**：运行时证据视图，每次从冻结工件重建；只找路径，不判等级 | GPT 组件 3 | `evidence_graph` |
| C17 | **JSON Schema 自校验**：`check_schema()` + 显式 `FormatChecker` | GPT 组件 1 | `rules.py` |
| C18 | **禁止概率/置信度**：排序用确定性词典序（证据等级 → 推导链完整性 → 来源族多样性 → 必要前提满足 → 冲突状态 → 规则覆盖） | GPT 问题 3 | 排序实现 + 报告措辞 |
| C19 | **实施顺序改 P0–P7**：R-B/R-C 先做**纯确定性**基线，LLM 通道独立在 P7 | GPT 四 | 任务分解 |
| C20 | 身份佐证 predicate 补 `PRESENT_IN_LATEST_SNAPSHOT`（切片 A 实测 11≠15 触发） | 本地实测 + 本体定义 | `features.py` 已改 |

---

## 一、推理契约 v2（`spec/schema-v2.yaml` 段 `observation_claim_entity_inference_model` 已追加）

### 1.1 三值条件求值

| 状态 | 含义 | 规则执行器动作 |
|---|---|---|
| TRUE | 前提满足 | 产出结论链并立即终止（条件顺序求值，第一个匹配生效）|
| FALSE | 明确不满足 | `NO_MATCH`（不产出 claim，只进覆盖矩阵） |
| UNKNOWN | 特征缺失/无法判定 | **ABSTAIN**(`UNKNOWN_CONDITION`) |

前提冲突（claims 里有 `conflicts` 非空 / 同一来源族互相矛盾）→ **ABSTAIN**(`PREMISE_CONFLICT`)。
**禁止**把 UNKNOWN 当 False，**禁止**被 Python 默认布尔或 JSON 缺省吞掉。

### 1.2 输出 = proof chain 列表

```python
{
  'proof_id': str,            # 'PROOF-<RULE_ID>-<entity_slug>-<chain_idx>'
  'candidate_id': str,        # 同一候选可有多条链
  'rule_id': str, 'rule_version': int,
  'premise_class': 'OBSERVATION' | 'INFERENCE',
  'entity_key': str,
  'decision': 'CANDIDATE' | 'ABSTAIN',
  'abstain_code': str,        # '' | NO_CONDITION_MATCHED | UNKNOWN_CONDITION
                               #   | PREMISE_CONFLICT | MISSING_FEATURE
                               #   | LLM_PREMISE_IN_OBSERVATION_RULE
  'abstain_reason': str,
  'premise_ids': [str],
  'evidence_ids': [str],
  'minimal_support_set': [str],
  'derivation_path': [str],
  'premise_grades': {claim_id: grade},
  'rule_cap': str,
  'source_family_caps': {family: cap},
  'result_grade': str,        # min-closure 结果；弃权时 'NOT_EVIDENCE'
  'engine_version': str,
}
```

`decision='CANDIDATE'` 才产出候选；`ABSTAIN` 只记录原因，不产生结论。

### 1.3 min-closure（四项取最小）

```
result_grade = min(前提等级, rule_cap, 各来源族 cap, LLM cap)
```
不适用的项不参与；前提为空 → `NOT_EVIDENCE`。等级是**序数**（A>B>C>D），禁止字符串比较。
LLM 来源族 `LLM_INFERENCE` 的 cap = `C`。

### 1.4 规则文件格式（v2）

```yaml
rule_id: RB-001
version: 1
description: 可推断性分级
premise_class: OBSERVATION
derived_grade_cap: C
required_features: [has_identity_attestation, observation_status, geometry_state, max_claim_grade]
conflicts_from_claims: true
conditions:                 # 顺序求值，第一个匹配生效
  - when: {has_identity_attestation: true, observation_status: OBSERVED_IN_LATEST_SNAPSHOT,
           geometry_state: {in: [NONE, T02_SURFACE_ONLY]}, max_claim_grade: {in: [A, B]}}
    then: {predicate: INFERABILITY_GRADE, grade: INFERABLE}
  - when: {observation_status: {in: [OBSERVED_HISTORICALLY_ONLY, OBSERVED_IN_T02_GEOMETRY_ONLY]}}
    then: {predicate: INFERABILITY_GRADE, grade: PARTIALLY_INFERABLE}
  - when: {geometry_state: {in: [GEOMETRY_CONFLICT]}}
    then: {predicate: INFERABILITY_GRADE, grade: MUST_REMAIN_UNRESOLVED}
abstain_when:
  - {missing_features: [max_claim_grade]}
```

**无任何条件匹配 → ABSTAIN(`NO_CONDITION_MATCHED`)**；`always` 不允许出现在 `conditions`。

### 1.5 运行状态分离

| 状态 | 含义 | 产物标记 |
|---|---|---|
| `VALID` | 运行完整性通过 | manifest `run_status: VALID` |
| `INVALID` | 冻结工件哈希前后不一致 / 门禁失败 / 输出不合 schema | manifest `run_status: INVALID`，**全部推理结论作废** |
| `ABSTAIN` | 单个判断证据不足 | 该 proof chain `decision: ABSTAIN`（**不影响其它判断**） |

### 1.6 provenance（每条链）

`inference_id` / `candidate_id` / `rule_id` / `rule_version` / **`rule_sha256`** / **`ledger_sha256`** / `premise_ids` / `evidence_ids` / `derivation_path` / `premise_grades` / `rule_cap` / `source_family_caps` / `result_grade` / `decision` / `abstain_reason` / **`engine_version`**。
LLM 路径追加：`llm_model` / `model_artifact_sha` / `omlx_version` / `prompt_sha256` / `request_sha256` / `response_sha256` / `params` / `llm_cache_key` / `output_schema_version` / `gcj02_adapter_version`（涉及空间时）。

### 1.7 门禁 IN01–IN14（在 v1 的 IN01–IN12 基础上新增）

| ID | 检查 | 相对 v1 |
|---|---|---|
| IN01 | 规则文件通过 schema 校验且规则集非空（+ schema 自身 `check_schema()`） | 强化 C17 |
| IN02 | 每条 chain 有非空 premises + rule_id + rule_version + proof_id | 强化 C4 |
| IN03 | 等级 min-closure（四项）成立 | 强化 C1 |
| IN04 | 账本 prohibitions 逐条检查，违反数 = 0 | 不变 |
| IN05 | premise_class 门禁未被绕过 | 不变 |
| IN06 | 弃权必须给出 abstain_reason + 合法 abstain_code | 强化 |
| IN07 | 覆盖矩阵可枚举 | 不变 |
| IN08 | 同输入两次运行 → 产物哈希一致 | 强化 C12（字节哈希 + JCS 内容哈希分别记录） |
| IN09 | 反事实：按**单条链**检查（P01–P07 属性） | 强化 C13 |
| IN10 | 冻结工件哈希运行前后不变；否则整轮 INVALID | 强化 C7 |
| IN11 | LLM 调用全部命中缓存且输出通过 schema；失败未缓存成成功 | 强化 C10 |
| IN12 | 推理未改写实体层字段 | 不变 |
| **IN13** | **三值逻辑未被吞**：UNKNOWN 不得被当作 False；缺特征必产 ABSTAIN | 新增 C1 |
| **IN14** | **推导链未合并**：同一 candidate 的多条链各自独立，premise 集合不得跨链合并 | 新增 C4 |

### 1.8 目录布局（C8）

```
/Users/mac/cgkb/
├── build-output/changsha-rural-preflight-r01/     # 冻结层（只读）
├── scripts/inference/                              # engine + constraints
├── scripts/inference/spec/rule.schema.json         # 规则契约（唯一权威）
├── rules/                                          # 规则 YAML
├── provenance/                                     # provenance 写出与校验
├── tests/                                          # pytest + hypothesis
├── build-output/r12-inference/                     # 推理产物（独立输出目录）
│   └── runs/<run_id>/                              # 每次运行一个子目录
└── manifests/                                      # manifest（字节哈希 + JCS 内容哈希）
```

运行协议（GPT 约束三）：记录冻结哈希 → 只读加载 → 独立输出目录执行 → 产出 → **重算冻结哈希** → 任一变化则整轮 `INVALID` → 对输出执行 schema + IN01–IN14。

---

## 二、任务分解（P0–P7，GPT 四的顺序）

| 阶段 | 内容 | 验收重点 |
|---|---|---|
| **P0** | 推理输出契约 + 只读边界（输出 schema、目录隔离、运行协议、INVALID 判定） | 输入哈希不变；输出不能写回冻结层 |
| **P1** | Rule Registry（`spec/rule.schema.json`、加载、`check_schema()`、FormatChecker、规则版本与哈希） | 非法规则被拒绝；schema 自校验通过 |
| **P2** | Deterministic Evaluator（三值求值、min-closure、冲突/缺失处理、ABSTAIN、proof chain 不合并） | UNKNOWN 必弃权；等级不越界；链不合并 |
| **P3** | Constraint Gate（IN01–IN14 全部可执行） | 空 ctx 全 FAIL 且列出缺键；真实 ctx 全 PASS |
| **P4** | Proof & Provenance（链账本、minimal support set、derivation_path、manifest：字节哈希 + JCS 内容哈希） | 每条候选可完整还原 |
| **P5** | Hypothesis 门禁（自写确定性扰动器 + hypothesis 组合 + 反例缩减；P01–P07 属性 + 冻结哈希全局属性） | 删前提 → 该链失效；等级单调；顺序无关 |
| **P6** | R-B / R-C **纯确定性**基线（不含 LLM）+ 覆盖矩阵 + 报告 | 15 队列对象分级与时间线断言带完整推导链 |
| **P7** | LLM 通道（独立演示：预热、缓存键、失败状态机、C 级封顶、premise_class 隔离） | 失败全弃权；缓存命中重跑零调用；重跑产物哈希一致 |

> **P6 不含 LLM**（GPT 明确要求）：先建立纯确定性基线，否则无法区分规则设计问题与模型行为问题。

---

## 三、风险与对策

| 风险 | 对策 |
|---|---|
| 推导被当事实 | min-closure（IN03）+ 禁推违反=0（IN04）+ premise_class 门禁（IN05）+ 强制弃权（IN06）+ 不写回实体层（IN12） |
| UNKNOWN 被吞成 False | IN13 专门断言；求值器返回三值而非 bool |
| 多路径证明被误判为门禁失败 | IN14 断言链不合并；反事实按单链检查 |
| LLM 幻觉进入链条 | 输出必须过 schema（IN11）+ 等级封顶 C + 只作推断级前提 + 缓存键含账本/模型/规则哈希 |
| 本机 27B 通道慢/不稳 | 预热与推理分离；按对象合并调用；失败即弃权不重试；P6 纯确定性基线不依赖 LLM |
| 无真值却报精度 | 禁概率/置信度（IN18 口径 + 报告措辞检查）；排序用确定性词典序 |
| 推理层侵入冻结层 | 只读加载 + IN10 + INVALID 机制 + 独立输出目录 |
| 规则爆炸 / 覆盖不全 | 覆盖矩阵（IN07）+ 每条规则必须有负控用例 |
| GCJ-02 自造算法 | 受控适配器：coordTransform 固定版本 + 独立控制点/往返测试 + 版本写入 provenance；测不过就暂缓依赖它的规则 |
| crosswalk 结论被读成"撤销/合并" | 输出恒 `adjudication_status=UNRESOLVED`，谓词与枚举锁死 |

## 四、明确不做

- 不做空间面推断（社区层/村层）：由 G10/G11 与 R09–R14 门禁另行裁决。
- 不做训练 / 不产出模型权重；不引入人工真值集。
- 不改冻结基线字节；不改 `spec/schema-v2.yaml` 已有段语义。
- 不把 LLM 结论写入实体层；不让 LLM 进入首批确定性基线。
- 不引入概率/置信度建模；不输出 `confidence=0.x`。
- 不在本计划内做 R13/R14 的正式裁决，只为其提供候选与推导链。
- 不引入图数据库 / 概率逻辑 / 规则引擎 / 本体编辑器（GPT 已逐项裁决）。

## 五、验收（Definition of Done）

- [ ] IN01–IN14 全部 PASS，验证产物落盘；两次运行哈希一致（字节 + JCS 内容）
- [ ] 15 队列对象的分级结论全部带完整推导链（premise / evidence / rule / cap / support set / path）
- [ ] 反事实门禁通过（删前提 → **该链**失效；等级单调；输入顺序无关）
- [ ] 冻结 6 件工件哈希运行前后不变；否则整轮 INVALID 且不产出结论
- [ ] LLM 调用全部命中缓存，失败 9 态全部 ABSTAIN，重跑零新增调用
- [ ] 报告含"能报 / 不能报"两栏，无精度/置信度措辞
- [ ] S5 复审完成并产出冻结回执
