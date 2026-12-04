"""规则加载与执行（推理契约 v2）。

规则是**数据**（YAML），本模块只负责：校验规则文件、三值条件求值、组装 proof chain。

v2 契约要点（与 v1 的差异见函数注释）：

1. **三值逻辑**：条件求值为 TRUE / FALSE / UNKNOWN。特征缺失 → UNKNOWN，
   绝不被当作 False；UNKNOWN 不得被 Python 默认布尔或 JSON 缺省吞掉。
   - 单条 condition 内部按 Kleene K3 合取：任一 FALSE → FALSE；否则任一 UNKNOWN → UNKNOWN。
   - 规则层按声明顺序求值：遇到 UNKNOWN 且其位置优先于某个 TRUE 条件时，
     无法排除更高优先级档位成立 → 判 UNKNOWN_CONDITION 弃权（不输出弱结论）。
   - 无条件成立且无 UNKNOWN → NO_CONDITION_MATCHED 弃权。
2. **算子收敛**：只支持 `{k: v}`（等值）与 `{k: {in: [...]}}`（集合成员）。
   `{always: true}` 不允许出现在能产出结论的 conditions 里（schema 已拒绝）。
   禁止 eval()、动态代码执行、任意函数调用、嵌套表达式、递归规则与自由否定。
3. **推导链不合并**：同一候选可有多条独立证明路径，每条链一个 proof_id，
   各自带自己的 premise_ids / premise_grades / result_grade；禁止把多条链的
   前提合并后再算等级。
4. **min-closure 四项取最小**：min(前提等级, rule_cap, 各来源族 cap, LLM cap)；
   前提为空 → 'NOT_EVIDENCE'。等级序一律从 inference.grade 导入。

来源族 cap 从冻结账本 ledger['source_families'] 读取（family_id →
administrative_evidence_grade_cap）；账本未含 LLM_INFERENCE 时按 'C' 处理。
"""
import json
import re
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from inference.grade import GRADE_ORDER, grade_min
from inference.provenance import ENGINE_VERSION

# 规则 schema 路径：不依赖 cwd，随包定位。
RULE_SCHEMA_PATH = Path(__file__).resolve().parent / 'rule_schema.json'

# 特征字典中允许被规则条件引用的特征名（与 features 切片契约一致）。
KNOWN_FEATURES = (
    'entity_layer',
    'observation_status',
    'has_identity_attestation',
    'identity_claim_ids',
    'max_claim_grade',
    'n_claims',
    'claim_ids',
    'claim_grades',
    'geometry_state',
    'name_forms_by_snapshot',
    'has_name_forms',
)

# statement 模板保留占位符（除特征名之外）。
RESERVED_PLACEHOLDERS = (
    'entity_key',
    'entity_name',
    'predicate',
    'conclusion_grade',
    'result_grade',
    'rule_id',
    'rule_version',
    'name_years',
    'name_forms',
)

# 三值状态。
TRUE = 'TRUE'
FALSE = 'FALSE'
UNKNOWN = 'UNKNOWN'

# 弃权码（v2 契约固定取值）。
ABSTAIN_CODES = (
    'NO_CONDITION_MATCHED',
    'UNKNOWN_CONDITION',
    'PREMISE_CONFLICT',
    'MISSING_FEATURE',
)

# 同一来源族内互相矛盾的事实：一方断言行政单位存在，另一方断言在已查范围内不存在。
EXISTENCE_PREDICATES = (
    'EXISTS_AS_ADMIN_UNIT',
    'EXISTS_AS_VILLAGE_AT_2009',
    'EXISTS_AS_VILLAGE_AT_2011',
    'PRESENT_IN_LATEST_SNAPSHOT',
    'REPORTED_MERGED_INTO_SUCCESSOR',
)
NON_EXISTENCE_PREDICATES = ('NOT_LISTED_AS_ADMIN_UNIT_IN_CHECKED_SCOPE',)

# 账本未收录的 LLM 来源族等级上限。
LLM_FAMILY = 'LLM_INFERENCE'
LLM_FAMILY_CAP = 'C'

# P6 队列对象作用域：本体分层 → 正式对象（行政层）与扩展对象（对应体/几何）。
# 正式对象（15 个）必须给出确定结论或清晰弃权；扩展对象（14 个）允许运行但
# 结果单独标记 EXTENDED_SCOPE，不计入正式 15 对象的完成度。
P6_CORE_LAYERS = ('CURRENT_ADMIN_ENTITY', 'HISTORICAL_ADMIN_ENTITY')
P6_EXTENDED_LAYERS = ('CURRENT_COUNTERPART_ENTITY', 'HISTORICAL_GEOMETRY_ENTITY')


