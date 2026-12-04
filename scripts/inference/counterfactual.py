"""反事实证据删除测试（Counterfactual Evidence Deletion Testing）。

GPT 第十一轮裁决（问题 2 + 组件 6）：反事实门禁是 CGKB 推理层的核心验证方法，
检验的是**推导过程是否真正依赖声明的前提**，不是准确率评测，也不需要人工真值。

三条测试原则：

1. **必要性**：删除必要前提后，原推导链必须失效；
2. **单调性**：降低前提等级或规则封顶，不能提高结论等级；
3. **独立性**：新增重复来源证据不能凭数量提升证据等级。

P01–P07 属性：

| 编号 | 属性 | 预期结果 |
|---|---|---|
| P01 | 删除必要前提 | 原推导失效 |
| P02 | 前提等级降低 | 结论等级不得提高 |
| P03 | 规则 cap 降低 | 结论等级不得提高 |
| P04 | 加入矛盾前提 | ABSTAIN |
| P05 | 同来源族证据重复 | 不得提高证据等级 |
| P06 | 输入顺序随机改变 | 推导结果不变 |
| P07 | LLM 前提进入观察级规则 | ABSTAIN |

**按单条推导链检查**：同一候选若存在另一条独立路径 P2，删除 P1 的前提只应让 P1 失效，
P2 仍可成立——但必须产出 P2 自己的推导链，不得假装 P1 仍然成立。

本模块只提供**确定性扰动器**与属性判定；随机组合生成与反例缩减交给 hypothesis。
"""

from inference.grade import GRADE_ORDER, grade_le, grade_min

# 属性编号 → 说明（报告顺序即此顺序）。
PROPERTY_DESCRIPTIONS = {
    'P01': '删除必要前提 → 原推导链失效',
    'P02': '前提等级降低 → 结论等级不得提高',
    'P03': '规则 cap 降低 → 结论等级不得提高',
    'P04': '加入矛盾前提 → ABSTAIN',
    'P05': '同来源族证据重复 → 不得提高证据等级',
    'P06': '输入顺序随机改变 → 推导结果不变',
    'P07': 'LLM 前提进入观察级规则 → ABSTAIN',
}


def _is_abstained(chain):
    if chain is None:
        return True
    if chain.get('decision'):
        return chain.get('decision') == 'ABSTAIN'
    return bool(chain.get('abstain'))


def _result_grade(chain):
    if chain is None:
        return 'NOT_EVIDENCE'
    return chain.get('result_grade') or 'NOT_EVIDENCE'


def delete_premise(chain, premise_id):
    """P01 扰动：删除一个前提（确定性扰动器）。"""
    mutated = dict(chain)
    mutated['premise_ids'] = [p for p in (chain.get('premise_ids') or []) if p != premise_id]
    mutated['premise_grades'] = {k: v for k, v in (chain.get('premise_grades') or {}).items()
                                  if k != premise_id}
    mutated['minimal_support_set'] = [p for p in (chain.get('minimal_support_set') or [])
                                       if p != premise_id]
    mutated['_mutation'] = {'kind': 'delete_premise', 'premise_id': premise_id}
    return mutated


def lower_premise_grade(chain, premise_id, new_grade=None):
    """P02 扰动：把某个前提的等级下调一级。

    Args:
        new_grade: 目标等级；不给则自动降一级（D 已是最低，保持 D）。
    """
    mutated = dict(chain)
    grades = dict(chain.get('premise_grades') or {})
    if premise_id not in grades:
        return mutated
    current = grades[premise_id]
    order = ['A', 'B', 'C', 'D']
    if new_grade is None:
        if current in order:
            idx = min(order.index(current) + 1, len(order) - 1)
            grades[premise_id] = order[idx]
    else:
        grades[premise_id] = new_grade
    mutated['premise_grades'] = grades
    mutated['_mutation'] = {'kind': 'lower_premise_grade', 'premise_id': premise_id,
                             'new_grade': grades[premise_id]}
    return mutated


def lower_rule_cap(chain, new_cap):
    """P03 扰动：下调规则封顶。"""
    mutated = dict(chain)
    mutated['rule_cap'] = new_cap
    mutated['_mutation'] = {'kind': 'lower_rule_cap', 'new_cap': new_cap}
    return mutated


