# -*- coding: utf-8 -*-
"""生成 CGKB 证据约束推理层 能报/不能报 报告（v2 两轴 + P6-Core/P6-Extended）。

数据来源: build-output/r12-inference/runs/<RUN>/chains.json
"""
import json
import sys
from collections import Counter, defaultdict

RUN = sys.argv[1] if len(sys.argv) > 1 else '20261204T085853Z'
BASE = 'build-output/r12-inference/runs/' + RUN
chains = json.load(open(BASE + '/chains.json'))['chains']

by_entity = defaultdict(list)
for c in chains:
    by_entity[c['entity_key']].append(c)

LEDGER = json.load(open('build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json'))
LAYER = {e['entity_key']: e.get('entity_layer', '') for e in LEDGER.get('entities', [])}

P6_CORE_LAYERS = {'CURRENT_ADMIN_ENTITY', 'HISTORICAL_ADMIN_ENTITY'}
def scope_of(k):
    return 'P6_CORE' if LAYER.get(k) in P6_CORE_LAYERS else 'P6_EXTENDED'

def render_chain(c, label=''):
    out = []
    conclusion = c['conclusion'] or {}
    grade = conclusion.get('grade') or c.get('decision')
    rid = c['rule_id']; dec = c['decision']; scp = c.get('scope'); mci = c.get('matched_condition_id')
    ek = c['entity_key']
    out.append('**' + label + '链** — 规则 `' + rid + '` · 实体 `' + ek.replace('|', '/') + '` · 判定 `' + dec + '` · scope=' + str(scp) + ' · 条件 ' + str(mci))
    out.append('')
    # 三级分层（P1-2）：INFERABILITY_GRADE（结论类型）/ EVIDENCE_GRADE（证据等级）/ DECISION_STATUS（判定状态）
    out.append('- INFERABILITY_GRADE（结论类型）: ' + str(grade))
    out.append('- EVIDENCE_GRADE（证据等级）: ' + str(c.get('result_grade')) + '（min-closure = min(前提等级, rule_cap, 各来源族 cap, LLM cap)）')
    out.append('- DECISION_STATUS（判定状态）: ' + dec)
    if dec == 'ABSTAIN':
        out.append('- 弃权原因（abstain_reason）: ' + (c.get('abstain_reason') or '未说明'))
    stmt = conclusion.get('statement') or ''
    pred = conclusion.get('predicate') or ''
    if stmt:
        out.append('> ' + ek.replace('|', '/') + ' 的 ' + pred + '：' + stmt)
    else:
        out.append('> ' + ek.replace('|', '/') + ' 的 RB-001 可推断性分级为 ' + grade + '（scope=' + str(scp) + '）')
    out.append('')
    out.append('- 前提 (premise_ids): ' + ', '.join(c['premise_ids']))
    out.append('- 前提等级 (premise_grades): ' + ', '.join(p + '=' + g for p, g in c['premise_grades'].items()))
    out.append('- 证据 (evidence_ids): ' + ', '.join(c['evidence_ids']))
    out.append('- 最小支持集 (minimal_support_set): ' + ', '.join(c['minimal_support_set']))
    out.append('- 规则等级封顶 (rule_cap): ' + str(c['rule_cap']) + ' · 结果等级 (result_grade): ' + str(c['result_grade']))
    out.append('- 来源族封顶 (source_family_caps): ' + ', '.join(k + '=' + v for k, v in c['source_family_caps'].items()))
    out.append('- 推导路径 (derivation_path):')
    for dp in c['derivation_path']:
        out.append('  - ' + dp)
    out.append('')
    return '\n'.join(out)

rb = [c for c in chains if c['rule_id'] == 'RB-001']
rc = [c for c in chains if c['rule_id'] == 'RC-001']
rb_grade = Counter(c['conclusion'].get('grade') for c in rb)
rc_present = [c for c in rc if c['decision'] == 'CANDIDATE']
rc_abstain = [c for c in rc if c['decision'] == 'ABSTAIN']

L = []
W = L.append