def _scope_of(entity):
    """实体作用域：行政层 = P6_CORE，其余（对应体/几何）= P6_EXTENDED。"""
    layer = (entity or {}).get('entity_layer')
    if layer in P6_CORE_LAYERS:
        return 'P6_CORE'
    return 'P6_EXTENDED'

_PLACEHOLDER_RE = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')
_SLUG_RE = re.compile(r'[^0-9A-Za-z一-鿿_-]+')


# ------------------------------------------------------------------ 加载与校验

def _load_schema():
    with open(RULE_SCHEMA_PATH, encoding='utf-8') as f:
        return json.load(f)


def _template_placeholders(template):
    return set(_PLACEHOLDER_RE.findall(template))


def _rule_feature_names(rule):
    """规则引用到的特征名：required_features ∪ 条件里的特征键。"""
    names = set(rule.get('required_features') or [])
    for cond in rule.get('conditions') or []:
        for key in (cond.get('when') or {}):
            if key != 'always':
                names.add(key)
    return names


def _validate_semantics(rule, path):
    """schema 之外的语义校验：特征名、算子、模板占位符。

    Raises:
        ValueError: 语义不合法。
    """
    prefix = f'{path}: '

    unknown = sorted(_rule_feature_names(rule) - set(KNOWN_FEATURES))
    if unknown:
        raise ValueError(f'{prefix}规则引用了未知特征名: {unknown}')

    for cond in rule.get('conditions') or []:
        for key in (cond.get('when') or {}):
            if key == 'always':
                raise ValueError(f'{prefix}conditions 中不允许 always（只能用于非推导性控制）')

    allowed = set(RESERVED_PLACEHOLDERS) | _rule_feature_names(rule)
    templates = []
    if rule.get('statement_template'):
        templates.append(('statement_template', rule['statement_template']))
    for cond in rule.get('conditions') or []:
        stmt = (cond.get('then') or {}).get('statement')
        if stmt:
            templates.append(('then.statement', stmt))
    for where, template in templates:
        bad = sorted(_template_placeholders(template) - allowed)
        if bad:
            raise ValueError(f'{prefix}{where} 含未知占位符: {bad}')


def load_rules(paths):
    """加载并校验规则文件。

    加载顺序：先 `check_schema()` 校验 schema 自身，再用 Draft202012Validator
    校验每个规则文件（显式启用 FormatChecker）。

    Args:
        paths: 规则 YAML 文件路径列表。

    Returns:
        规则字典列表（顺序与输入一致）。

    Raises:
        ValueError: 文件读取/YAML 解析失败、schema 校验失败或语义校验失败；
            错误信息含文件路径与全部 message。
    """
    schema = _load_schema()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(
        schema, format_checker=Draft202012Validator.FORMAT_CHECKER)

    rules = []
    seen_ids = {}
    for path in paths:
        p = Path(path)
        try:
            with open(p, encoding='utf-8') as f:
                rule = yaml.safe_load(f)
        except yaml.YAMLError as exc:
            raise ValueError(f'{p}: YAML 解析失败: {exc}') from exc
        if not isinstance(rule, dict):
            raise ValueError(f'{p}: 规则文件必须是映射结构，实际为 {type(rule).__name__}')

        errors = sorted(validator.iter_errors(rule), key=lambda e: list(e.path))
        if errors:
            detail = '; '.join(
                f'{".".join(str(x) for x in e.path) or "<root>"}: {e.message}' for e in errors)
            raise ValueError(f'{p}: 规则未通过 schema 校验: {detail}')

        _validate_semantics(rule, p)

        rule_id = rule['rule_id']
        if rule_id in seen_ids:
            raise ValueError(f'{p}: rule_id 重复（{rule_id} 已见于 {seen_ids[rule_id]}）')
        seen_ids[rule_id] = str(p)
        rules.append(rule)
    return rules


# ------------------------------------------------------------------ 三值条件求值

