"""推理层门禁 IN01–IN12。

把"人工核对"变成 12 条编号代码断言：每条门禁只读 ``ctx``，
不触碰冻结账本、不访问网络、不产生副作用。

门禁语义：
- 任何**无法证明**的项一律判 FAIL（缺 ctx 键 → ``detail['missing_context_key']``）；
- 等级比较一律走 :mod:`inference.grade`（等级序的唯一权威定义处），本模块不另立序数定义；
- ``abstain=True`` 的推理条目豁免等级检查（IN03），但仍受 IN06 约束。
"""

from inference.grade import GRADE_ORDER, grade_le, grade_min


# 12 条门禁的编号与说明（顺序即报告顺序）。
CHECK_DESCRIPTIONS = {
    'IN01': '规则文件通过 schema 校验且规则集非空',
    'IN02': '每条 inference 有非空 premises、rule_id、rule_version',
    'IN03': '等级 min-closure 成立（≤ 前提最低等级且 ≤ 规则 cap）',
    'IN04': '禁推违反数为 0',
    'IN05': 'premise_class 门禁：OBSERVATION 类规则未使用 LLM_INFERENCE 前提',
    'IN06': '弃权条目必须有非空 abstain_reason，未弃权条目必须为空串',
    'IN07': '覆盖矩阵可枚举（每规则含 rule_id / n_matched / n_abstained）',
    'IN08': '可复现：同输入两次运行产物哈希一致',
    'IN09': '反事实扰动检查通过',
    'IN10': '冻结层只读：运行前后冻结工件 sha256 不变',
    'IN11': 'LLM 调用全部命中缓存且输出合规',
    'IN12': '推理产物未改写实体层（entity_layer / 关系 / 观察状态逐字段不变）',
    'IN13': '三值逻辑未被吞：UNKNOWN 不得被当作 FALSE；缺特征必须产 ABSTAIN',
    'IN14': '推导链未合并：proof_id 唯一，同候选的多条链各自独立（前提集合不得跨链合并）',
}

CHECK_IDS = tuple(f'IN{i:02d}' for i in range(1, 15))

# 各门禁依赖的 ctx 键（按检查顺序取第一个缺失者作为 missing_context_key）。
_REQUIRED_KEYS = {
    'IN01': ('rules_schema_valid', 'rules'),
    'IN02': ('claims',),
    'IN03': ('claims',),
    'IN04': ('prohibition_violations',),
    'IN05': ('claims',),
    'IN06': ('claims',),
    'IN07': ('coverage_matrix',),
    'IN08': ('reproducible', 'run1_digest', 'run2_digest'),
    'IN09': ('counterfactual_ok',),
    'IN10': ('frozen_unchanged', 'frozen_before', 'frozen_after'),
    'IN11': ('llm_cache_ok',),
    'IN12': ('entity_layer_unchanged',),
    'IN13': ('tri_state_ok',),
    'IN14': ('chains_not_merged',),
}


def _first_missing(ctx, keys):
    """返回第一个在 ctx 中缺失（或值为 None）的键名；全部存在则返回 None。"""
    for key in keys:
        if key not in ctx or ctx[key] is None:
            return key
    return None


def _derived_grade(claim):
    """取结论等级：v2 用 result_grade，v1 用 derived_grade。"""
    g = claim.get('result_grade')
    if g is None:
        g = claim.get('derived_grade')
    return g


def _is_abstained(claim):
    """是否弃权：v2 用 decision=='ABSTAIN'，v1 用 abstain=True。"""
    if claim.get('decision') is not None:
        return claim.get('decision') == 'ABSTAIN'
    return bool(claim.get('abstain'))


def _premise_ids(claim):
    """取前提 id 列表：v2 用 premise_ids，v1 用 premises。"""
    return list(claim.get('premise_ids') or claim.get('premises') or [])


def _claim_premise_grades(claim):
    """取该 claim 前提对应的证据等级列表。

    只认 ``premises`` 中列出的前提 id；前提缺等级时返回空列表（由调用方判违规）。
    """
    premise_grades = claim.get('premise_grades') or {}
    grades = []
    for pid in _premise_ids(claim):
        g = premise_grades.get(pid)
        if g is not None:
            grades.append(g)
    return grades