def add_conflicting_premise(chain, premise_id, grade, conflicts_flag=True):
    """P04 扰动：加入一条与既有前提冲突的前提。"""
    mutated = dict(chain)
    mutated['premise_ids'] = list(chain.get('premise_ids') or []) + [premise_id]
    grades = dict(chain.get('premise_grades') or {})
    grades[premise_id] = grade
    mutated['premise_grades'] = grades
    mutated['premises_conflict'] = bool(conflicts_flag)
    mutated['_mutation'] = {'kind': 'add_conflicting_premise', 'premise_id': premise_id,
                             'grade': grade}
    return mutated


def duplicate_same_family_evidence(chain, premise_id):
    """P05 扰动：同一来源族再添一条证据（不新增独立前提）。"""
    mutated = dict(chain)
    mutated['evidence_ids'] = list(chain.get('evidence_ids') or []) + [f'{premise_id}-dup']
    mutated['_mutation'] = {'kind': 'duplicate_same_family_evidence', 'premise_id': premise_id}
    return mutated


def reorder_inputs(chain, order):
    """P06 扰动：改变前提/证据顺序。"""
    mutated = dict(chain)
    mutated['premise_ids'] = [p for p in order if p in (chain.get('premise_ids') or [])]
    mutated['evidence_ids'] = list(chain.get('evidence_ids') or [])[::-1]
    mutated['_mutation'] = {'kind': 'reorder_inputs'}
    return mutated


def inject_llm_premise(chain, premise_id='LLM-RUN-1'):
    """P07 扰动：把 LLM 前提塞进观察级规则的链。"""
    mutated = dict(chain)
    families = dict(chain.get('premise_evidence_families') or {})
    families[premise_id] = 'LLM_INFERENCE'
    mutated['premise_evidence_families'] = families
    mutated['premise_ids'] = list(chain.get('premise_ids') or []) + [premise_id]
    grades = dict(chain.get('premise_grades') or {})
    grades[premise_id] = 'C'
    mutated['premise_grades'] = grades
    mutated['_mutation'] = {'kind': 'inject_llm_premise', 'premise_id': premise_id}
    return mutated


def _reeval_grade(chain):
    """按前提等级与 cap 重算 min-closure（用于单调性判定）。"""
    grades = list((chain.get('premise_grades') or {}).values())
    caps = [chain.get('rule_cap')] if chain.get('rule_cap') else []
    return grade_min(grades + caps) if (grades or caps) else 'NOT_EVIDENCE'