def _is_missing(value):
    """特征是否缺失：不存在、None、空容器或空串均视为缺失。

    `False` 与 `0` 是**有值**的特征（布尔/数值语义有效），不视为缺失。
    """
    if value is None:
        return True
    if isinstance(value, (dict, list, tuple, set)):
        return len(value) == 0
    if isinstance(value, str):
        return value.strip() == ''
    return False


def _operand_matches(actual, spec):
    """求值单个算子。

    Returns:
        True / False；无法判定时返回 None（UNKNOWN）。
    """
    if isinstance(spec, dict) and 'in' in spec:
        targets = spec['in']
        target_strs = {str(t) for t in targets}
        if isinstance(actual, dict):
            # 字典型特征的"成员"是其键集合。
            return bool({str(k) for k in actual} & target_strs)
        if isinstance(actual, (list, tuple, set)):
            return any(str(a) in target_strs for a in actual)
        return actual in targets
    return actual == spec


def _eval_when(when, feats):
    """对一条 condition 的 when 求值（Kleene K3 合取）。

    Returns:
        (状态, 未知特征名列表)；状态 ∈ {TRUE, FALSE, UNKNOWN}。
    """
    has_false = False
    unknown_keys = []
    for key, spec in when.items():
        if key not in feats:
            unknown_keys.append(key)
            continue
        value = feats[key]
        if _is_missing(value):
            unknown_keys.append(key)
            continue
        matched = _operand_matches(value, spec)
        if matched is None:
            unknown_keys.append(key)
            continue
        if not matched:
            has_false = True
    if has_false:
        return FALSE, unknown_keys
    if unknown_keys:
        return UNKNOWN, unknown_keys
    return TRUE, unknown_keys


# ------------------------------------------------------------------ 前提与等级

def _entity_claims(ledger, entity_key):
    for entity in (ledger or {}).get('entities') or []:
        if entity.get('entity_key') == entity_key:
            return entity.get('claims') or []
    return []


def _source_family_caps(ledger):
    """账本里的来源族 → 等级上限映射。

    账本未收录 LLM_INFERENCE 时按 'C' 处理（不另写一份来源族表）。
    """
    caps = {}
    for family in (ledger or {}).get('source_families') or []:
        fid = family.get('family_id')
        if not fid:
            continue
        cap = family.get('administrative_evidence_grade_cap')
        caps[fid] = cap if cap in GRADE_ORDER else 'NOT_EVIDENCE'
    caps.setdefault(LLM_FAMILY, LLM_FAMILY_CAP)
    return caps


def _claim_index(ledger, entity_key):
    """实体的 claim 列表与 claim_id → claim 映射。"""
    claims = _entity_claims(ledger, entity_key)
    return claims, {c.get('claim_id'): c for c in claims if c.get('claim_id')}


def _select_premises(rule, condition, entity_key, feats, ledger, by_id):
    """选出该链的前提 claim 及其等级。

    - 候选：实体全部 claim（按账本顺序）；
    - 若规则/条件声明了 premise_predicates，则只保留 predicate 在集合内的 claim；
    - 等级为 NOT_EVIDENCE 的 claim 不得被引用为前提（待核验，不得引用）。
    """
    allowed = condition.get('premise_predicates') or rule.get('premise_predicates')
    allowed_set = set(allowed) if allowed else None

    grades = dict(feats.get('claim_grades') or {})
    for cid, claim in by_id.items():
        if cid not in grades:
            grades[cid] = claim.get('administrative_evidence_grade')

    premise_ids = []
    premise_grades = {}
    for cid, claim in by_id.items():
        if allowed_set is not None and claim.get('predicate') not in allowed_set:
            continue
        grade = grades.get(cid)
        if grade not in GRADE_ORDER or grade == 'NOT_EVIDENCE':
            continue
        premise_ids.append(cid)
        premise_grades[cid] = grade
    return premise_ids, premise_grades


def _min_closure(premise_grades, rule_cap, family_caps, premise_families):
    """min-closure：min(前提等级, rule_cap, 各来源族 cap, LLM cap)。

    前提为空 → 'NOT_EVIDENCE'。
    """
    items = list(premise_grades.values())
    if rule_cap in GRADE_ORDER:
        items.append(rule_cap)
    used_families = {}
    for family in premise_families:
        cap = family_caps.get(family)
        if cap in GRADE_ORDER:
            used_families[family] = cap
    items.extend(used_families.values())
    if LLM_FAMILY in used_families:
        items.append(LLM_FAMILY_CAP)
    if not items:
        return 'NOT_EVIDENCE'
    return grade_min(items)