def _check_in02(claims):
    """IN02：每条 CANDIDATE 结论有非空 premises、rule_id、rule_version。

    ABSTAIN 条目以无前提（缺特征/冲突/无条件匹配）收场属正常，豁免。
    """
    violations = []
    for claim in claims:
        if not isinstance(claim, dict):
            violations.append({'inference_id': None, 'reason': 'claim_not_dict'})
            continue
        if _is_abstained(claim):
            continue
        iid = claim.get('inference_id')
        if not _premise_ids(claim):
            violations.append({'inference_id': iid, 'reason': 'empty_premises'})
        if not claim.get('rule_id'):
            violations.append({'inference_id': iid, 'reason': 'empty_rule_id'})
        if claim.get('rule_version') is None:
            violations.append({'inference_id': iid, 'reason': 'missing_rule_version'})
    return not violations, {'n_claims': len(claims), 'violations': violations}


def _check_in03(claims):
    """IN03：等级 min-closure（≤ 前提最低等级且 ≤ 规则 cap）；弃权条目豁免。"""
    violations = []
    n_checked = 0
    for claim in claims:
        if not isinstance(claim, dict):
            violations.append({'inference_id': None, 'reason': 'claim_not_dict'})
            continue
        if _is_abstained(claim):
            continue  # 弃权条目不产出结论等级，豁免等级检查
        n_checked += 1
        iid = claim.get('proof_id') or claim.get('inference_id')
        derived = _derived_grade(claim)
        cap = claim.get('rule_cap')
        if cap is None:
            cap = claim.get('derived_grade_cap')
        grades = _claim_premise_grades(claim)
        if derived not in GRADE_ORDER:
            violations.append({'inference_id': iid, 'reason': 'invalid_derived_grade',
                               'derived_grade': derived})
            continue
        if not grades:
            violations.append({'inference_id': iid, 'reason': 'missing_premise_grades',
                               'derived_grade': derived})
            continue
        floor = grade_min(grades)
        if not grade_le(derived, floor):
            violations.append({'inference_id': iid, 'reason': 'above_premise_min_grade',
                               'derived_grade': derived, 'premise_min_grade': floor})
        if cap is None:
            violations.append({'inference_id': iid, 'reason': 'missing_derived_grade_cap',
                               'derived_grade': derived})
        elif cap not in GRADE_ORDER:
            violations.append({'inference_id': iid, 'reason': 'invalid_derived_grade_cap',
                               'derived_grade_cap': cap})
        elif not grade_le(derived, cap):
            violations.append({'inference_id': iid, 'reason': 'above_derived_grade_cap',
                               'derived_grade': derived, 'derived_grade_cap': cap})
    return not violations, {'n_claims': len(claims), 'n_grade_checked': n_checked,
                             'violations': violations}


def _check_in05(claims):
    """IN05：OBSERVATION 类规则不得使用 LLM_INFERENCE 族前提。"""
    violations = []
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        if claim.get('premise_class') != 'OBSERVATION':
            continue
        families = claim.get('premise_evidence_families') or {}
        for pid in _premise_ids(claim):
            if families.get(pid) == 'LLM_INFERENCE':
                violations.append({'inference_id': claim.get('inference_id'),
                                   'premise_id': pid,
                                   'reason': 'observation_rule_uses_llm_premise'})
    return not violations, {'n_claims': len(claims), 'violations': violations}


def _check_in06(claims):
    """IN06：弃权必须有非空理由，未弃权必须为空串。"""
    violations = []
    for claim in claims:
        if not isinstance(claim, dict):
            violations.append({'inference_id': None, 'reason': 'claim_not_dict'})
            continue
        iid = claim.get('proof_id') or claim.get('inference_id')
        abstain = _is_abstained(claim)
        reason = claim.get('abstain_reason')
        if abstain:
            if not isinstance(reason, str) or not reason.strip():
                violations.append({'inference_id': iid, 'reason': 'abstain_without_reason'})
        else:
            if not isinstance(reason, str) or reason != '':
                violations.append({'inference_id': iid, 'reason': 'reason_without_abstain',
                                   'abstain_reason': reason})
    return not violations, {'n_claims': len(claims), 'violations': violations}


