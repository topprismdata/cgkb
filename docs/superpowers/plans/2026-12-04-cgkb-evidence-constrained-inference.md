# CGKB 证据约束推理层 实施计划 v1 — 2026-12-04

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在已冻结的 R12 实体/Claim/Evidence/Relation/Geometry 之上，建一层**受证据约束**的推理引擎：从既有证据推出新的候选判断，产出完整推导链、明确弃权，并在不触碰冻结层字节的前提下把结论送外部复审。

**Architecture:** 两层规则系统——(1) 特征提取器（纯函数，代码，有单测）从冻结账本算出每实体的可判定特征；(2) 声明式判定规则（YAML，jsonschema 校验）把特征值映射为结论。执行器产出 `inference_claim`，其行政证据等级取**前提最小值**（min-closure）且受规则 cap 与来源族 cap 双重封顶。LLM 可作为**推断级前提**参与（用户拍板），但受 premise_class 门禁：要求观察级前提的规则拒绝 LLM 前提并弃权，因此 LLM 推不出"事实"。

**Tech Stack:** Python 3（仓库既有 venv 约定见 `scripts/`）、pytest 8.4.2、jsonschema、networkx、shapely/geopandas（已有）、hypothesis（新增，走代理 `http://127.0.0.1:7897`）、**本地 oMLX 推理模型 `Qwen3.8-27B-oQ4e-mtp`**（`http://localhost:8000/v1`，apiKey `12345678`，OpenAI 兼容 `/chat/completions`；用户指定为唯一推理模型）。

## Global Constraints

- 冻结层**只读**：运行推理前后，`r12-entity-status-ledger-v3.4.json` 等 6 个冻结工件的 sha256 必须不变（IN10）。
- 推理产物一律为**新版本线** `r12-inference-*`，引用冻结账本哈希；不得写回 `entities` / `relation_status` / `observation_status`（IN12）。
- 推理产生的行政证据等级**永远不得高于**其前提的最低等级（min-closure），且受规则 cap 与来源族 cap 双重封顶（IN03）。
- 前提缺失、冲突或前提类别不满足时**必须 ABSTAIN**，不允许输出弱结论（IN06）。
- 报告与产物中**禁止**出现"精度 / 准确率 / recall@k"等口径；只允许推导链完整率、弃权率、稳定性、覆盖率、可复现性。
- 不得引入人工真值集；不得修改 `spec/schema-v2.yaml` 已有段落的语义（只**增补** `inference_model` 段）。
- LLM 只允许本地 oMLX 通道，**推理模型唯一（已于 2026-12-04 被 v2 替换为 `Ornith-1.5-35B-A3B-MLX-4bit`）= `Qwen3.8-27B-oQ4e-mtp`**；429 等硬失败**不重试**，直接置该规则为 ABSTAIN 并记录失败（沿用仓库既有 provider 纪律）。换模型视为版本变更：必须清空 LLM 缓存并重生成产物与哈希，不得混用两份缓存。
- 每条 LLM 调用必须落盘缓存（prompt / response / model / params / 哈希），推理管线重跑必须**只读缓存**，保证字节可复现（IN08、IN11）。
- 本计划为**研究计划**；不构成训练或生产授权。G10/G11 维持 PENDING。

---

## 零、已拍板的四个决定

| 分叉 | 决定 |
|---|---|
| 首批工作负载 | **R-B + R-C**：15 队列对象可推断性分级 + 时间线断言 |
| 引擎形态 | **混合 C**：规则声明自写最小可解释子集；执行/校验用成熟件 |
| LLM 位置 | **允许进 claim 链**（新增来源族 `LLM_INFERENCE`，行政等级封顶 C，且只作推断级前提） |
| S5 复审 | 照旧走 GPT 多轮复审 + 冻结回执（复用 `external-review-release-freeze` 配方） |

**对"LLM 进链"的额外闸门（因与默认建议不同而加）**：规则声明 `premise_class`（`OBSERVATION` / `INFERENCE`）。`premise_class: OBSERVATION` 的规则**拒绝**以 `LLM_INFERENCE` 族证据作为前提，命中即弃权。由此 LLM 可以参与推断链，但**不能**支撑任何"观察级事实"结论。

---

## 一、推理契约（`spec/schema-v2.yaml` 增补段）