W('# CGKB 证据约束推理层 — 能报 / 不能报 报告（v2 两轴口径）')
W('')
W('- **run_id**: `' + RUN + '`')
W('- **规则**: RB-001（INFERABILITY_GRADE, 可推断性分级）+ RC-001（NAME_FORM_TIMELINE, 名称形式时间线）')
W('- **数据来源**: `r12-entity-status-ledger-v3.4.json`（冻结层, 只读加载）')
W('- **确定性**: P6 纯确定性基线, 无 LLM 调用')
W('- **报告口径**: 分级为确定性可推断性等级; 排序用确定性词典序')
W('')

W('## 一、概述')
W('')
W('本报告采用**两轴**口径：轴一 RB-001 给出每个实体的确定性可推断性分级；轴二 RC-001 给出每个实体的名称形式时间线（仅部分实体可报）。两轴正交，互不推导。')
W('')
W('### 1.1 两轴结果总览')
W('')
W('| 轴 | 规则 | 口径 | 结果 |')
W('|---|---|---|---|')
W('| 轴一 · 可推断性 | RB-001 | 每个实体均有确定的 INFERABILITY_GRADE 结论，附完整推导链 | INFERABLE=' + str(rb_grade.get('INFERABLE', 0)) + '、PARTIALLY_INFERABLE=' + str(rb_grade.get('PARTIALLY_INFERABLE', 0)) + '、MUST_REMAIN_UNRESOLVED=' + str(rb_grade.get('MUST_REMAIN_UNRESOLVED', 0)) + '（共 ' + str(len(rb)) + ' 链）|')
W('| 轴二 · 名称时间线 | RC-001 | 仅身份可锚定的 CURRENT_COUNTERPART_ENTITY 社区有名称时间线；其余因账本缺 name_forms_by_snapshot 弃权 | ' + str(len(rc_present)) + ' 个实体有名称时间线、' + str(len(rc_abstain)) + ' 个实体弃权 MISSING_FEATURE |')
W('')
W('### 1.2 P6-Core / P6-Extended 范围划分')
W('')
W('按实体层（entity_layer）把 29 个正式对象划分为两个范围：')
W('')
core_n = sum(1 for c in rb if scope_of(c['entity_key']) == 'P6_CORE')
ext_n = sum(1 for c in rb if scope_of(c['entity_key']) == 'P6_EXTENDED')
core_rb = Counter(c['conclusion'].get('grade') for c in rb if scope_of(c['entity_key']) == 'P6_CORE')
ext_rb = Counter(c['conclusion'].get('grade') for c in rb if scope_of(c['entity_key']) == 'P6_EXTENDED')
core_rc = sum(1 for c in rc if scope_of(c['entity_key']) == 'P6_CORE')
ext_rc_present = sum(1 for c in rc if scope_of(c['entity_key']) == 'P6_EXTENDED' and c['decision'] == 'CANDIDATE')
ext_rc_abstain = sum(1 for c in rc if scope_of(c['entity_key']) == 'P6_EXTENDED' and c['decision'] == 'ABSTAIN')
core_rb_s = '、'.join(g + '=' + str(core_rb.get(g, 0)) for g in ('INFERABLE', 'PARTIALLY_INFERABLE', 'MUST_REMAIN_UNRESOLVED'))
ext_rb_s = '、'.join(g + '=' + str(ext_rb.get(g, 0)) for g in ('INFERABLE', 'PARTIALLY_INFERABLE', 'MUST_REMAIN_UNRESOLVED'))
W('| 范围 | 层构成 | 实体数 | RB-001 可推断性分级 | RC-001 名称时间线 |')
W('|---|---|---|---|---|')
W('| **P6-Core**（正式队列对象） | CURRENT_ADMIN_ENTITY + HISTORICAL_ADMIN_ENTITY | ' + str(core_n) + ' | ' + core_rb_s + ' | ' + str(core_rc) + ' 个全部弃权 MISSING_FEATURE |')
W('| P6-Extended（扩展对象） | CURRENT_COUNTERPART_ENTITY + HISTORICAL_GEOMETRY_ENTITY | ' + str(ext_n) + ' | ' + ext_rb_s + ' | ' + str(ext_rc_present) + ' 个有名称时间线 + ' + str(ext_rc_abstain) + ' 个弃权 |')
W('')
W('口径约定：P6-Core 的 15 个正式对象必须给出明确结论或清晰的弃权理由；P6-Extended 的 14 个对象允许运行并标记 `scope=P6_EXTENDED`，**不计入** 15 对象的 DoD 完成率。首匹配语义下，每个实体仅产出一条 RB-001 链（唯一性由首匹配保证；去重由 IN14 门禁在链级清理重复工件）。')
W('')