# ------------------------------------------------------------------ statement

def _fmt(value):
    if isinstance(value, bool):
        return '是' if value else '否'
    if value is None:
        return '无'
    return str(value)


# 从证据 id（SNAPSHOT-YYYY）抽取实际快照年份，供 RC-001 时间线陈述使用。
# 不取 temporal_scope 的 ".." 区间（会误展为连续年份），只报证据实际覆盖的年份。
def _snapshot_years(evidence_ids):
    years = []
    for ev in (evidence_ids or []):
        m = re.search(r'(\d{4})', str(ev))
        if m and m.group(1) not in years:
            years.append(m.group(1))
    return sorted(years)

def _build_context(rule, entity_key, feats, conclusion, result_grade, evidence_ids=None):
    ctx = {name: _fmt(value) for name, value in (feats or {}).items()}
    ctx.update({
        'entity_key': entity_key,
        'entity_name': entity_key.split('|')[0] if '|' in entity_key else entity_key,
        'predicate': _fmt(conclusion.get('predicate')),
        'conclusion_grade': _fmt(conclusion.get('grade')),
        'result_grade': _fmt(result_grade),
        'rule_id': _fmt(rule.get('rule_id')),
        'rule_version': _fmt(rule.get('version')),
    })
    forms = feats.get('name_forms_by_snapshot') or {}
    # RC-001 时间线只报证据实际覆盖的快照年份（from evidence_ids），
    # 不取 temporal_scope 的 ".." 区间（会误展为连续年份，如 2009..2021 → 13 年）。
    if rule.get('rule_id') == 'RC-001' and evidence_ids:
        years = _snapshot_years(evidence_ids)
    else:
        years = sorted({str(y) for y in forms})
    names = []
    for value in forms.values():
        for name in (value or []):
            if name not in names:
                names.append(name)
    ctx['name_years'] = '、'.join(years) if years else '无'
    ctx['name_forms'] = '、'.join(names) if names else '无'
    return ctx


def _render(template, ctx):
    def _sub(match):
        key = match.group(1)
        if key not in ctx:
            raise KeyError(key)
        return ctx[key]

    return _PLACEHOLDER_RE.sub(_sub, template)


# ------------------------------------------------------------------ 冲突与支持集

def _has_claim_conflict(claims):
    """claim 自带 conflicts 非空 → 前提冲突。"""
    return any(c.get('conflicts') for c in claims)


def _has_family_contradiction(claims):
    """同一来源族内同时出现"存在"与"已查范围内不存在"两类事实 → 前提冲突。"""
    by_family = {}
    for claim in claims:
        family = claim.get('source_family')
        if not family:
            continue
        by_family.setdefault(family, []).append(claim.get('predicate'))
    for predicates in by_family.values():
        has_exist = any(p in EXISTENCE_PREDICATES for p in predicates)
        has_non_exist = any(p in NON_EXISTENCE_PREDICATES for p in predicates)
        if has_exist and has_non_exist:
            return True
    return False


def _pruned_features(entity, drop_claim_id):
    """删除一个前提 claim 后重算该实体的特征（用于最小支持集判定）。"""
    from inference.features import extract_entity_features

    pruned = dict(entity)
    pruned['claims'] = [c for c in (entity.get('claims') or [])
                        if c.get('claim_id') != drop_claim_id]
    feats = extract_entity_features({'entities': [pruned]})
    return feats.get(entity.get('entity_key')) or {}


def _minimal_support(condition, entity, premise_ids):
    """最小支持集：删掉其中任一即令本链失效的 claim 子集。

    判定方式：删除该前提后重算特征，若该 condition 不再成立 → 该前提是必要的。
    """
    essential = []
    for cid in premise_ids:
        pruned_feats = _pruned_features(entity, cid)
        state, _unknown = _eval_when(condition.get('when') or {}, pruned_feats)
        if state != TRUE:
            essential.append(cid)
    return essential


# ------------------------------------------------------------------ 组装 proof chain

def _slug(entity_key):
    return _SLUG_RE.sub('_', entity_key)


def _evidence_ids(premise_ids, by_id):
    ids = []
    for cid in premise_ids:
        for ev in (by_id.get(cid) or {}).get('evidence_ids') or []:
            if ev not in ids:
                ids.append(ev)
    return ids


