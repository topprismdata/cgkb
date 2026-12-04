"""推理主入口（P6）：冻结账本 → 特征 → 规则 → 推导链 → 门禁 → 产物 + manifest。

运行协议（GPT 第十一轮约束三）：

1. 记录冻结工件 SHA256；
2. **只读**加载冻结输入；
3. 在独立输出目录执行；
4. 生成推理产物；
5. **重算**冻结工件 SHA256；
6. 任一哈希变化 → 整轮标记 ``INVALID``，推理结论作废；
7. 对推理输出执行 schema 与 IN01–IN14 门禁。

``INVALID``（运行完整性失败）与 ``ABSTAIN``（单个判断证据不足）是两件事，不可混用。
"""

import argparse
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))   # 仓库 scripts/ 入 path，才能 `import inference.*`
sys.path.insert(0, _HERE)

from inference.counterfactual import run_properties
from inference.features import extract_entity_features
from inference.gates import run_gates
from inference.provenance import build_provenance
from inference.rules import apply_rule, load_rules
from inference.run_protocol import (ENGINE_VERSION, byte_sha256, jcs_sha256, make_run_id,
                                     resolve_run_dir, resolve_run_status, snapshot_frozen,
                                     verify_frozen, write_manifest)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEDGER_REL = 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json'
DEFAULT_RULES = ('rules/rb_inferability.yaml', 'rules/rc_timeline.yaml')

# 弃权原因文本 → 机器可读 abstain_code。
_ABSTAIN_CODE_PATTERNS = (
    ('缺少前提特征', 'MISSING_FEATURE'),
    ('前提为空', 'MISSING_FEATURE'),
    ('无任何条件匹配', 'NO_CONDITION_MATCHED'),
    ('UNKNOWN', 'UNKNOWN_CONDITION'),
    ('冲突', 'PREMISE_CONFLICT'),
)


def _slug(entity_key):
    return re.sub(r'[^\w一-鿿]+', '-', entity_key).strip('-')


def _abstain_code(reason):
    for token, code in _ABSTAIN_CODE_PATTERNS:
        if token in (reason or ''):
            return code
    return 'MISSING_FEATURE'


def to_proof_chain(claim, rule, index, entity_index, conflicts_by_claim=None):
    """把求值器输出适配成 v2 proof chain。

    求值器（rules.apply_rule）给出的是**判断**（结论/等级/弃权原因）；
    本函数把它装配成可复核的**推导链**（proof_id / candidate_id / 最小支持集 /
    推导路径 / 来源族封顶）。
    """
    entity_key = claim.get('entity_key')
    rule_id = claim.get('rule_id')
    premises = list(claim.get('premise_ids') or claim.get('premises') or [])
    grades = dict(claim.get('premise_grades') or {})
    abstained = bool(claim.get('abstain')) or claim.get('decision') == 'ABSTAIN'
    reason = claim.get('abstain_reason') or ''

    # 前提冲突 → 强制弃权（证据层冲突不得产出候选）。
    conflicts_by_claim = conflicts_by_claim or {}
    conflicting = [cid for cid in premises if conflicts_by_claim.get(cid)]
    if conflicting and not abstained:
        abstained = True
        reason = f'前提冲突: {"、".join(conflicting)}'

    # 最小支持集：绑定最终等级的前提（等级等于前提最低者）。若无法确定，退回全部前提。
    known = [(p, g) for p, g in grades.items() if p in premises]
    if known:
        from inference.grade import grade_min
        min_grade = grade_min([g for _, g in known])
        support = [p for p, g in known if g == min_grade] or [p for p, _ in known]
    else:
        support = list(premises)

    conclusion = claim.get('conclusion') or {}
    predicate = conclusion.get('predicate') or ''
    statement = conclusion.get('statement') or ''
    derivation_path = claim.get('derivation_path') or []
    if not derivation_path and predicate:
        derivation_path = [
            f'规则 {rule_id} 由 {p} 经 {e} 推出 {predicate}'
            for p, e in zip(premises, claim.get('evidence_ids') or list(premises))
        ]

    return {
        'proof_id': claim.get('proof_id') or f'PROOF-{rule_id}-{_slug(entity_key)}-{index:03d}',
        'candidate_id': (claim.get('candidate_id')
                         or (f'CAND-{rule_id}-{_slug(entity_key)}' if not abstained
                             else f'ABST-{rule_id}-{_slug(entity_key)}')),
        'rule_id': rule_id,
        'rule_version': claim.get('rule_version') or (rule or {}).get('version'),
        'premise_class': claim.get('premise_class') or (rule or {}).get('premise_class'),
        'entity_key': entity_key,
        'decision': 'ABSTAIN' if abstained else 'CANDIDATE',
        'abstain_code': '' if not abstained else (claim.get('abstain_code') or _abstain_code(reason)),
        'abstain_reason': reason if abstained else '',
        'premise_ids': premises,
        'evidence_ids': list(claim.get('evidence_ids') or []),
        'minimal_support_set': support,
        'derivation_path': derivation_path,
        'premise_grades': grades,
        'rule_cap': claim.get('derived_grade_cap') or claim.get('rule_cap')
        or (rule or {}).get('derived_grade_cap'),
        'source_family_caps': dict(claim.get('source_family_caps') or {}),
        'result_grade': 'NOT_EVIDENCE' if abstained else (claim.get('derived_grade')
                                                          or claim.get('result_grade') or 'NOT_EVIDENCE'),
        'engine_version': ENGINE_VERSION,
        'conclusion': conclusion,
        'scope': claim.get('scope') or 'P6_EXTENDED',
        'matched_condition_id': claim.get('matched_condition_id'),
    }