```yaml
inference_model:
  principle: >
    推理层在冻结账本之上产出**候选判断**与**推导链**，不产出事实。
    任何推断结论的行政证据等级不得高于其前提的最低等级；前提不足即弃权。
  source_family:
    family_id: LLM_INFERENCE
    description: 本地 LLM（oMLX `Qwen3.8-27B-oQ4e-mtp`）基于限定上下文的推断产出，**非观察、非名录、非批复**
    administrative_evidence_grade_cap: C
    independence_status: NOT_VERIFIED
    provenance_fields: [llm_model, llm_cache_key, prompt_sha256, response_sha256, params]
    note: 只能作为推断级前提；被 OBSERVATION 类规则拒绝时该规则弃权
  inference_claim:
    required: [inference_id, rule_id, rule_version, premises, conclusion, evidence_ids,
               derived_grade_cap, abstain, abstain_reason]
    fields:
      inference_id: {type: string, rule: 形如 INF-<RULE>-<序号>}
      rule_id: {type: string}
      rule_version: {type: integer}
      premise_class: {enum: [OBSERVATION, INFERENCE]}
      premises:
        type: array
        items: {type: string, rule: 必须是冻结账本里存在的 claim_id 或 feature_id}
      conclusion: {predicate, statement, subject_entity_key}
      evidence_ids: {type: array, items: string}
      derived_grade_cap: {enum: [A, B, C, D]}
      derived_grade: {enum: [A, B, C, D, NOT_EVIDENCE]}
      abstain: {type: boolean}
      abstain_reason: {type: string, rule: abstain 为 true 时必须非空}
  grade_closure:
    rule: derived_grade = min(前提等级) 且 ≤ rule.derived_grade_cap 且 ≤ 来源族 cap
  prohibitions:
    - 推理结论不得写回 entity_layer / observation_status / relation_status
    - LLM 证据不得满足 premise_class=OBSERVATION 的规则前提
    - 推理产物不得声称精度、准确率或复现论文数字
    - 缺前提不得输出弱结论，必须 abstain
```

## 二、规则集

| 规则 | 任务 | 输入特征 | 输出 | premise_class |
|---|---|---|---|---|
| `RB-001` | 可推断性分级 | `has_identity_attestation` / `observation_state` / `geometry_state` / `max_claim_grade` / `n_corroborating_claims` | `INFERABILITY_GRADE ∈ {INFERABLE, PARTIALLY_INFERABLE, MUST_REMAIN_UNRESOLVED}` | OBSERVATION |
| `RC-001` | 时间线断言 | `name_forms_by_snapshot` / `t02_surface_present` / `d03_current_present` | `ADMIN_UNIT_NAME_PRESENT_AT(t)` | OBSERVATION |
| `RA-001` | 同名消歧（后续阶段） | 同名实体集合 + 面/锚点/快照 | `AMBIGUITY_RESOLUTION_CANDIDATE` | OBSERVATION |
| `RD-001` | crosswalk 候选排序（后续阶段） | crosswalk 差集条目 + 快照/父级/名称证据 | `CROSSWALK_CANDIDATE`（恒 `adjudication_status=UNRESOLVED`） | OBSERVATION |
| `RE-001` | 供给缺口归因（后续阶段） | 锚点检索结果 + 面关系 | `EVIDENCE_GAP_CHECKLIST` | OBSERVATION |
| `RL-001` | LLM 推断演示规则（S3 起） | 上述推理结论 + 限定上下文 | `LLM_INFERRED_JUDGEMENT`（封顶 C） | INFERENCE |

`RB-001` 的分级判据（写死在 YAML，代码只做计算）：

```
INFERABLE                : has_identity_attestation 且 observation_state=OBSERVED_IN_LATEST_SNAPSHOT 且 geometry_state=AVAILABLE 且 max_claim_grade ≥ B
PARTIALLY_INFERABLE      : observation_state ∈ {OBSERVED_HISTORICALLY_ONLY, OBSERVED_IN_T02_GEOMETRY_ONLY} 或 max_claim_grade ∈ {C, D}
MUST_REMAIN_UNRESOLVED   : 其余（含 entity_layer=CURRENT_COUNTERPART_ENTITY 且无独立身份证据）
```

## 三、门禁 IN01–IN12（独立验证产物 `r12-inference-validation-v1.json`）

| ID | 检查 |
|---|---|
| IN01 | 规则文件通过 `rule_schema.json`（jsonschema）校验 |
| IN02 | 每条 inference 有非空 premises + rule_id + rule_version |
| IN03 | 等级 min-closure 成立（≤ 前提最低、≤ 规则 cap、≤ 来源族 cap） |
| IN04 | 账本 `prohibitions` 逐条代码化检查，违反数 = 0 |
| IN05 | premise_class 门禁：OBSERVATION 类规则未使用 LLM_INFERENCE 前提 |
| IN06 | 前提缺失/冲突时必须 abstain 且 abstain_reason 非空 |
| IN07 | 覆盖矩阵可枚举：每规则命中/弃权/未覆盖对象数 |
| IN08 | 可复现：同输入两次运行 → 产物 sha256 一致 |
| IN09 | 反事实：对任一前提做删除/降级扰动 → 结论必须降级或转 abstain（hypothesis 属性测试） |
| IN10 | 冻结层只读：运行前后 6 个冻结工件 sha256 不变 |
| IN11 | LLM 输出符合 schema；本次运行 LLM 调用全部命中缓存（无未缓存调用） |
| IN12 | 推理产物未改写实体层：冻结账本 entities/关系/观察状态逐字段不变 |