W('## 二、能报（19 实体 — RB-001 INFERABLE + PARTIALLY_INFERABLE 带完整推导链）')
W('')
W('### 2.1 按结论签名 + P6 范围分组')
W('')
groups = defaultdict(list)
for c in rb:
    if c['decision'] == 'ABSTAIN':
        continue
    groups[(scope_of(c['entity_key']), c['conclusion'].get('grade'))].append(c['entity_key'])
order = [('P6_CORE', 'INFERABLE'), ('P6_CORE', 'PARTIALLY_INFERABLE'),
         ('P6_EXTENDED', 'INFERABLE'), ('P6_EXTENDED', 'PARTIALLY_INFERABLE')]
for scope, g in order:
    ents = sorted(groups.get((scope, g), []))
    if not ents:
        continue
    W('**' + scope + ' · 结论签名: ' + g + '**')
    W('')
    for e in ents:
        W('- ' + e + '（' + LAYER.get(e, '') + '）')
    W('')

W('### 2.2 逐实体完整推导链')
W('')
for entity_key in sorted(by_entity.keys()):
    ecs = [c for c in by_entity[entity_key] if c['rule_id'] == 'RB-001' and c['decision'] != 'ABSTAIN']
    if not ecs:
        continue
    ecs.sort(key=lambda c: c.get('matched_condition_id') or '')
    W('#### ' + entity_key + '（' + LAYER.get(entity_key, '') + '）· scope=' + scope_of(entity_key))
    W('')
    for i, c in enumerate(ecs, 1):
        W(render_chain(c, label=str(i)))

W('## 三、不能报（10 实体 — RB-001 MUST_REMAIN_UNRESOLVED，decision=ABSTAIN）')
W('')
W('以下实体因 RB-001 触发 MUST_REMAIN_UNRESOLVED 条件，`decision=ABSTAIN`（abstain_code=MUST_REMAIN_UNRESOLVED），不进入能报结论。分两类：几何冲突（身份与任一 T02 村名面重叠）与对应体无独立身份证据（仅现势名录中的社区化后继名，无独立来源族证据）。')
W('')
W('### 3.1 分组')
W('')
abstain_groups = defaultdict(list)
for c in rb:
    if c['decision'] == 'ABSTAIN':
        abstain_groups[(scope_of(c['entity_key']), c['conclusion'].get('grade'))].append(c['entity_key'])
order = [('P6_CORE', 'MUST_REMAIN_UNRESOLVED'), ('P6_EXTENDED', 'MUST_REMAIN_UNRESOLVED')]
for scope, g in order:
    ents = sorted(abstain_groups.get((scope, g), []))
    if not ents:
        continue
    W('**' + scope + ' · MUST_REMAIN_UNRESOLVED (' + str(ents) + ')**')
    W('')
    for e in ents:
        W('- ' + e + '（' + LAYER.get(e, '') + '）')
    W('')

W('### 3.2 逐实体完整推导链')
W('')
for entity_key in sorted(by_entity.keys()):
    ecs = [c for c in by_entity[entity_key] if c['rule_id'] == 'RB-001' and c['decision'] == 'ABSTAIN']
    if not ecs:
        continue
    ecs.sort(key=lambda c: c.get('matched_condition_id') or '')
    W('#### ' + entity_key + '（' + LAYER.get(entity_key, '') + '）· scope=' + scope_of(entity_key))
    W('')
    for i, c in enumerate(ecs, 1):
        W(render_chain(c, label=str(i)))