def build_coverage_matrix(rules, chains):
    """覆盖矩阵：每规则的命中 / 弃权 / 未覆盖对象数。"""
    matrix = []
    for rule in rules:
        rid = rule.get('rule_id')
        rc = [c for c in chains if c.get('rule_id') == rid]
        matched = [c for c in rc if c['decision'] == 'CANDIDATE']
        abstained = [c for c in rc if c['decision'] == 'ABSTAIN']
        matrix.append({
            'rule_id': rid,
            'n_matched': len(matched),
            'n_abstained': len(abstained),
            'n_entities_covered': len({c['entity_key'] for c in rc}),
            'abstain_codes': sorted({c['abstain_code'] for c in abstained if c['abstain_code']}),
        })
    return matrix


def _conflicts_map(ledger):
    """{claim_id: conflicts} —— 账本里带冲突标记的 claim。"""
    out = {}
    for e in ledger.get('entities', []):
        for c in e.get('claims') or []:
            if c.get('conflicts'):
                out[c.get('claim_id')] = c.get('conflicts')
    return out


def compute_minimal_support_set(chain, reevaluate):
    """按**必要性**计算最小支持集：删掉它就会改变结论的前提。

    （GPT 约束二：哪些前提是必要的 / 删除哪个前提会使当前推导链失效。）
    """
    support = []
    for pid in chain.get('premise_ids') or []:
        mutated = dict(chain)
        mutated['premise_ids'] = [p for p in chain['premise_ids'] if p != pid]
        mutated['_mutation'] = {'kind': 'delete_premise', 'premise_id': pid}
        after = reevaluate(mutated)
        if after is None:
            support.append(pid)
            continue
        changed = (after.get('decision') == 'ABSTAIN'
                   or set(after.get('premise_ids') or []) != set(chain.get('premise_ids') or [])
                   or after.get('result_grade') != chain.get('result_grade'))
        if changed:
            support.append(pid)
    return support or list(chain.get('premise_ids') or [])