---

## Task 0（S0）: 成熟件盘点 + 契约 + 门禁骨架

**Files:**
- Create: `scripts/inference/__init__.py`
- Create: `scripts/inference/rule_schema.json`
- Create: `scripts/inference/features.py`
- Create: `scripts/inference/rules.py`
- Create: `scripts/inference/gates.py`
- Create: `rules/rb_inferability.yaml`, `rules/rc_timeline.yaml`
- Modify: `spec/schema-v2.yaml`（**仅追加** `inference_model` 段，见上）
- Test: `tests/test_inference_features.py`, `tests/test_inference_rules.py`, `tests/test_inference_gates.py`

**Interfaces:**
- Consumes: `build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json`（只读）
- Produces:
  - `features.extract_entity_features(ledger: dict) -> dict[str, dict]`
  - `rules.load_rules(paths: list[str]) -> list[dict]`（schema 校验失败即抛）
  - `rules.apply_rule(rule: dict, features: dict, ledger: dict) -> list[dict]`（返回 inference_claim 列表）
  - `gates.run_gates(ctx: dict) -> dict`（返回 `checks` + `summary`）

- [ ] **Step 1: 写失败测试**（`tests/test_inference_features.py`）

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from inference.features import extract_entity_features


def test_identity_attestation_requires_admin_list_claim():
    ledger = {
        'entities': [{
            'entity_key': 'X村|Y镇',
            'entity_layer': 'HISTORICAL_ADMIN_ENTITY',
            'observation_status': 'OBSERVED_HISTORICALLY_ONLY',
            'claims': [{'claim_id': 'C-1', 'administrative_evidence_grade': 'B',
                        'evidence_ids': ['E-1'], 'predicate': 'EXISTS_AS_ADMIN_UNIT'}],
        }]
    }
    feats = extract_entity_features(ledger)
    assert feats['X村|Y镇']['has_identity_attestation'] is True
    assert feats['X村|Y镇']['max_claim_grade'] == 'B'


def test_geometry_only_entity_has_no_identity_attestation():
    ledger = {
        'entities': [{
            'entity_key': 'Z村|Y镇',
            'entity_layer': 'HISTORICAL_GEOMETRY_ENTITY',
            'observation_status': 'OBSERVED_IN_T02_GEOMETRY_ONLY',
            'claims': [{'claim_id': 'C-2', 'administrative_evidence_grade': 'C',
                        'evidence_ids': ['T02'], 'predicate': 'GEOMETRY_EXISTS_IN_T02'}],
        }]
    }
    feats = extract_entity_features(ledger)
    assert feats['Z村|Y镇']['has_identity_attestation'] is False
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd ~/cgkb && python3 -m pytest tests/test_inference_features.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'inference'`

- [ ] **Step 3: 实现 `scripts/inference/features.py`**

```python
"""从冻结账本提取可判定特征。纯函数，无 I/O，无副作用。"""
GRADE_ORDER = {'A': 4, 'B': 3, 'C': 2, 'D': 1, 'NOT_EVIDENCE': 0}


def _max_grade(claims):
    gs = [c.get('administrative_evidence_grade') for c in claims]
    gs = [g for g in gs if g in GRADE_ORDER]
    if not gs:
        return 'NOT_EVIDENCE'
    return max(gs, key=lambda g: GRADE_ORDER[g])


def extract_entity_features(ledger):
    out = {}
    for e in ledger.get('entities', []):
        claims = e.get('claims') or []
        admin_claims = [c for c in claims
                        if c.get('predicate') in ('EXISTS_AS_ADMIN_UNIT',
                                                  'EXISTS_AS_VILLAGE_AT_2009',
                                                  'EXISTS_AS_ADMIN_UNIT_AT_2011',
                                                  'REPORTED_MERGED_INTO_SUCCESSOR')]
        out[e['entity_key']] = {
            'entity_layer': e.get('entity_layer'),
            'observation_status': e.get('observation_status'),
            'has_identity_attestation': bool(admin_claims),
            'max_claim_grade': _max_grade(claims),
            'identity_claim_ids': [c['claim_id'] for c in admin_claims],
            'n_claims': len(claims),
            'claim_ids': [c['claim_id'] for c in claims],
            'geometry_state': ('AVAILABLE'
                               if e.get('geometry', {}).get('available') else 'UNAVAILABLE'),
        }
    return out
```

- [ ] **Step 4: 跑测试确认通过**

Run: `cd ~/cgkb && python3 -m pytest tests/test_inference_features.py -q`
Expected: PASS (2 passed)

- [ ] **Step 5: 装 hypothesis（IN09 需要）**

Run: `cd ~/cgkb && http_proxy=http://127.0.0.1:7897 https_proxy=http://127.0.0.1:7897 pip3 install hypothesis`
Expected: `Successfully installed hypothesis-x.y.z`
若代理不可用 → 记录并改用自写扰动器（见 Task 4 的降级路径），不得跳过 IN09。