W('## 四、名称时间线可报（RC-001，8 个 CURRENT_COUNTERPART_ENTITY 社区）')
W('')
W('以下实体账本含 `name_forms_by_snapshot`，RC-001 给出名称形式时间线结论（`NAME_FORM_PRESENT_AT_SNAPSHOT_YEARS_AND_CURRENT`）。注意：这些实体在轴一 RB-001 上均为 MUST_REMAIN_UNRESOLVED（身份无法锚定），两轴结论正交。')
W('')
rc_idx = 0
for c in sorted(rc_present, key=lambda c: c['entity_key']):
    rc_idx += 1
    W(render_chain(c, label=str(rc_idx)))
    W('---')
    W('')

W('## 五、名称时间线不能报（RC-001，21 实体 MISSING_FEATURE）')
W('')
W('以下实体账本不含 `name_forms_by_snapshot`，RC-001 因 `MISSING_FEATURE` 弃权，无名称时间线可报。这些实体在轴一 RB-001 上均有确定的可推断性分级（见第二节）。')
W('')
for c in sorted(rc_abstain, key=lambda c: c['entity_key']):
    ek = c['entity_key']; ly = LAYER.get(ek, ''); scp = c.get('scope')
    W('- **' + ek + '**（' + ly + '）— 弃权 `MISSING_FEATURE`：缺少前提特征: name_forms_by_snapshot · scope=' + str(scp))
W('')

W('## 六、P6-Core / P6-Extended 判定明细')
W('')
W('| 实体 | scope | INFERABILITY_GRADE | EVIDENCE_GRADE | DECISION_STATUS | RB-001 条件 | RC-001 结论 |')
W('|---|---|---|---|---|---|---|')
for entity_key in sorted(by_entity.keys()):
    rb_c = [c for c in by_entity[entity_key] if c['rule_id'] == 'RB-001']
    rc_c = [c for c in by_entity[entity_key] if c['rule_id'] == 'RC-001']
    rb_grade_v = rb_c[0]['conclusion'].get('grade') if rb_c else '-'
    rb_evidence_v = rb_c[0].get('result_grade') if rb_c else '-'
    rb_decision_v = rb_c[0].get('decision') if rb_c else '-'
    rb_cond = rb_c[0].get('matched_condition_id') if rb_c else '-'
    rc_grade_v = (rc_c[0]['conclusion'].get('grade') or rc_c[0]['decision']) if rc_c else '-'
    W('| ' + entity_key + ' | ' + scope_of(entity_key) + ' | ' + rb_grade_v + ' | ' + rb_evidence_v + ' | ' + rb_decision_v + ' | ' + rb_cond + ' | ' + rc_grade_v + ' |')
W('')

W('## 七、注释（送 GPT 复审）')
W('')
W('1. **首匹配语义（GPT ruling #2）**: 每个实体按条件顺序求值，第一个成立条件产出结论链并立即终止，故 8 个 CURRENT_COUNTERPART_ENTITY 社区各仅一条 RB-001 链（`MUST_REMAIN_UNRESOLVED`，条件 `cond-2`），不再同时产出 `PARTIALLY_INFERABLE` 链。计划 §1.1 表「TRUE → 继续」已订正为首匹配生效。')
W('2. **链身份（GPT ruling #4）**: 推导链身份 = `rule_id + matched_condition_id + conclusion`；`matched_condition_id` 取 `cond-{条件索引}`（1 基），出现在每条链的 `matched_condition_id` 字段。')
W('3. **P6 范围标记（GPT ruling #3）**: 每条链带 `scope` 字段（`P6_CORE` / `P6_EXTENDED`），由实体层决定；P6-Core 的 15 个正式对象计入 DoD，P6-Extended 的 14 个对象不计入。')
W('4. **两轴正交**: 轴一 RB-001 覆盖全部 29 实体；轴二 RC-001 仅 8 个社区有名称时间线、21 个弃权。两轴结论不互相推导（如 8 社区：轴一 MUST_REMAIN_UNRESOLVED、轴二有名称时间线）。')
W('5. **分级性质**: 每条分级为确定性可推断性等级（推导链可复核），非估计量。')
W('')

out = '\n'.join(L)
open(BASE + '/report.md', 'w').write(out)
print('wrote ' + BASE + '/report.md (' + str(len(out)) + ' bytes, ' + str(len(L)) + ' lines)')