def _check_in07(coverage_matrix):
    """IN07：覆盖矩阵非空且每条含 rule_id 与 n_matched/n_abstained。"""
    violations = []
    if not coverage_matrix:
        violations.append({'index': None, 'reason': 'empty_coverage_matrix'})
    for idx, row in enumerate(coverage_matrix):
        if not isinstance(row, dict):
            violations.append({'index': idx, 'reason': 'coverage_row_not_dict'})
            continue
        if not row.get('rule_id'):
            violations.append({'index': idx, 'reason': 'missing_rule_id'})
        for key in ('n_matched', 'n_abstained'):
            if key not in row:
                violations.append({'index': idx, 'reason': f'missing_{key}'})
    return not violations, {'n_rules_covered': len(coverage_matrix),
                             'violations': violations}


def _check_in10(frozen_before, frozen_after):
    """IN10：冻结工件运行前后 sha256 逐键不变。"""
    violations = []
    before_keys = set(frozen_before)
    after_keys = set(frozen_after)
    for key in sorted(before_keys | after_keys):
        if key not in before_keys:
            violations.append({'artifact': key, 'reason': 'missing_in_before'})
        elif key not in after_keys:
            violations.append({'artifact': key, 'reason': 'missing_in_after'})
        elif frozen_before[key] != frozen_after[key]:
            violations.append({'artifact': key, 'reason': 'sha256_changed',
                               'before': frozen_before[key], 'after': frozen_after[key]})
    return not violations, {'n_artifacts': len(before_keys), 'violations': violations}


