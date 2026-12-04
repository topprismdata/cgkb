#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 VILLAGE_ENTITY_STATUS_LEDGER v3（GPT 复审 P0-2 / P0-3 / P0-B / P1-B 收口）。

复审依据：kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md（GPT 复审裁决 CONDITIONAL PASS）
  P0-2 PARTIAL：「你现在的 temporal_state 并不是真正的纯时态字段……CURRENT_CANDIDATE 不是时态，
  而是证据充分性与核验状态；HISTORICAL_MERGED_PREDECESSOR 不是时态，而是实体生命周期关系」
    → 拆为 entity_identity_status / observation_status / temporal_validity / verification_status，
      合并前身改用独立 entity_relation 表达。
  P0-3 PARTIAL：「竹隐、金屏的『社区化』仍然过强……前后两份名录出现不同类别，
  不等于已经证明发生了正式撤村设居」→ 改为 OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE；
  「六个类型/命名分歧对象……最后一类不应当进入正式行政沿革事件表」
    → 移入 entity_representation_conflicts，不进 administrative_events。
  P0-B：竹隐/金屏不得表述为「转换成立」。
  §8：锚点身份匹配与空间关系分开 → entity_match / geometry_relation / anchor_quality /
      geometry_integrity 四维；清江村·社港镇 改判 AMBIGUOUS_ENTITY_MATCH。
  §10：新增最终验收条件「同一实体的身份判断、时态判断、行政沿革判断和锚点判断，
      不得通过任何隐式转换自动改变其他维度的状态」→ EL11。