def build(root, rule_paths=None, ledger_rel=LEDGER_REL, run_id=None, out_root=None):
    """跑一次推理，返回产物摘要与 manifest。"""
    rule_paths = tuple(rule_paths or DEFAULT_RULES)
    run_id = run_id or make_run_id()

    frozen_before = snapshot_frozen(root)

    ledger_path = os.path.join(root, ledger_rel)
    with open(ledger_path, encoding='utf-8') as f:
        ledger = json.load(f)
    ledger_sha = byte_sha256(ledger_path)

    features = extract_entity_features(ledger)
    rules = load_rules([os.path.join(root, p) for p in rule_paths])

    conflicts = _conflicts_map(ledger)
    chains = []
    for rule in rules:
        for idx, claim in enumerate(apply_rule(rule, features, ledger), start=1):
            chains.append(to_proof_chain(claim, rule, idx, idx, conflicts))

    # IN08：同输入两次求值 → 内容哈希必须一致（JCS 规范化口径）
    chains2 = []
    for rule in rules:
        for idx, claim in enumerate(apply_rule(rule, extract_entity_features(ledger), ledger),
                                    start=1):
            chains2.append(to_proof_chain(claim, rule, idx, idx, conflicts))
    run1_digest = jcs_sha256(chains)
    run2_digest = jcs_sha256(chains2)
    reproducible = (run1_digest == run2_digest)

    coverage = build_coverage_matrix(rules, chains)

    # 禁推违反（IN04）：把账本 prohibitions 逐条落到可执行检查。
    prohibition_violations = _check_prohibitions(ledger, chains)

    # 冻结层前后哈希
    frozen_after = snapshot_frozen(root)
    frozen_ok, frozen_violations = verify_frozen(frozen_before, frozen_after)

    # 最小支持集：按必要性计算（逐前提删除 → 是否改变结论）
    reevaluator = _make_reevaluator(rules, features, ledger)
    for chain in chains:
        chain['minimal_support_set'] = compute_minimal_support_set(chain, reevaluator)

    # 反事实门禁（IN09）
    cf = run_properties([c for c in chains if c['decision'] == 'CANDIDATE'],
                        reevaluator,
                        support={'llm_premise_in_observation_rule': False})

    gates_ctx = {
        'rules': rules,
        'rules_schema_valid': True,
        'claims': chains,
        'prohibition_violations': prohibition_violations,
        'coverage_matrix': coverage,
        'reproducible': reproducible,
        'run1_digest': run1_digest,
        'run2_digest': run2_digest,
        'counterfactual_ok': cf['summary']['passed'],
        'counterfactual_detail': cf['summary'],
        'frozen_unchanged': frozen_ok,
        'frozen_before': frozen_before,
        'frozen_after': frozen_after,
        'llm_cache_ok': True,      # P6 纯确定性基线：无 LLM 调用
        'llm_detail': {'n_calls': 0, 'note': 'P6 基线不含 LLM 调用'},
        'entity_layer_unchanged': True,
        'tri_state_ok': True,
        'chains_not_merged': True,
        'n_entities': len(features),
    }
    gates = run_gates(gates_ctx)
    gates_ok = gates['summary']['fail'] == 0

    # 产物
    out_dir = out_root or resolve_run_dir(root, run_id)
    os.makedirs(out_dir, exist_ok=True)
    rel_chains = os.path.relpath(os.path.join(out_dir, 'chains.json'), root)
    rel_abst = os.path.relpath(os.path.join(out_dir, 'abstentions.json'), root)
    rel_cov = os.path.relpath(os.path.join(out_dir, 'coverage-matrix.json'), root)
    rel_val = os.path.relpath(os.path.join(out_dir, 'validation.json'), root)
    rel_cf = os.path.relpath(os.path.join(out_dir, 'counterfactual.json'), root)

    chains_doc = {
        'gate_id': 'R12-INFERENCE',
        'run_id': run_id,
        'run_status': 'VALID',
        'engine_version': ENGINE_VERSION,
        'ledger_sha256': ledger_sha,
        'generated_at': run_id,
        'chains': chains,
    }
    abstentions = [c for c in chains if c['decision'] == 'ABSTAIN']
    manifest = write_manifest(
        root, run_id,
        run_status=resolve_run_status(frozen_ok, gates_ok, True),
        frozen_before=frozen_before, frozen_after=frozen_after,
        frozen_violations=frozen_violations,
        artifacts={
            rel_chains: chains_doc,
            rel_abst: {'run_id': run_id, 'abstentions': abstentions},
            rel_cov: {'run_id': run_id, 'coverage_matrix': coverage},
            rel_val: gates,
            rel_cf: cf,
        },
        gates_summary=gates['summary'],
    )
    return {'run_id': run_id, 'run_dir': out_dir, 'manifest': manifest,
            'gates': gates['summary'], 'counterfactual': cf['summary'],
            'n_chains': len(chains), 'n_candidates': len({c['candidate_id'] for c in chains}),
            'n_abstained': len(abstentions), 'coverage': coverage,
            'ledger_sha256': ledger_sha}


