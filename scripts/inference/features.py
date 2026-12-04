#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证据约束推理层 —— 特征提取器（纯函数，无 I/O、无副作用）。

职责：从**冻结**的 R12 实体状态账本算出每个实体的可判定特征，供规则层（rules.py）
消费。特征只做「账本里有什么」的机械归集，不做新的行政判断：

- 身份佐证（has_identity_attestation）：本体语义 —— 只有行政实体层
  （HISTORICAL_ADMIN_ENTITY / CURRENT_ADMIN_ENTITY）且存在行政单位列名类 claim
  才算身份成立；对应实体（对应关系未证明）与历史几何实体（只有几何图层证据）
  永远不成立。
- 几何状态（geometry_state）：由 claim 推导，只有三种取值
  （T02_SURFACE_ONLY / GEOMETRY_CONFLICT / NONE）。**不存在**「权威几何 / 可发布几何」
  这类状态——T02 只是几何图层证据，不是行政依据。
- 名称形式（name_forms_by_snapshot）：按快照年份归集实体名称形式，用于时间线断言。

等级序一律从 inference.grade 导入，禁止在本模块另立定义。
"""
import re

try:  # 包内导入（tests 通过 scripts/ 加入 sys.path 后按 inference.features 导入）
    from .grade import GRADE_ORDER, grade_max
except ImportError:  # pragma: no cover - 以脚本目录为 sys.path 时
    try:
        from inference.grade import GRADE_ORDER, grade_max
    except ImportError:
        from grade import GRADE_ORDER, grade_max

# 身份佐证类 predicate：行政单位/村级建制被列名或被并入后继
#
# 2026-12-04 契约更正（切片 A 实测 11≠15 触发）：`PRESENT_IN_LATEST_SNAPSHOT` 也是
# **行政名录证据**——本体定义 CURRENT_ADMIN_ENTITY = 「在最新名录中以行政单位出现」，
# 该 claim 由 D03 现势名录支撑（C 级）。缺它会让 4 个仅有现势列名佐证的
# CURRENT_ADMIN 实体（云山村|横市镇、合金村|横市镇、福胜村|雨敞坪镇、华鑫市村|道林镇）
# 被误判为「无身份佐证」，与本体层定义冲突。
IDENTITY_PREDICATES = (
    'EXISTS_AS_ADMIN_UNIT',
    'EXISTS_AS_VILLAGE_AT_2009',
    'EXISTS_AS_VILLAGE_AT_2011',
    'REPORTED_MERGED_INTO_SUCCESSOR',
    'PRESENT_IN_LATEST_SNAPSHOT',
)

# 只有这两层实体谈得上「行政身份」
IDENTITY_LAYERS = ('HISTORICAL_ADMIN_ENTITY', 'CURRENT_ADMIN_ENTITY')

# 几何冲突类 predicate
GEOMETRY_CONFLICT_PREDICATES = ('GEOMETRY_CONFLICT', 'ANCHOR_NAME_GEOMETRY_CONFLICT')

# 几何存在类 predicate（T02 面）
GEOMETRY_EXISTS_PREDICATES = ('GEOMETRY_EXISTS_IN_T02',)

# 快照观察 predicate（名称形式来源）
SNAPSHOT_PREDICATES = ('OBSERVED_IN_SNAPSHOTS',)

# 行政单位类型后缀（长后缀优先）
UNIT_TYPE_SUFFIXES = (
    '社区居委会', '居民委员会', '村民委员会', '村委会',
    '居委会', '社区', '村', '大队', '林场', '农场', '工区',
)

_YEAR_RE = re.compile(r'(?<!\d)((?:19|20)\d{2})(?!\d)')
_BARE_YEAR_RE = re.compile(r'^\s*(\d{4})\s*$')
_QUOTE_RE = re.compile(r'「([^」]+)」|“([^”]+)”|"([^"]+)"')
_NAME_SEP_RE = re.compile(r'[-－/、,，\s]+')


def _split_unit_type(name):
    """拆出「地名主干 + 行政单位类型后缀」。

    Args:
        name: 单位名称，如 '竹隐社区'。

    Returns:
        (主干, 后缀)；无已知后缀时后缀为 None。
    """
    for suffix in UNIT_TYPE_SUFFIXES:
        if name.endswith(suffix) and len(name) > len(suffix):
            return name[:-len(suffix)], suffix
    return name, None


def _extract_endpoint_year(text):
    """解析区间端点年份。

    Returns:
        (年份, 是否为纯年份)；年份为 None 表示无法解析。
    """
    if text is None:
        return None, False
    m = _BARE_YEAR_RE.match(text)
    if m:
        return int(m.group(1)), True
    years = _YEAR_RE.findall(text)
    if years:
        return int(years[0]), False
    return None, False


def extract_years(scope):
    """把 temporal_scope 解析成年份列表。

    解析规则（对同一规则保持一致）:
    - 纯年份区间 'A..B'（两端都是 4 位年份）→ 闭区间逐年展开；
    - 端点带完整日期（如 '2021-11-26..2022-06'）→ 只取端点年份，不臆造中间年；
    - 单值：'2009' → ['2009']；'≤2022-04-18' → ['2022']；'2014-2015' → ['2014','2015']；
    - 无年份信息（'未确定'）或空值 → []。

    Args:
        scope: temporal_scope 字符串（可为 None）。

    Returns:
        升序年份字符串列表。
    """
    if not scope or not isinstance(scope, str):
        return []
    text = scope.strip()
    if not text:
        return []

    if '..' in text:
        left, right = text.split('..', 1)
        ly, l_bare = _extract_endpoint_year(left)
        ry, r_bare = _extract_endpoint_year(right)
        if ly is None and ry is None:
            return []
        if ly is None:
            return [str(ry)]
        if ry is None:
            return [str(ly)]
        if l_bare and r_bare:
            if ry >= ly:
                return [str(y) for y in range(ly, ry + 1)]
            return [str(ly), str(ry)]
        return sorted({str(ly), str(ry)}, key=int)

    years = _YEAR_RE.findall(text)
    if not years:
        return []
    if len(years) == 1:
        return [years[0]]
    a, b = int(years[0]), int(years[1])
    if b >= a:
        return [str(y) for y in range(a, b + 1)]
    return sorted({years[0], years[1]}, key=int)


def _name_forms_in_statement(statement, stem):
    """从 claim statement 里找出与该实体同干的名称形式。

    只接受「主干与实体一致」的名称形式，避免把 statement 里其它地名（如邻村）
    误记成本实体的名称形式。

    Args:
        statement: claim 的 statement 文本。
        stem: 实体名称主干（如 '竹隐'）。

    Returns:
        名称形式列表（按首次出现顺序）。
    """
    if not statement or not stem:
        return []

    found = []

    def _push(candidate):
        if candidate and candidate not in found:
            found.append(candidate)

    # 1) 引号内的完整名称（可能带父级前缀，如「新港镇-竹隐村」）
    for groups in _QUOTE_RE.findall(statement):
        quoted = next((g for g in groups if g), '')
        if not quoted:
            continue
        tail = _NAME_SEP_RE.split(quoted.strip())[-1]
        if not tail:
            continue
        t_stem, t_suffix = _split_unit_type(tail)
        if t_suffix and t_stem == stem:
            _push(tail)

    # 2) 正文中「主干 + 类型后缀」的出现
    positions = []
    for suffix in UNIT_TYPE_SUFFIXES:
        token = stem + suffix
        pos = statement.find(token)
        if pos >= 0:
            positions.append((pos, -len(suffix), token))
    for _pos, _neg_len, token in sorted(positions):
        _push(token)

    return found


def _entity_name_forms(entity_key, statement):
    """该实体在一次快照观察中的名称形式。

    优先用 statement 里出现的明确村名；statement 没有明确村名时用实体键的村名部分。

    Args:
        entity_key: 实体键，如 '竹隐社区|秀峰街道'。
        statement: claim 的 statement 文本。

    Returns:
        名称形式列表（通常 0 或 1 个）。
    """
    base = entity_key.split('|')[0].strip() if entity_key else ''
    stem, _suffix = _split_unit_type(base)
    forms = _name_forms_in_statement(statement, stem)
    if forms:
        return forms
    return [base] if base else []


def _geometry_state(claims):
    """由 claim 推导几何状态。

    Returns:
        'GEOMETRY_CONFLICT' / 'T02_SURFACE_ONLY' / 'NONE'
    """
    predicates = {c.get('predicate') for c in claims}
    if predicates & set(GEOMETRY_CONFLICT_PREDICATES):
        return 'GEOMETRY_CONFLICT'
    if predicates & set(GEOMETRY_EXISTS_PREDICATES):
        return 'T02_SURFACE_ONLY'
    return 'NONE'


def extract_entity_features(ledger):
    """从冻结账本提取每个实体的可判定特征。

    Args:
        ledger: 冻结账本 JSON 解析后的对象（须含 'entities' 列表）。

    Returns:
        {entity_key: 特征字典}，特征字典键固定为：
        entity_layer / observation_status / has_identity_attestation /
        identity_claim_ids / max_claim_grade / n_claims / claim_ids /
        claim_grades / geometry_state / name_forms_by_snapshot。
    """
    out = {}
    for entity in (ledger or {}).get('entities') or []:
        entity_key = entity.get('entity_key')
        claims = entity.get('claims') or []
        layer = entity.get('entity_layer')

        identity_claims = [c for c in claims
                           if c.get('predicate') in IDENTITY_PREDICATES]
        # has_identity_attestation：可判定结论 = 行政实体层 且 存在身份类 claim；
        # 二者缺一不成立（对应实体对应关系未证明 / 几何实体只有图层证据）。
        # identity_claim_ids 只列**真正起到佐证作用**的 claim，故与
        # has_identity_attestation 同真同假（identity_claim_ids 非空 ⇔ 佐证成立）：
        # 规则层若以 identity_claim_ids 构造前提，不会误把对应实体/几何实体的
        # 身份类 claim 当成身份佐证。
        identity_claim_ids = ([c.get('claim_id') for c in identity_claims]
                              if layer in IDENTITY_LAYERS else [])
        has_identity = bool(identity_claim_ids)

        claim_grades = {}
        for c in claims:
            cid = c.get('claim_id')
            if cid is None:
                continue
            grade = c.get('administrative_evidence_grade')
            claim_grades[cid] = grade if grade in GRADE_ORDER else 'NOT_EVIDENCE'

        name_forms_by_snapshot = {}
        for c in claims:
            if c.get('predicate') not in SNAPSHOT_PREDICATES:
                continue
            forms = _entity_name_forms(entity_key, c.get('statement'))
            if not forms:
                continue
            for year in extract_years(c.get('temporal_scope')):
                bucket = name_forms_by_snapshot.setdefault(year, [])
                for form in forms:
                    if form not in bucket:
                        bucket.append(form)

        out[entity_key] = {
            'entity_layer': layer,
            'observation_status': entity.get('observation_status'),
            'has_identity_attestation': has_identity,
            'identity_claim_ids': identity_claim_ids,
            'max_claim_grade': grade_max(claim_grades.values()),
            'n_claims': len(claims),
            'claim_ids': [c.get('claim_id') for c in claims],
            'claim_grades': claim_grades,
            'geometry_state': _geometry_state(claims),
            'name_forms_by_snapshot': name_forms_by_snapshot,
            'has_name_forms': bool(name_forms_by_snapshot),
        }
    return out