def _derivation_path(rule_id, predicate, premise_ids, by_id):
    path = []
    for cid in premise_ids:
        claim = by_id.get(cid) or {}
        evidences = claim.get('evidence_ids') or []
        if not evidences:
            path.append(f'规则 {rule_id} 由 {cid} 经 （无 evidence_id） 推出 {predicate}')
            continue
        for ev in evidences:
            path.append(f'规则 {rule_id} 由 {cid} 经 {ev} 推出 {predicate}')
    return path


def _abstain_chain(rule, entity_key, chain_idx, premises, premise_grades, evidence_ids,
                   reason, code, scope='P6_EXTENDED', matched_condition_id=None):
    """弃权链：无结论等级，result_grade='NOT_EVIDENCE'。"""
    return {
        'proof_id': f'PROOF-{rule["rule_id"]}-{_slug(entity_key)}-{chain_idx}',
        'candidate_id': None,
        'rule_id': rule['rule_id'],
        'rule_version': rule.get('version'),
        'premise_class': rule.get('premise_class'),
        'entity_key': entity_key,
        'decision': 'ABSTAIN',
        'abstain_code': code,
        'abstain_reason': reason,
        'premise_ids': list(premises),
        'evidence_ids': list(evidence_ids),
        'minimal_support_set': [],
        'derivation_path': [],
        'premise_grades': dict(premise_grades),
        'rule_cap': rule.get('derived_grade_cap'),
        'source_family_caps': {},
        'result_grade': 'NOT_EVIDENCE',
        'engine_version': ENGINE_VERSION,
        'conclusion': {
            'predicate': '',
            'statement': '',
            'subject_entity_key': entity_key,
            'grade': None,
        },
        'scope': scope,
        'matched_condition_id': matched_condition_id,
    }


# MUST_REMAIN_UNRESOLVED 的弃权原因（推导链证明"当前条件下不应作实体判断"）。
def _must_unresolved_reason(condition, feats):
    """从命中的 RB-001 条件推导"必须保持未决"的具体原因。"""
    when = condition.get('when') or {}
    gs = (when.get('geometry_state') or {}).get('in') or []
    if 'GEOMETRY_CONFLICT' in gs:
        return '几何冲突（名称与几何不一致，明确排除于可推断之外）'
    if (when.get('entity_layer') or {}).get('in') and 'CURRENT_COUNTERPART_ENTITY' in when['entity_layer']['in'] \
            and when.get('has_identity_attestation') is False:
        return '对应体无独立身份证据，无法确定现势对应实体'
    return '证据不足，须保持未决'