- [ ] **Step 6: 写规则 schema 与两个规则文件**

`scripts/inference/rule_schema.json`（jsonschema draft 2020-12）：要求 `rule_id`、`version`、`premise_class ∈ {OBSERVATION, INFERENCE}`、`derived_grade_cap ∈ {A,B,C,D}`、`conclusion.predicate`、`conditions`（有序列表，每项 `when`（特征等值比较）+`then`（`grade` 或 `predicate`））、`abstain_when`（缺失前提列表）。

`rules/rb_inferability.yaml`：

```yaml
rule_id: RB-001
version: 1
description: 15 队列对象可推断性分级（四轴判定）
premise_class: OBSERVATION
derived_grade_cap: C
required_features: [has_identity_attestation, observation_status, geometry_state, max_claim_grade]
conditions:
  - when: {has_identity_attestation: true, observation_status: OBSERVED_IN_LATEST_SNAPSHOT,
           geometry_state: AVAILABLE, max_claim_grade: {in: [A, B]}}
    then: {predicate: INFERABILITY_GRADE, grade: INFERABLE}
  - when: {observation_status: {in: [OBSERVED_HISTORICALLY_ONLY, OBSERVED_IN_T02_GEOMETRY_ONLY]}}
    then: {predicate: INFERABILITY_GRADE, grade: PARTIALLY_INFERABLE}
  - when: {max_claim_grade: {in: [C, D]}}
    then: {predicate: INFERABILITY_GRADE, grade: PARTIALLY_INFERABLE}
  - when: {always: true}
    then: {predicate: INFERABILITY_GRADE, grade: MUST_REMAIN_UNRESOLVED}
abstain_when:
  - {missing_features: [max_claim_grade]}
```

`rules/rc_timeline.yaml`：谓词 `ADMIN_UNIT_NAME_PRESENT_AT`，条件基于 `name_forms_by_snapshot` 特征；`premise_class: OBSERVATION`。

- [ ] **Step 7: 写 `scripts/inference/rules.py`（加载 + 校验 + 执行）**

```python
"""规则加载与执行。规则是数据，代码只负责校验与条件求值。"""
import json
import yaml
from jsonschema import Draft202012Validator

from inference.features import GRADE_ORDER


def load_rules(paths):
    schema = json.load(open(RULE_SCHEMA_PATH, encoding='utf-8'))
    validator = Draft202012Validator(schema)
    rules = []
    for p in paths:
        with open(p, encoding='utf-8') as f:
            rule = yaml.safe_load(f)
        errs = sorted(validator.iter_errors(rule), key=lambda e: e.path)
        if errs:
            raise ValueError(f'{p}: ' + '; '.join(e.message for e in errs))
        rules.append(rule)
    return rules


def _match(cond, feats):
    for k, v in cond.items():
        if k == 'always':
            continue
        actual = feats.get(k)
        if isinstance(v, dict):
            if 'in' in v:
                if actual not in v['in']:
                    return False
            elif 'eq' in v:
                if actual != v['eq']:
                    return False
        elif actual != v:
            return False
    return True


def apply_rule(rule, features, ledger):
    """返回该规则对每个实体的 inference_claim 列表（含 abstain 项）。"""
    claims, abstain = [], []
    for entity_key, feats in features.items():
        missing = [f for f in rule.get('required_features', []) if f not in feats]
        if missing:
            abstain.append(_abstain_claim(rule, entity_key, missing))
            continue
        for cond in rule['conditions']:
            if _match(cond['when'], feats):
                claims.append(_make_claim(rule, entity_key, feats, cond['then']))
                break
        else:
            abstain.append(_abstain_claim(rule, entity_key, ['no_condition_matched']))
    return claims + abstain
```

- [ ] **Step 8: 写 `tests/test_inference_rules.py`（三条关键行为）**

```python
def test_rule_file_fails_schema_on_bad_premise_class(tmp_path):
    bad = tmp_path / 'bad.yaml'
    bad.write_text('rule_id: X\nversion: 1\npremise_class: WHATEVER\n', encoding='utf-8')
    with pytest.raises(ValueError):
        load_rules([str(bad)])


def test_missing_feature_produces_abstain_not_conclusion():
    rule = {'rule_id': 'T-1', 'version': 1, 'premise_class': 'OBSERVATION',
            'derived_grade_cap': 'C', 'required_features': ['max_claim_grade'],
            'conditions': [{'when': {'always': True},
                            'then': {'predicate': 'P', 'grade': 'G'}}],
            'abstain_when': []}
    out = apply_rule(rule, {'A|镇': {'observation_status': 'X'}}, {})
    assert out[0]['abstain'] is True
    assert out[0]['abstain_reason']


def test_grade_is_capped_by_lowest_premise():
    # 由 features 的 max_claim_grade 与规则 cap 共同决定，min-closure 不允许升格
    rule = {'rule_id': 'T-2', 'version': 1, 'premise_class': 'OBSERVATION',
            'derived_grade_cap': 'C', 'required_features': ['max_claim_grade'],
            'conditions': [{'when': {'always': True},
                            'then': {'predicate': 'P', 'grade': 'G'}}],
            'abstain_when': []}
    out = apply_rule(rule, {'A|镇': {'max_claim_grade': 'D'}}, {})
    assert out[0]['derived_grade'] == 'D'   # 不得高于前提最低等级
```