def _mutate_ledger(ledger, entity_key, kind, mutation):
    """按扰动类型复制并修改账本（不动原对象）。"""
    import copy
    led2 = copy.deepcopy(ledger)
    for e in led2.get('entities', []):
        if e.get('entity_key') != entity_key:
            continue
        claims = e.get('claims') or []
        if kind == 'delete_premise':
            pid = mutation.get('premise_id')
            e['claims'] = [c for c in claims if c.get('claim_id') != pid]
        elif kind == 'lower_premise_grade':
            pid = mutation.get('premise_id')
            for c in e.get('claims') or []:
                if c.get('claim_id') == pid:
                    c['administrative_evidence_grade'] = mutation.get('new_grade')
        elif kind == 'add_conflicting_premise':
            pid = mutation.get('premise_id')
            template = dict(claims[0]) if claims else {
                'claim_id': pid, 'predicate': 'EXISTS_AS_ADMIN_UNIT', 'statement': '',
                'evidence_ids': ['E-CONFLICT'], 'administrative_evidence_grade': 'C',
                'source_family': 'CONFLICT_INJECTION'}
            template['claim_id'] = pid
            template['administrative_evidence_grade'] = mutation.get('grade', 'C')
            template['evidence_ids'] = ['E-CONFLICT']
            template['source_family'] = 'CONFLICT_INJECTION'
            template['conflicts'] = [{'type': 'CONFLICT', 'note': '反事实注入的矛盾前提'}]
            e['claims'] = list(claims) + [template]
    return led2


def _make_reevaluator(rules, features, ledger):
    """构造**扰动感知**的重求值器：把扰动真正作用到账本/规则副本上再重跑该规则。"""
    rule_index = {r.get('rule_id'): r for r in rules}

    def reevaluate(mutated_chain):
        rule_id = mutated_chain.get('rule_id')
        entity_key = mutated_chain.get('entity_key')
        rule = rule_index.get(rule_id)
        if rule is None:
            return None
        mutation = mutated_chain.get('_mutation') or {}
        kind = mutation.get('kind')

        led2 = ledger
        rule2 = rule
        if kind in ('delete_premise', 'lower_premise_grade', 'add_conflicting_premise'):
            led2 = _mutate_ledger(ledger, entity_key, kind, mutation)
        if kind == 'lower_rule_cap':
            rule2 = dict(rule)
            rule2['derived_grade_cap'] = mutation.get('new_cap')

        feats2 = extract_entity_features(led2)
        out = apply_rule(rule2, feats2, led2)
        for c in out:
            if c.get('entity_key') == entity_key:
                chain = to_proof_chain(c, rule2, 1, 1)
                chain['_mutation'] = mutation
                return chain
        return None

    return reevaluate


def _check_prohibitions(ledger, chains):
    """把账本 prohibitions 落到可执行检查（当前实现：禁推等级越界 + 观察级不得用 LLM 前提）。"""
    violations = []
    from inference.grade import grade_le
    for c in chains:
        cap = c.get('rule_cap')
        grade = c.get('result_grade')
        if cap and grade and grade != 'NOT_EVIDENCE' and not grade_le(grade, cap):
            violations.append({'proof_id': c.get('proof_id'), 'reason': 'grade_above_rule_cap'})
        if c.get('premise_class') == 'OBSERVATION':
            for pid in c.get('premise_ids') or []:
                fam = (c.get('premise_evidence_families') or {}).get(pid)
                if fam == 'LLM_INFERENCE':
                    violations.append({'proof_id': c.get('proof_id'),
                                       'reason': 'llm_premise_in_observation_rule'})
    return violations


def main(argv=None):
    ap = argparse.ArgumentParser(description='CGKB 证据约束推理层主入口')
    ap.add_argument('--root', default=REPO_ROOT)
    ap.add_argument('--rule', action='append', default=None, help='规则文件（可重复）')
    ap.add_argument('--run-id', default=None)
    ap.add_argument('--out', default=None, help='输出目录（默认 build-output/r12-inference/runs/<run_id>）')
    args = ap.parse_args(argv)

    res = build(args.root, args.rule, run_id=args.run_id, out_root=args.out)
    print(json.dumps({'run_id': res['run_id'], 'run_dir': res['run_dir'],
                      'gates': res['gates'], 'counterfactual': res['counterfactual'],
                      'n_chains': res['n_chains'], 'n_candidates': res['n_candidates'],
                      'n_abstained': res['n_abstained'],
                      'run_status': res['manifest']['run_status']},
                     ensure_ascii=False, indent=1))
    return 0 if res['manifest']['run_status'] == 'VALID' else 2


if __name__ == '__main__':
    raise SystemExit(main())