def _candidate_chain(rule, condition, entity_key, chain_idx, feats, entity, by_id,
                     premise_ids, premise_grades, family_caps,
                     matched_condition_id=None, scope='P6_EXTENDED'):
    """候选链：结论 + 推导链 + 本链独立的 min-closure 等级。

    matched_condition_id：命中的条件序号（如 cond-2），纳入链身份，
    使 rule_id + matched_condition_id + conclusion 唯一标识一条链。
    scope：P6_CORE（正式对象）/ P6_EXTENDED（扩展对象），供报告分轴。
    """
    then = condition.get('then') or {}
    predicate = then.get('predicate', '')
    conclusion_grade = then.get('grade')

    # MUST_REMAIN_UNRESOLVED 语义即"当前证据下不应作实体判断"，属弃权：
    # decision=ABSTAIN + abstain_code + abstain_reason（推导链仍保留，证明为何弃权）。
    # INFERABLE/PARTIALLY_INFERABLE 为实体判断，decision=CANDIDATE。
    if conclusion_grade == 'MUST_REMAIN_UNRESOLVED':
        decision = 'ABSTAIN'
        abstain_code = 'MUST_REMAIN_UNRESOLVED'
        abstain_reason = _must_unresolved_reason(condition, feats)
    else:
        decision = 'CANDIDATE'
        abstain_code = ''
        abstain_reason = ''

    premise_families = []
    for cid in premise_ids:
        family = (by_id.get(cid) or {}).get('source_family')
        if family and family not in premise_families:
            premise_families.append(family)

    used_family_caps = {}
    for family in premise_families:
        cap = family_caps.get(family)
        if cap in GRADE_ORDER:
            used_family_caps[family] = cap
    if LLM_FAMILY in used_family_caps:
        used_family_caps[LLM_FAMILY] = LLM_FAMILY_CAP

    result_grade = _min_closure(premise_grades, rule.get('derived_grade_cap'),
                                family_caps, premise_families)

    conclusion = {
        'predicate': predicate,
        'statement': '',
        'subject_entity_key': entity_key,
        'grade': conclusion_grade,
    }
    evidence_ids = _evidence_ids(premise_ids, by_id)
    ctx = _build_context(rule, entity_key, feats, conclusion, result_grade, evidence_ids)
    template = then.get('statement') or rule.get('statement_template')
    if template:
        conclusion['statement'] = _render(template, ctx)
    else:
        conclusion['statement'] = (
            f'{entity_key} 的 {predicate} 判定为 {conclusion_grade}（结论等级 {result_grade}）')

    candidate_id = (
        f'CAND-{rule["rule_id"]}-{_slug(entity_key)}-{predicate}-{conclusion_grade}')

    return {
        'proof_id': f'PROOF-{rule["rule_id"]}-{_slug(entity_key)}-{chain_idx}',
        'candidate_id': candidate_id,
        'rule_id': rule['rule_id'],
        'rule_version': rule.get('version'),
        'premise_class': rule.get('premise_class'),
        'entity_key': entity_key,
        'decision': decision,
        'abstain_code': abstain_code,
        'abstain_reason': abstain_reason,
        'premise_ids': list(premise_ids),
        'evidence_ids': _evidence_ids(premise_ids, by_id),
        'minimal_support_set': _minimal_support(condition, entity, premise_ids),
        'derivation_path': _derivation_path(rule['rule_id'], predicate, premise_ids, by_id),
        'premise_grades': dict(premise_grades),
        'rule_cap': rule.get('derived_grade_cap'),
        'source_family_caps': used_family_caps,
        'result_grade': result_grade,
        'engine_version': ENGINE_VERSION,
        'conclusion': conclusion,
        'matched_condition_id': matched_condition_id,
        'scope': scope,
    }


# ------------------------------------------------------------------ 执行