- [ ] **Step 9: 跑 Task 0 的全部测试**

Run: `cd ~/cgkb && python3 -m pytest tests/test_inference_features.py tests/test_inference_rules.py -q`
Expected: PASS

- [ ] **Step 10: 提交**

```bash
cd ~/cgkb && git add scripts/inference rules tests spec/schema-v2.yaml
git commit -m "feat(inference): S0 推理契约 + 特征提取器 + 规则加载执行 + 门禁骨架"
```

> 注：若 `~/cgkb` 不是 git 仓库（当前 `git status` 报 not a git repository），改为在 `reports/L-a-DECISIONS-LOG.md` 追加"版本记录"并在会话中口头交付，**不得**为了提交而擅自 `git init`。

---

## Task 1（S1）: 推理内核 + 推导账本

**Files:**
- Create: `scripts/inference/build_inference.py`（主入口）
- Create: `scripts/inference/llm_claims.py`（S3 再实现，S1 先留接口）
- Modify: `scripts/inference/gates.py`（IN01–IN12 全部实现）
- Create: `scripts/inference/llm_cache.py`（缓存读写，纯文件）
- Test: `tests/test_inference_gates.py`, `tests/test_inference_llm_cache.py`

**Interfaces:**
- Consumes: `features.extract_entity_features`, `rules.load_rules`, `rules.apply_rule`
- Produces:
  - `build_inference.build(frozen_ledger_path, rule_paths, outdir) -> dict`（返回各产物路径与摘要）
  - 产物：`r12-inference-claims-v1.json`、`r12-inference-abstentions-v1.json`、`r12-inference-coverage-matrix-v1.json`、`r12-inference-validation-v1.json`、`r12-inference-content-digest-v1.json`

- [ ] **Step 1: 写失败测试**（`tests/test_inference_gates.py`）

```python
def test_in03_rejects_grade_above_premise_minimum():
    ctx = {'claims': [{'inference_id': 'I-1', 'derived_grade': 'B',
                        'premises': ['C-D'], 'derived_grade_cap': 'C',
                        'premise_grades': {'C-D': 'D'}}]}
    res = run_gates(ctx)
    assert res['summary']['failed_check_ids'] == ['IN03']


def test_in05_blocks_llm_premise_in_observation_rule():
    ctx = {'claims': [{'inference_id': 'I-2', 'abstain': False,
                        'premise_class': 'OBSERVATION',
                        'premises': ['LLM-RUN-1'],
                        'premise_evidence_families': {'LLM-RUN-1': 'LLM_INFERENCE'}}]}
    res = run_gates(ctx)
    assert 'IN05' in res['summary']['failed_check_ids']
```

- [ ] **Step 2: 跑测试确认失败**：`python3 -m pytest tests/test_inference_gates.py -q` → FAIL（`run_gates` 未定义）

- [ ] **Step 3: 实现 `gates.run_gates`**：12 条断言逐条实现，输出统一结构