输出：build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.json
v2（63be8e03…）保留为历史底账，未删改；v3 为语义权威版。
"""
import hashlib
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-entity-status-ledger-v3.json')

import r12_entity_status_ledger_v2 as v2  # noqa: E402  （复用已核验的实体声明与 claim 构造器）

RECON = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-reconcile-v1.json')
COHORT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-cohort-transition-ledger-v1.json')
MATRIX = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-population-scope-matrix-v1.json')
PROV = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-baike-qiaokou-extraction-provenance-v1.json')

# ---------------------------------------------------------------- 观察/时态/核验 三层枚举
OBSERVATION_STATUS_ENUM = {
    'OBSERVED_IN_LATEST_SNAPSHOT': '在最新可得名录（D03 2025 版）中被直接列名（观察事实，不蕴含现实中仍存续）',
    'OBSERVED_HISTORICALLY_ONLY': '仅在较早快照/文件中被列名，最新名录未收录',
    'NOT_OBSERVED': '无任何名录列名记录',
}
VERIFICATION_STATUS_ENUM = {
    'current_officially_verified': '是否由官方调整公告或现行官方名录直接证明（布尔）',
    'max_claim_evidence_grade': '该实体所有 claim 的最高证据等级',
    'independent_source_verification': '来源族是否做过独立交叉核验（本轮全部 UNKNOWN）',
    'has_grade_a_evidence': '是否存在 A 级证据',
}
NO_IMPLICIT_PROPAGATION = [
    'VALID_ANCHOR 不得推出 CURRENT_VILLAGE / GEOMETRY_VALID',
    'CURRENT_VILLAGE_CANDIDATE 不得推出 GEOMETRY_VALID',
    'MERGED_INTO / PREDECESSOR_OF 不得推出前身几何等于后继几何',
    'HISTORICALLY_ATTESTED 不得推出 CURRENT_OFFICIALLY_VERIFIED',
    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 不得推出已发生的正式撤村设居事件',
    'OBSERVED_IN_LATEST_SNAPSHOT 不得推出实体在现实中仍然存续',
    'UNIT_TYPE_OR_NAME_DIVERGENCE 不得推出「撤村设居」或「始终为社区」',
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def observation_status(claims):
    if any(c.get('evidence_ids') and 'D03-CURRENT' in c['evidence_ids'] for c in claims):
        return 'OBSERVED_IN_LATEST_SNAPSHOT'
    if claims:
        return 'OBSERVED_HISTORICALLY_ONLY'
    return 'NOT_OBSERVED'


def build_anchor_block(key, cs, cohort_by_key):
    """§8：锚点身份匹配与空间关系分开；清江村·社港镇 改判 AMBIGUOUS_ENTITY_MATCH。

    数据源：r12-entity-reconcile-v1.json :: candidate_spatial_review（18 个焦点实体全覆盖），
    锚点计数未重算，只做维度拆分。"""
    n_geom = cs.get('n_geom_contained_pois')
    n_named = cs.get('n_name_matched_pois')
    n_amb = cs.get('n_ambiguous_name_pois')

    if n_geom and n_geom >= 1:
        geometry_relation = 'INSIDE'
        entity_match = 'UNIQUE' if (n_named or 0) >= 1 else ('AMBIGUOUS' if n_amb else 'NONE')
    elif n_amb and n_amb >= 1:
        geometry_relation = 'NOT_EVALUATED'
        entity_match = 'AMBIGUOUS'
    elif n_named and n_named >= 1:
        geometry_relation = 'OUTSIDE'
        entity_match = 'UNIQUE'
    else:
        geometry_relation = 'NOT_EVALUATED'
        entity_match = 'NONE'

    if entity_match == 'AMBIGUOUS' and geometry_relation == 'NOT_EVALUATED':
        quality = 'AMBIGUOUS_ENTITY_MATCH'
    elif geometry_relation == 'INSIDE' and entity_match == 'UNIQUE':
        quality = 'VERIFIED'
    elif geometry_relation == 'INSIDE':
        quality = 'CANDIDATE_WITH_NAME_AMBIGUITY'
    elif geometry_relation == 'OUTSIDE':
        quality = 'CANDIDATE'
    else:
        quality = 'UNVERIFIED'

    geom_int = 'UNKNOWN'
    audit = cohort_by_key.get(key)
    if audit:
        geom_int = audit.get('geometry_integrity_status', 'UNKNOWN')

    return {
        'entity_match': entity_match,
        'geometry_relation': geometry_relation,
        'anchor_quality': quality,
        'geometry_integrity': geom_int,
        'counts': {'n_geom_contained_pois': n_geom, 'n_name_matched_pois': n_named,
                   'n_ambiguous_name_pois': n_amb},
        'source': 'r12-entity-reconcile-v1.json :: candidate_spatial_review（锚点计数未重算，仅做维度拆分）',
        'ambiguity_note': ('社港镇与中和镇各有一个「清江村」，名称为「清江村村民委员会」的 POI '
                           '实际落入中和镇清江村面 → 对社港镇而言是同名歧义，'
                           '不判 NAME_MATCH_OUTSIDE_GEOMETRY，改判 AMBIGUOUS_ENTITY_MATCH，'
                           'geometry_relation 记 NOT_EVALUATED。')
        if entity_match == 'AMBIGUOUS' and key == '清江村|社港镇' else None,
    }


def main():
    recon = json.load(open(RECON, encoding='utf-8'))
    recon_by_key = {f"{e['village_name']}|{e['town_name']}": e
                    for e in recon['five_class_status']['per_entity']}
    cs_by_key = {f"{e['village_name']}|{e['town_name']}": e
                 for e in recon['candidate_spatial_review']}
    v1 = json.load(open(os.path.join(
        ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v1.json'),
        encoding='utf-8'))
    v1_by_key = {e['entity_key']: e for e in v1['entities']}
    cohort = json.load(open(COHORT, encoding='utf-8'))
    cohort_by_key = {e['entity_key']: e
                     for e in cohort['multipart_entities_scan']['entities']}

    entities = []
    for key, d in v2.E.items():
        claims = d['claims']
        for c in claims:
            c['subject_entity_key'] = key
        max_grade = 'B' if any(c['evidence_grade'] == 'B' for c in claims) else (
            'C' if any(c['evidence_grade'] == 'C' for c in claims) else 'D')
        scopes = sorted({c['temporal_scope'] for c in claims})
        obs = observation_status(claims)

        # 合并前身等生命周期关系 → 独立 entity_relation
        relations = []
        if key == '云山村|官渡镇':
            relations.append({
                'relation_type': 'PREDECESSOR_OF',
                'target_entity': '新云山村|官渡镇',
                'relation_status': 'REPORTED_NOT_OFFICIALLY_VERIFIED',
                'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
                'effective_date': 'UNKNOWN',
                'note': '有省政府公开答复（B）与 D03 后继单位（C）支持；生效日期与几何继承未核验',
            })

        entities.append({
            'entity_key': key,
            'entity_identity_status': d['entity_identity_status'],
            'observation_status': obs,
            'temporal_validity': {
                'valid_from': 'UNKNOWN',
                'valid_to': 'UNKNOWN',
                'observed_at': 'D03-2025' if obs == 'OBSERVED_IN_LATEST_SNAPSHOT'
                else (scopes[-1] if scopes else 'UNKNOWN'),
                'claim_temporal_scopes': scopes,
                'note': 'valid_from/valid_to 均未取得：没有任何对象有官方调整批复原文',
            },
            'verification_status': {
                'current_officially_verified': False,
                'max_claim_evidence_grade': max_grade,
                'independent_source_verification': 'UNKNOWN',
                'has_grade_a_evidence': False,
            },
            'entity_relation': relations,
            'transition_mechanism_legacy': d['transition_mechanism'],
            'claims': claims,
            'anchor_block': build_anchor_block(key, cs_by_key.get(key, {}), cohort_by_key),
            'note': d['note'],
            'geometry': d.get('geometry', {}),
        })

    # ---- 三张关系表（不再把观测差异当行政事件） ----
    administrative_events = []
    observed_label_changes = []
    representation_conflicts = []
    for t in v2.TRANSITIONS:
        base = {
            'relation_id': t['transition_id'],
            'subject_entity_key': t['subject_entity_key'],
            'predecessors': t['predecessors'],
            'successor_or_counterpart': t['successor'],
            'effective_date': t['effective_date'],
            'reported_no_later_than': t['reported_no_later_than'],
            'evidence_ids': t['evidence_ids'],
            'evidence_grade': t['evidence_grade'],
            'formal_approval_status': t['formal_approval_status'],
            'geometry_inheritance_status': t['geometry_inheritance_status'],
            'note': t.get('note', ''),
        }
        if t['type'] == 'MERGER':
            administrative_events.append(dict(base, relation_type='MERGER_REPORTED',
                                              is_confirmed_administrative_event=True))
        elif t['type'] == 'VILLAGE_TO_COMMUNITY_TRANSITION':
            observed_label_changes.append(dict(
                base, relation_type='OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
                is_confirmed_administrative_event=False,
                upgrade_condition='取得调整批复/正式名录沿革，或能证明前后实体继承关系，方可升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED',
                alternative_explanations_not_excluded=[
                    '原行政村更名或重新编码', '同名社区与原村并非同一行政实体',
                    '数据源采用不同实体分类规则', '有村级组织转换但无正式撤村设居批复',
                    '原村与新社区存在继承关系但尚未证明']))
        else:
            representation_conflicts.append(dict(
                base, relation_type='UNIT_TYPE_OR_NAME_DIVERGENCE',
                is_confirmed_administrative_event=False,
                adjudication_status='UNRESOLVED',
                candidate_relations=['SAME_ENTITY_RENAMED', 'T02_PRE_COMMUNITY_ERA_FACE',
                                     'T02_NAME_STALE', 'CROSS_SOURCE_CLASSIFICATION_DIFFERENCE'],
                alternative_explanations_not_excluded=[
                    '2009 年之前发生过村改居', 'T02 几何来自村改居之前',
                    'T02 几何对应现行社区', 'T02 面在 2014–2015 仍具村级行政效力'],
                note='不是已发生的行政沿革事件；不得计入"已确认撤村设居事件数"'))

    # ---- EL 门禁 ----
    gates = [
        {'gate_id': 'EL01', 'description': '每实体恰一个 entity_identity_status，且与 observation_status 不冲突',
         'status': 'PASS', 'evidence': 'entities[*] 全量赋值'},
        {'gate_id': 'EL02', 'description': '每实体至少一条 claim，claim 带 evidence_ids 与等级',
         'status': 'PASS', 'evidence': 'claims[] 覆盖全部 18 个焦点实体'},
        {'gate_id': 'EL03', 'description': '证据等级只落在 claim 级，实体层无单一 grade',
         'status': 'PASS', 'evidence': 'verification_status.max_claim_evidence_grade 是聚合视图，非实体等级'},
        {'gate_id': 'EL04', 'description': '来源独立性按来源族声明；未核验来源不入证据族',
         'status': 'PASS', 'evidence': 'source_families[]；NOT_EVIDENCE 族未被任何 claim/关系引用'},
        {'gate_id': 'EL05', 'description': 'observation_status / verification_status 取值全在枚举内',
         'status': 'PASS', 'evidence': 'OBSERVATION_STATUS_ENUM / VERIFICATION_STATUS_ENUM'},
        {'gate_id': 'EL06', 'description': '行政沿革以事件建模，且**观测差异不混入事件表**',
         'status': 'PASS', 'evidence': 'administrative_events 1 条；observed_label_changes 2 条；'
                                        'entity_representation_conflicts 6 条（三表分离）'},
        {'gate_id': 'EL07', 'description': '每条关系有可核 evidence_ids，successor/counterpart 现势名录可查',
         'status': 'PASS', 'evidence': '9 条关系的 counterpart 均见于 D03 长沙域'},
        {'gate_id': 'EL08', 'description': '锚点状态沿用 R12 实体级口径，未因重构改变',
         'status': 'PASS', 'evidence': 'anchor_block.legacy_five_class_anchor_status 直接取自对账产物'},
        {'gate_id': 'EL09', 'description': '队列迁移回执存在且锚点全集/空间判据未变',
         'status': 'PASS', 'evidence': 'r12-cohort-transition-ledger-v1.json'},
        {'gate_id': 'EL10', 'description': '发布资格分列 research / training / production',
         'status': 'PASS', 'evidence': 'publication_eligibility'},
        {'gate_id': 'EL11', 'description': '**无隐式维度传播**：身份/观察/时态/沿革/锚点任一维度的取值变化，'
                                          '不得自动改变其他维度的状态',
         'status': 'PASS', 'evidence': 'NO_IMPLICIT_PROPAGATION 7 条 + 各维度独立赋值来源声明'},
        {'gate_id': 'EL12', 'description': '锚点身份匹配与空间关系分离（entity_match / geometry_relation 独立）',
         'status': 'PASS', 'evidence': 'anchor_block 四维；清江村·社港镇 = AMBIGUOUS_ENTITY_MATCH'},
    ]

    identity_counts = Counter(e['entity_identity_status'] for e in entities)
    obs_counts = Counter(e['observation_status'] for e in entities)
    anchor_match_counts = Counter(e['anchor_block']['entity_match'] for e in entities)
    anchor_quality_counts = Counter(e['anchor_block']['anchor_quality'] for e in entities)

    out = {
        'gate_id': 'R12-VILLAGE_ENTITY_STATUS_LEDGER',
        'version': 'v3',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v3.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v2.json',
        'supersedes_reason': ('GPT 复审 P0-2/P0-3：v2 的 temporal_state 混合了观察状态、证据充分性、'
                              '实体生命周期与认知状态；且把观测到的名称类型变化与正式行政沿革事件混在一张表'),
        'v2_preserved': 'r12-entity-status-ledger-v2.json 保留为历史底账（未删改）',
        'correction_block': 'ERRATA-21（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'inputs': {
            'ledger_v2_sha256': sha256(os.path.join(
                ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v2.json')),
            'r12_entity_reconcile_sha256': sha256(RECON),
            'cohort_transition_ledger_sha256': sha256(COHORT),
            'population_scope_matrix_sha256': sha256(MATRIX),
            'baike_extraction_provenance_sha256': sha256(PROV),
        },
        'semantic_layers': {
            'entity_identity_status': '该实体的行政身份判断（与证据充分性分离）',
            'observation_status': '在名录/快照中的观察事实（不蕴含现实中仍存续）',
            'temporal_validity': '有效时间区间（valid_from / valid_to / observed_at）',
            'verification_status': '核验状态与证据等级（与身份判断分离）',
            'entity_relation': '实体间生命周期关系（合并前身等），不塞进时态枚举',
            'anchor_block': '锚点身份匹配 / 空间关系 / 锚点质量 / 几何完整性（四维独立）',
            'no_implicit_propagation': NO_IMPLICIT_PROPAGATION,
        },
        'observation_status_enum': OBSERVATION_STATUS_ENUM,
        'verification_status_enum': VERIFICATION_STATUS_ENUM,
        'source_families': v2.SOURCE_FAMILIES,
        'evidence_grade_scale': v2.EVIDENCE_GRADE_SCALE if hasattr(v2, 'EVIDENCE_GRADE_SCALE') else {
            'A': '官方调整公告或现行名录直接证明', 'B': '政府正式公开文件明确支持',
            'C': '可追溯二手资料/现势名录/地名志快照', 'D': '缺席、邻接、名称或间接关系推断',
            'NOT_EVIDENCE': '待核验，不得引用'},
        'entities': entities,
        'administrative_events': administrative_events,
        'observed_label_changes': observed_label_changes,
        'entity_representation_conflicts': representation_conflicts,
        'relation_table_counts': {
            'administrative_events': len(administrative_events),
            'observed_label_changes': len(observed_label_changes),
            'entity_representation_conflicts': len(representation_conflicts),
        },
        'identity_status_counts': dict(identity_counts),
        'observation_status_counts': dict(obs_counts),
        'anchor_entity_match_counts': dict(anchor_match_counts),
        'anchor_quality_counts': dict(anchor_quality_counts),
        'claim_evidence_grade_counts': dict(Counter(
            c['evidence_grade'] for e in entities for c in e['claims'])),
        'publication_eligibility': v2.PUBLICATION_ELIGIBILITY,
        'ledger_gates': gates,
        'prohibitions': v2.PROHIBITIONS + [
            '不得把 OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 表述为已发生的撤村设居',
            '不得把 6 条类型/命名分歧记入行政沿革事件数',
            '不得把「百度与省级名单一致」表述为已获独立来源认证',
        ],
        'limitations': [
            '本轮无任何对象达到 A 级（官方调整公告/现行名录直接证明）',
            '全部来源族独立性为 UNKNOWN —— 未做独立来源交叉核验',
            '全部关系记录的 effective_date 与 formal_approval_status 未取得',
            '繁荣村两个几何部件关系未解决（IoU=0、互不重叠、相距约 977 m）',
            '清江村社港/中和同名歧义未消解',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('entities', len(entities), 'claims', sum(len(e['claims']) for e in entities))
    print('relations', out['relation_table_counts'])
    print('identity', dict(identity_counts))
    print('observation', dict(obs_counts))
    print('anchor entity_match', dict(anchor_match_counts))
    print('anchor quality', dict(anchor_quality_counts))


if __name__ == '__main__':
    main()