def apply_rule(rule, features, ledger):
    """对 `features` 里每个实体产出 proof chain（v2）。

    每个实体至少产出一条链（首匹配生效，同一实体仅一条 CANDIDATE 链）：
    - 条件成立 → 取第一个成立条件产出 CANDIDATE 链；
    - 前提冲突 / 缺特征 / UNKNOWN / 无条件匹配 → ABSTAIN 链（带 abstain_code）。

    Args:
        rule: 单条规则字典（通常来自 `load_rules`）。
        features: `{entity_key: 特征字典}`。
        ledger: 冻结账本（只读），用于取 claim 的 predicate/等级/来源族与证据 id。

    Returns:
        proof chain 列表（顺序与 `features` 的迭代顺序一致）。

    Raises:
        ValueError: rule 不是含 rule_id 的字典。
    """
    if not isinstance(rule, dict) or 'rule_id' not in rule:
        raise ValueError('rule 必须是含 rule_id 的字典')

    family_caps = _source_family_caps(ledger)
    chains = []

    for entity_key, feats in (features or {}).items():
        feats = feats or {}
        entity = None
        for candidate in (ledger or {}).get('entities') or []:
            if candidate.get('entity_key') == entity_key:
                entity = candidate
                break
        claims = (entity or {}).get('claims') or []
        by_id = {c.get('claim_id'): c for c in claims if c.get('claim_id')}
        scope = _scope_of(entity)

        # 1) 缺特征 → MISSING_FEATURE 弃权。
        missing = [name for name in (rule.get('required_features') or [])
                   if name not in feats or _is_missing(feats[name])]
        for trigger in rule.get('abstain_when') or []:
            for name in trigger.get('missing_features') or []:
                if (name not in feats or _is_missing(feats[name])) and name not in missing:
                    missing.append(name)
        if missing:
            all_ids, all_grades = _select_premises(rule, {}, entity_key, feats, ledger, by_id)
            chains.append(_abstain_chain(
                rule, entity_key, 1, all_ids, all_grades,
                _evidence_ids(all_ids, by_id),
                '缺少前提特征: ' + '、'.join(missing), 'MISSING_FEATURE', scope=scope))
            continue

        # 2) 前提冲突 → PREMISE_CONFLICT 弃权。
        if rule.get('conflicts_from_claims') and (
                _has_claim_conflict(claims) or _has_family_contradiction(claims)):
            all_ids, all_grades = _select_premises(rule, {}, entity_key, feats, ledger, by_id)
            chains.append(_abstain_chain(
                rule, entity_key, 1, all_ids, all_grades,
                _evidence_ids(all_ids, by_id),
                '前提冲突：实体 claim 带 conflicts 或同一来源族出现互相矛盾的事实',
                'PREMISE_CONFLICT', scope=scope))
            continue

        # 3) 三值求值。
        states = []
        for cond in rule.get('conditions') or []:
            state, unknown_keys = _eval_when(cond.get('when') or {}, feats)
            states.append((cond, state, unknown_keys))

        matched = [(i, c, s) for i, (c, s, _u) in enumerate(states) if s == TRUE]
        unknown_idx = [i for i, (_c, s, _u) in enumerate(states) if s == UNKNOWN]
        first_true = matched[0][0] if matched else None

        # 更高优先级档位无法判定 → 无法排除它成立 → UNKNOWN_CONDITION 弃权。
        blocking = [i for i in unknown_idx if first_true is None or i < first_true]
        if blocking:
            unknown_keys = []
            for i in blocking:
                unknown_keys.extend(states[i][2])
            all_ids, all_grades = _select_premises(rule, {}, entity_key, feats, ledger, by_id)
            chains.append(_abstain_chain(
                rule, entity_key, 1, all_ids, all_grades,
                _evidence_ids(all_ids, by_id),
                '条件求值为 UNKNOWN（缺失或不可判定的前提特征: '
                + '、'.join(sorted(set(unknown_keys))) + '）',
                'UNKNOWN_CONDITION', scope=scope))
            continue

        if not matched:
            all_ids, all_grades = _select_premises(rule, {}, entity_key, feats, ledger, by_id)
            chains.append(_abstain_chain(
                rule, entity_key, 1, all_ids, all_grades,
                _evidence_ids(all_ids, by_id),
                '无任何条件成立（全部条件求值为 FALSE）', 'NO_CONDITION_MATCHED', scope=scope))
            continue

        # 4) 首匹配生效：仅第一个成立条件产出结论链，立即终止该实体的条件求值。
        #    计划 §1.1 正文与 RB-001/RC-001 规则注释均声明"第一个匹配生效"，故判定表中的
        #    "TRUE → 继续"为文档错误，本轮以首匹配语义订正。
        #    唯一性由首匹配保证；去重由 IN14 门禁负责（清理重复工件），两者职责不同、不互相替代。
        scope = _scope_of(entity)
        chain_idx = 0
        first_cond = matched[0] if matched else None
        if first_cond is not None:
            _i, cond, _s = first_cond
            premise_ids, premise_grades = _select_premises(
                rule, cond, entity_key, feats, ledger, by_id)
            if premise_ids:
                chain_idx += 1
                chains.append(_candidate_chain(
                    rule, cond, entity_key, chain_idx, feats, entity, by_id,
                    premise_ids, premise_grades, family_caps,
                    matched_condition_id=f'cond-{_i + 1}', scope=scope))

        if chain_idx == 0:
            all_ids, all_grades = _select_premises(rule, {}, entity_key, feats, ledger, by_id)
            chains.append(_abstain_chain(
                rule, entity_key, 1, all_ids, all_grades,
                _evidence_ids(all_ids, by_id),
                '首个匹配条件无可引用的观察级前提 claim，或无条件匹配', 'NO_CONDITION_MATCHED', scope=scope))

    return chains


def coverage_summary(rule, features, ledger):
    """规则的覆盖统计（供覆盖矩阵使用）。

    Returns:
        dict：rule_id / n_entities / n_matched / n_abstained / n_no_match / n_unknown。
    """
    chains = apply_rule(rule, features, ledger)
    n_matched = sum(1 for c in chains if c.get('decision') == 'CANDIDATE')
    n_abstained = sum(1 for c in chains if c.get('decision') == 'ABSTAIN')
    n_unknown = sum(1 for c in chains if c.get('abstain_code') == 'UNKNOWN_CONDITION')
    n_no_match = sum(1 for c in chains if c.get('abstain_code') == 'NO_CONDITION_MATCHED')
    return {
        'rule_id': rule.get('rule_id'),
        'n_entities': len(features or {}),
        'n_matched': n_matched,
        'n_abstained': n_abstained,
        'n_no_match': n_no_match,
        'n_unknown': n_unknown,
        'n_chains': len(chains),
    }