```python
def run_gates(ctx):
    checks = []

    def add(cid, desc, ok, detail):
        checks.append({'check_id': cid, 'description': desc,
                       'status': 'PASS' if ok else 'FAIL', 'detail': detail})

    claims = ctx.get('claims', [])
    # IN01 规则 schema：加载阶段已校验，这里断言规则集合非空且有 schema 校验记录
    add('IN01', '规则文件通过 schema 校验', bool(ctx.get('rules_schema_valid')),
        {'n_rules': len(ctx.get('rules', []))})
    # IN02 premises 非空
    bad = [c['inference_id'] for c in claims
           if not c.get('premises') or not c.get('rule_id') or c.get('rule_version') is None]
    add('IN02', '每条 inference 有非空 premises + rule_id + rule_version', not bad, {'violations': bad})
    # IN03 等级 min-closure
    bad3 = [c['inference_id'] for c in claims
            if c.get('derived_grade') and GRADE_ORDER[c['derived_grade']] >
               GRADE_ORDER[min(c['premise_grades'].values(), key=lambda g: GRADE_ORDER[g])]
            or (c.get('derived_grade') and c['derived_grade'] != 'NOT_EVIDENCE'
                and GRADE_ORDER[c['derived_grade']] > GRADE_ORDER[c['derived_grade_cap']])]
    add('IN03', '等级 min-closure 且不超过规则 cap', not bad3, {'violations': bad3})
    # IN04 禁推违反
    add('IN04', '账本 prohibitions 违反数 = 0', ctx.get('prohibition_violations') == [],
        {'violations': ctx.get('prohibition_violations', [])})
    # IN05 premise_class 门禁
    bad5 = [c['inference_id'] for c in claims
            if c.get('premise_class') == 'OBSERVATION'
            and any(f == 'LLM_INFERENCE' for f in c.get('premise_evidence_families', {}).values())]
    add('IN05', 'OBSERVATION 类规则未使用 LLM_INFERENCE 前提', not bad5, {'violations': bad5})
    # IN06 abstain 完整性
    bad6 = [c['inference_id'] for c in claims
            if c.get('abstain') and not c.get('abstain_reason')]
    add('IN06', '弃权必须给出 abstain_reason', not bad6, {'violations': bad6})
    # IN07 覆盖矩阵
    add('IN07', '覆盖矩阵可枚举', isinstance(ctx.get('coverage_matrix'), list)
        and len(ctx['coverage_matrix']) > 0, {'n_rules': len(ctx.get('coverage_matrix', []))})
    # IN08 可复现（由外部两次运行比对写入）
    add('IN08', '同输入两次运行产物哈希一致', ctx.get('reproducible') is True,
        {'run1': ctx.get('run1_digest'), 'run2': ctx.get('run2_digest')})
    # IN09 反事实
    add('IN09', '删除任一前提后结论降级或转弃权', ctx.get('counterfactual_ok') is True,
        ctx.get('counterfactual_detail', {}))
    # IN10 冻结层只读
    add('IN10', '冻结工件哈希运行前后不变', ctx.get('frozen_unchanged') is True,
        {'before': ctx.get('frozen_before'), 'after': ctx.get('frozen_after')})
    # IN11 LLM 调用全命中缓存
    add('IN11', 'LLM 调用全部命中缓存且输出合规', ctx.get('llm_cache_ok') is True,
        ctx.get('llm_detail', {}))
    # IN12 未改写实体层
    add('IN12', '推理未改写实体层字段', ctx.get('entity_layer_unchanged') is True,
        {'n_entities': ctx.get('n_entities')})

    return {'checks': checks,
            'summary': {'n_checks': len(checks),
                        'pass': sum(1 for c in checks if c['status'] == 'PASS'),
                        'fail': sum(1 for c in checks if c['status'] == 'FAIL'),
                        'failed_check_ids': [c['check_id'] for c in checks
                                            if c['status'] == 'FAIL']}}
```

- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 实现 `build_inference.build`**：读冻结账本 → 提特征 → 跑规则 → 分装 claims/abstentions/coverage → 调 `run_gates` → 写 5 个产物 + 内容指纹（排除元数据字段，复用冻结线做法）
- [ ] **Step 6: 实现 `llm_cache.py`**：`cache_key = sha256(model + params + prompt)`；`get(key)` 返回缓存或 None；`put(key, payload)` 写 `build-output/.../llm-cache/<key>.json`
- [ ] **Step 7: 跑 S1 全量**：`python3 scripts/inference/build_inference.py && python3 -m pytest tests/test_inference_*.py -q` → PASS，产物落盘
- [ ] **Step 8: 提交**

## Task 2（S2）: R-B + R-C 首批规则跑通

**Files:**
- Modify: `rules/rb_inferability.yaml`, `rules/rc_timeline.yaml`（补 `abstain_when` 与谓词细节）
- Create: `scripts/inference/rc_timeline.py`（时间线断言的特征提取：从快照 claim 计算 `name_forms_by_snapshot`）
- Test: `tests/test_inference_rc_timeline.py`
- 报告: `reports/CGKB-INFERENCE-LAYER-20261204.md`（第一版）

- [ ] **Step 1: 写失败测试**（`tests/test_inference_rc_timeline.py`）

```python
def test_name_present_only_in_2019_snapshot_is_not_present_in_latest():
    feats = {'name_forms_by_snapshot': {'2019': ['云山村'], '2025': []}}
    assert presence_at(feats, '2025') is False
    assert presence_at(feats, '2019') is True


def test_timeline_assertion_cannot_claim_abolition():
    # 时间线断言只能产出"该名称形式在 t 出现"，不得产出撤销事件
    out = build_timeline_claims({'云山村|官渡镇': feats}, premise_grades={'C-YS-05': 'C'})
    assert all(o['conclusion']['predicate'] == 'ADMIN_UNIT_NAME_PRESENT_AT' for o in out)
    assert all('abolish' not in o['conclusion']['predicate'].lower() for o in out)
```

- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 `rc_timeline.py`**（从账本 claim 的 `temporal_scope` + `temporal_state` 提取快照出现事实）
- [ ] **Step 4: 跑测试确认通过**
- [ ] **Step 5: 跑 `build_inference.py`**，产出 15 队列对象的分级与时间线断言；写报告第一版（必含"能报/不能报"两栏：推导链完整率、弃权率、覆盖矩阵；**不得**出现精度口径）
- [ ] **Step 6: 反事实门禁落地**（IN09）：对每个 inference 逐条删除前提重跑，断言结论降级或转 abstain
- [ ] **Step 7: 提交**