def run_gates(ctx):
    """执行 12 条门禁。

    Args:
        ctx: 门禁上下文（见模块文档与计划文档"三、门禁"）。缺失的键按
            "该项无法证明"处理 → 对应门禁 FAIL，``detail`` 写 ``missing_context_key``。

    Returns:
        ``{'checks': [...], 'summary': {...}}``。
    """
    ctx = ctx if isinstance(ctx, dict) else {}
    checks = []

    def add(check_id, ok, detail):
        checks.append({
            'check_id': check_id,
            'description': CHECK_DESCRIPTIONS[check_id],
            'status': 'PASS' if ok else 'FAIL',
            'detail': detail,
        })

    for check_id in CHECK_IDS:
        missing = _first_missing(ctx, _REQUIRED_KEYS[check_id])
        if missing is not None:
            add(check_id, False, {'missing_context_key': missing})
            continue

        if check_id == 'IN01':
            ok = bool(ctx['rules_schema_valid']) and bool(ctx['rules'])
            add(check_id, ok, {'rules_schema_valid': ctx['rules_schema_valid'],
                               'n_rules': len(ctx['rules'])})
        elif check_id == 'IN02':
            add(check_id, *_check_in02(ctx['claims']))
        elif check_id == 'IN03':
            add(check_id, *_check_in03(ctx['claims']))
        elif check_id == 'IN04':
            violations = ctx['prohibition_violations'] or []
            add(check_id, not violations, {'n_violations': len(violations),
                                           'violations': list(violations)})
        elif check_id == 'IN05':
            add(check_id, *_check_in05(ctx['claims']))
        elif check_id == 'IN06':
            add(check_id, *_check_in06(ctx['claims']))
        elif check_id == 'IN07':
            add(check_id, *_check_in07(ctx['coverage_matrix']))
        elif check_id == 'IN08':
            same = ctx['run1_digest'] == ctx['run2_digest']
            add(check_id, bool(ctx['reproducible']) and same,
                {'reproducible': ctx['reproducible'],
                 'run1_digest': ctx['run1_digest'], 'run2_digest': ctx['run2_digest'],
                 'digests_equal': same})
        elif check_id == 'IN09':
            add(check_id, bool(ctx['counterfactual_ok']),
                {'counterfactual_ok': ctx['counterfactual_ok'],
                 'counterfactual_detail': ctx.get('counterfactual_detail') or {}})
        elif check_id == 'IN10':
            ok = bool(ctx['frozen_unchanged'])
            detail = {'frozen_unchanged': ctx['frozen_unchanged'],
                      'frozen_before': ctx['frozen_before'],
                      'frozen_after': ctx['frozen_after']}
            hashes_ok, hash_detail = _check_in10(ctx['frozen_before'], ctx['frozen_after'])
            detail['violations'] = hash_detail['violations']
            detail['n_artifacts'] = hash_detail['n_artifacts']
            add(check_id, ok and hashes_ok, detail)
        elif check_id == 'IN11':
            add(check_id, bool(ctx['llm_cache_ok']),
                {'llm_cache_ok': ctx['llm_cache_ok'],
                 'llm_detail': ctx.get('llm_detail') or {}})
        elif check_id == 'IN12':
            add(check_id, bool(ctx['entity_layer_unchanged']),
                {'entity_layer_unchanged': ctx['entity_layer_unchanged'],
                 'n_entities': ctx.get('n_entities')})
        elif check_id == 'IN13':
            claims = ctx.get('claims') or []
            bad = []
            for c in claims:
                if not isinstance(c, dict):
                    continue
                code = c.get('abstain_code')
                decision = c.get('decision')
                abstained = bool(c.get('abstain')) or decision == 'ABSTAIN'
                # UNKNOWN 前提必须以弃权收场：不得产出候选
                if code == 'UNKNOWN_CONDITION' and not abstained:
                    bad.append({'proof_id': c.get('proof_id') or c.get('inference_id'),
                                'reason': 'unknown_condition_not_abstained'})
                # 候选结论不得带 UNKNOWN 前提
                if not abstained and c.get('unknown_premise_ids'):
                    bad.append({'proof_id': c.get('proof_id') or c.get('inference_id'),
                                'reason': 'candidate_with_unknown_premise',
                                'unknown_premise_ids': c.get('unknown_premise_ids')})
            ok = bool(ctx['tri_state_ok']) and not bad
            add(check_id, ok,
                {'tri_state_ok': ctx['tri_state_ok'],
                 'n_claims': len(claims),
                 'violations': bad,
                 'n_unknown_condition_abstains': sum(
                     1 for c in claims if isinstance(c, dict)
                     and c.get('abstain_code') == 'UNKNOWN_CONDITION')})
        elif check_id == 'IN14':
            claims = ctx.get('claims') or []
            violations = []
            seen_proof_ids = {}
            by_candidate = {}
            for c in claims:
                if not isinstance(c, dict):
                    continue
                pid = c.get('proof_id')
                if not pid:
                    violations.append({'proof_id': None,
                                       'reason': 'missing_proof_id',
                                       'inference_id': c.get('inference_id')})
                elif pid in seen_proof_ids:
                    violations.append({'proof_id': pid, 'reason': 'duplicate_proof_id'})
                else:
                    seen_proof_ids[pid] = True
                cand = c.get('candidate_id')
                if cand is None:
                    continue
                premises = tuple(sorted(c.get('premise_ids') or c.get('premises') or []))
                by_candidate.setdefault(cand, []).append({'proof_id': pid, 'premises': premises})
            # 同一候选的两条链若前提集合完全相同 → 说明被合并成了一条
            for cand, chains in by_candidate.items():
                seen_sets = {}
                for ch in chains:
                    if ch['premises'] in seen_sets:
                        violations.append({'candidate_id': cand,
                                           'reason': 'merged_chains_identical_premises',
                                           'proof_ids': [seen_sets[ch['premises']], ch['proof_id']]})
                    else:
                        seen_sets[ch['premises']] = ch['proof_id']
            ok = bool(ctx['chains_not_merged']) and not violations
            add(check_id, ok,
                {'chains_not_merged': ctx['chains_not_merged'],
                 'n_claims': len(claims),
                 'n_candidates': len(by_candidate),
                 'violations': violations})

    passed = [c for c in checks if c['status'] == 'PASS']
    failed = [c for c in checks if c['status'] == 'FAIL']
    return {
        'checks': checks,
        'summary': {
            'n_checks': len(checks),
            'pass': len(passed),
            'fail': len(failed),
            'failed_check_ids': [c['check_id'] for c in failed],
        },
    }