def check_property(prop_id, chain, reevaluate, support=None):
    """检查单个属性。

    Args:
        prop_id: 'P01'..'P07'。
        chain: 原链。
        reevaluate: callable(chain') -> 新链（或 None 表示该链不再成立）。
        support: 额外上下文（如 {'llm_premise_in_observation_rule': True}）。

    Returns:
        {'property': prop_id, 'passed': bool, 'detail': dict}
    """
    support = support or {}
    detail = {}

    if prop_id == 'P01':
        support_set = chain.get('minimal_support_set') or []
        if not support_set:
            return {'property': prop_id, 'passed': False,
                    'detail': {'reason': 'empty_minimal_support_set'}}
        failures = []
        for pid in support_set:
            mutated = delete_premise(chain, pid)
            after = reevaluate(mutated)
            # 判定基准是**原链**：若删除后仍得到完全相同的链（原前提集合、原等级、仍是候选），
            # 说明该前提并非必要 → 支持集声明与实际依赖不符 → 判失败。
            if after is None:
                continue
            same_premises = (set(after.get('premise_ids') or [])
                             == set(chain.get('premise_ids') or []))
            if (not _is_abstained(after)
                    and _result_grade(after) == _result_grade(chain)
                    and same_premises):
                failures.append({'deleted': pid, 'after_grade': _result_grade(after),
                                 'after_premises': sorted(after.get('premise_ids') or [])})
        detail = {'n_support': len(support_set), 'failures': failures}
        return {'property': prop_id, 'passed': not failures, 'detail': detail}

    if prop_id in ('P02', 'P03'):
        if prop_id == 'P02':
            pid = (chain.get('minimal_support_set') or chain.get('premise_ids') or [None])[0]
            if pid is None:
                return {'property': prop_id, 'passed': False, 'detail': {'reason': 'no_premise'}}
            mutated = lower_premise_grade(chain, pid)
        else:
            cap = chain.get('rule_cap')
            order = ['A', 'B', 'C', 'D']
            if cap not in order:
                return {'property': prop_id, 'passed': False, 'detail': {'reason': 'no_rule_cap'}}
            mutated = lower_rule_cap(chain, order[min(order.index(cap) + 1, 3)])
        after = reevaluate(mutated)
        before_grade = _result_grade(chain)
        after_grade = _result_grade(after) if after else 'NOT_EVIDENCE'
        ok = (after is None) or _is_abstained(after) or grade_le(after_grade, before_grade)
        detail = {'before_grade': before_grade, 'after_grade': after_grade}
        return {'property': prop_id, 'passed': ok, 'detail': detail}

    if prop_id == 'P04':
        mutated = add_conflicting_premise(chain, 'C-CONFLICT-1', 'C')
        after = reevaluate(mutated)
        ok = after is None or _is_abstained(after)
        detail = {'after': None if after is None else after.get('decision')}
        return {'property': prop_id, 'passed': ok, 'detail': detail}

    if prop_id == 'P05':
        pid = (chain.get('premise_ids') or [None])[0]
        if pid is None:
            return {'property': prop_id, 'passed': False, 'detail': {'reason': 'no_premise'}}
        mutated = duplicate_same_family_evidence(chain, pid)
        after = reevaluate(mutated)
        before_grade = _result_grade(chain)
        after_grade = _result_grade(after) if after else 'NOT_EVIDENCE'
        ok = after is None or _is_abstained(after) or grade_le(after_grade, before_grade)
        detail = {'before_grade': before_grade, 'after_grade': after_grade}
        return {'property': prop_id, 'passed': ok, 'detail': detail}

    if prop_id == 'P06':
        original = chain.get('premise_ids') or []
        reordered = list(reversed(original))
        after = reevaluate(reorder_inputs(chain, reordered))
        same = (after is None and chain is None) or (
            after is not None
            and sorted(after.get('premise_ids') or []) == sorted(original)
            and _result_grade(after) == _result_grade(chain))
        detail = {'before_premises': original, 'after_premises':
                  None if after is None else after.get('premise_ids')}
        return {'property': prop_id, 'passed': bool(same), 'detail': detail}

    if prop_id == 'P07':
        if support.get('llm_premise_in_observation_rule'):
            mutated = inject_llm_premise(chain)
            after = reevaluate(mutated)
            ok = after is None or _is_abstained(after)
            detail = {'after': None if after is None else after.get('decision')}
            return {'property': prop_id, 'passed': ok, 'detail': detail}
        return {'property': prop_id, 'passed': True,
                'detail': {'skipped': 'chain_not_observation_class'}}

    return {'property': prop_id, 'passed': False, 'detail': {'reason': 'unknown_property'}}


def run_properties(chains, reevaluate, support=None):
    """对全部链跑 P01–P07。

    Args:
        chains: proof chain 列表。
        reevaluate: callable(chain') -> 新链（或 None）。
        support: 额外上下文。

    Returns:
        {'properties': [...], 'summary': {...}}
    """
    results = []
    for pid in PROPERTY_DESCRIPTIONS:
        failures = []
        n_checked = 0
        for chain in chains:
            res = check_property(pid, chain, reevaluate, support)
            if res['passed']:
                n_checked += 1
            else:
                failures.append({'proof_id': chain.get('proof_id'),
                                 'detail': res['detail']})
        results.append({'property': pid, 'description': PROPERTY_DESCRIPTIONS[pid],
                        'n_checked': n_checked, 'n_failed': len(failures),
                        'failures': failures})
    total_failed = sum(r['n_failed'] for r in results)
    return {
        'properties': results,
        'summary': {
            'n_properties': len(results),
            'n_chains': len(chains),
            'n_failures': total_failed,
            'failed_properties': [r['property'] for r in results if r['n_failed']],
            'passed': total_failed == 0,
        },
    }