## Task 3（S3）: LLM 推断通道（RL-001）

**Files:**
- Create: `scripts/inference/llm_claims.py`
- Create: `rules/rl_llm_inference.yaml`
- Test: `tests/test_inference_llm_claims.py`

- [ ] **Step 0: 通道探针 + 延迟基线**

```bash
cd ~/cgkb && python3 - <<'PY'
import json, time, urllib.request
req = urllib.request.Request(
    'http://localhost:8000/v1/chat/completions',
    data=json.dumps({'model': 'Qwen3.8-27B-oQ4e-mtp',
                      'messages': [{'role': 'user', 'content': '只回答 JSON: {"ok":true}'}],
                      'temperature': 0, 'max_tokens': 32}).encode(),
    headers={'Authorization': 'Bearer 12345678', 'Content-Type': 'application/json'})
t0 = time.time()
print(json.loads(urllib.request.urlopen(req, timeout=120).read())['choices'][0]['message']['content'])
print('latency_s', round(time.time() - t0, 2))
PY
```
Expected: 打印 `{"ok":true}` 与单次延迟秒数。**延迟基线写进报告**（用于估算 15 队列 × 规则的批次成本与是否需要分批）。
若探针失败：记录失败原因（连接拒绝 / 鉴权 / 超时），**不得**改用其他模型或云端 API；按"通道不可用"处理，LLM 规则全部弃权，其余规则照常交付。

- [ ] **Step 1: 写失败测试**

```python
def test_llm_output_must_match_schema_or_abstain():
    out = parse_llm_output('not json at all')
    assert out['abstain'] is True
    assert out['abstain_reason']


def test_llm_claim_grade_is_capped_at_c():
    out = make_llm_claim(premise_grades={'C-1': 'C'}, cap='C')
    assert out['derived_grade'] == 'C'


def test_llm_premise_cannot_satisfy_observation_rule():
    ok = check_premise_class(rule_premise_class='OBSERVATION',
                             premise_families={'LLM-RUN-1': 'LLM_INFERENCE'})
    assert ok is False


def test_llm_claim_records_model_and_prompt_hash():
    out = make_llm_claim(premise_grades={'C-1': 'C'}, cap='C',
                          llm_model='Qwen3.8-27B-oQ4e-mtp',
                          prompt_sha256='a' * 64, cache_key='b' * 64)
    assert out['llm_model'] == 'Qwen3.8-27B-oQ4e-mtp'
    assert out['prompt_sha256'] == 'a' * 64
    assert out['llm_cache_key'] == 'b' * 64
```

- [ ] **Step 2: 跑测试确认失败**
- [ ] **Step 3: 实现 `llm_claims.py`**：`call_llm(prompt, model='Qwen3.8-27B-oQ4e-mtp', temperature=0, seed=1234, max_tokens=2048)` → 先查缓存；未命中则调 `http://localhost:8000/v1/chat/completions`（apiKey `12345678`）；**429 等硬失败不重试**，直接返回 abstain；输出必须过 jsonschema，否则 abstain；每条结果记录 `llm_model` / `llm_cache_key` / `prompt_sha256` / `response_sha256` / `params`
- [ ] **Step 4: 跑测试确认通过**（测试中不真调 LLM：用缓存桩）
- [ ] **Step 5: 实现 `rl_llm_inference.yaml`**（`premise_class: INFERENCE`，`derived_grade_cap: C`）

  **调用合并纪律**：27B 模型在本机的单次调用延迟高（模型加载 + 生成），因此 LLM 调用必须**按对象合并**——一次请求覆盖该对象的全部规则与全部前提，返回一个 JSON 对象（`{rule_id: {conclusion, evidence_ids, reason}}`），**禁止**每个 (对象 × 规则) 各调一次。调用总数上限写入运行日志，超限即中止该批次并把未完成项置 ABSTAIN。
  **冷启动处置**：首次调用可能因权重加载耗时数分钟；探针超时**不等于**通道不可用。判定规则：探针失败后允许一次**延长超时（600s）**的重试，仍失败才按"通道不可用"处理，并在报告写明失败原因与耗时。
- [ ] **Step 6: 真跑一次**：`python3 scripts/inference/build_inference.py` → 观察 LLM 缓存目录生成、产物可复现（第二次运行 LLM 调用数 = 0）
- [ ] **Step 7: 提交**

## Task 4（S4）: R-A / R-D / R-E + 覆盖率与可复现收口

**Files:**
- Create: `rules/ra_ambiguity.yaml`, `rules/rd_crosswalk.yaml`, `rules/re_evidence_gap.yaml`
- Modify: `scripts/inference/build_inference.py`（加入 crosswalk 输入）
- Test: `tests/test_inference_crosswalk.py`, `tests/test_inference_ambiguity.py`
- 报告: `reports/CGKB-INFERENCE-LAYER-20261204.md`（终版）

- [ ] **Step 1: 写失败测试**（crosswalk 候选恒为 UNRESOLVED）

```python
def test_crosswalk_candidates_never_assert_administrative_fact():
    out = build_crosswalk_candidates(sample_pairs)
    for o in out:
        assert o['adjudication_status'] == 'UNRESOLVED'
        assert o['conclusion']['predicate'] == 'CROSSWALK_CANDIDATE'
```

- [ ] **Step 2–4: 实现 R-D / R-A / R-E 规则与特征，跑测试通过**
- [ ] **Step 5: 覆盖矩阵产物**：列出每个规则 × 每个队列对象的结论/弃权/未覆盖
- [ ] **Step 6: 可复现门禁**：连续跑两次，比对 5 个产物 sha256（IN08）
- [ ] **Step 7: 报告终版**：含"能报 / 不能报"栏、覆盖率、弃权率、冻结层未变证明（IN10）、LLM 缓存命中证明（IN11）
- [ ] **Step 8: 提交**

## Task 5（S5）: 外部复审 → 冻结

**Files:**
- Create: `kb/jd/reviews/20261204-sent-package-inference-layer.md`（投送包）
- Create: `kb/jd/reviews/20261204-gpt-review-inference-layer.md`（评审原文）
- Create: `build-output/changsha-rural-preflight-r01/r12-inference-freeze-receipt-v1.json`
- Modify: `reports/L-a-DECISIONS-LOG.md`（追加勘误块）、`reports/R03-STATUS-20261203.md`（追加版本行）

- [ ] **Step 1: 组投送包**：契约、规则文件、12 门禁结果、产物哈希、开放项、已知的"LLM 进链"风险自陈
- [ ] **Step 2: 投送 GPT**（沿用 `external-review-release-freeze` 配方：每轮只改它点名的项；旧版本保留为历史底账；新增发布级门禁 IN13+ 若被要求）
- [ ] **Step 3: 每轮回复分类 P0/P1/P2 + 表述问题，分开记录；改动只新建版本文件**
- [ ] **Step 4: 冻结回执**（独立文件，不改被冻结字节）：裁决原文、冻结工件路径+sha256、验证状态、内容指纹、授权边界（研究筛查快照 FROZEN / 训练 CLOSED / 生产 CLOSED / G10-G11 PENDING）、复审链、重开条件、仍开放项
- [ ] **Step 5: 勘误 + 状态 + 闭环报告**三处落库
- [ ] **Step 6: 收尾核对**（照 `external-review-release-freeze` 收尾清单 8 条）

---

## 风险与对策

| 风险 | 对策 |
|---|---|
| 推导被当事实 | min-closure（IN03）+ 禁推违反=0（IN04）+ premise_class 门禁（IN05）+ 强制弃权（IN06）+ 产物只进 inference 层（IN12） |
| LLM 幻觉进入链条 | 输出必须过 schema，否则弃权；等级封顶 C；缓存可回放；OBSERVATION 类规则拒用 LLM 前提 |
| 规则爆炸 / 覆盖不全 | 覆盖矩阵（IN07）+ 每条规则必须有负控用例 |
| crosswalk 结论被读成"撤销/合并" | 输出恒 `adjudication_status=UNRESOLVED`，谓词与枚举锁死（RC/D 门禁） |
| 无真值却报精度 | 报告模板"能报/不能报"两栏 + 措辞检查（禁止精度类词汇） |
| 推理层侵入冻结层 | 冻结层只读 + IN10 + IN12 |
| LLM 通道不稳 | 本地 oMLX（免费无限额）+ 缓存 + 失败即弃权不重试 + 调用按对象合并（控调用数） |
| 27B 模型冷启动/延迟高 | 探针允许一次 600s 延长重试；缓存后重跑零调用；调用总数上限与中止即弃权 |

## 明确不做

- 不做空间面推断（社区层/村层）：由 G10/G11 与 R09–R14 门禁另行裁决。
- 不做训练 / 不产出模型权重；不引入人工真值集。
- 不改冻结基线字节；不改 `spec/schema-v2.yaml` 已有段语义。
- 不用 LLM 判定"事实"、不把 LLM 结论写入实体层。
- 不在本计划内做 R13/R14 的正式裁决，只为其提供候选与推导链。

## 验收（Definition of Done）

- [ ] IN01–IN12 全部 PASS，验证产物落盘且哈希可复现
- [ ] 15 队列对象的分级结论全部带推导链；每个结论可回溯到 claim_id + rule_id + evidence_ids
- [ ] 反事实门禁通过（删前提 → 降级或弃权）
- [ ] 冻结 6 件工件哈希运行前后不变
- [ ] LLM 调用全部命中缓存，管线重跑零新增调用
- [ ] 报告含"能报 / 不能报"栏，无精度类措辞
- [ ] S5 复审完成并产出冻结回执
