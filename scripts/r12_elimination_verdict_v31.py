#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 排除法结论 v3.1（由账本 v3.1 派生，GPT 第二轮复审要求）。

与 v3 的差别：
  - 分类四类不变（MERGER_REPORTED 1 / OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 2 /
    UNIT_TYPE_OR_NAME_DIVERGENCE 6 / CURRENT_VILLAGE_CANDIDATE 6 = 15），
    但每个对象补上 **entity_layer / counterpart_entity_key / relation_status**，
    并明确写清："现势社区的观察不构成历史村实体的现势存在证明"。

输出：build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.1.json
"""
import hashlib
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-elimination-verdict-v3.1.json')
LEDGER = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.1.json')
ELIM = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-gap-village-elimination-v1.json')

CATEGORY = {
    '云山村|官渡镇': 'MERGER_REPORTED',
    '竹隐村|新港镇': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
    '金屏村|跳马镇': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
    '金盆丘村|青竹湖镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '新源村|青竹湖镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '霞凝村|青竹湖镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '植基村|青竹湖镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '兴联村|新港镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '新安寺村|新港镇': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
    '蓝塘寺村|乔口镇': 'CURRENT_VILLAGE_CANDIDATE',
    '永福村|永和镇': 'CURRENT_VILLAGE_CANDIDATE',
    '合金村|横市镇': 'CURRENT_VILLAGE_CANDIDATE',
    '福胜村|雨敞坪镇': 'CURRENT_VILLAGE_CANDIDATE',
    '华鑫市村|道林镇': 'CURRENT_VILLAGE_CANDIDATE',
    '清江村|社港镇': 'CURRENT_VILLAGE_CANDIDATE',
}

VOCAB = OrderedDict([
    ('MERGER_REPORTED',
     '有 B 级直接沿革材料（省政府公开答复）支持的合并前身；正式批复未取得，生效日期未知，几何继承未证'),
    ('OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
     '跨时间名录观测到「村 → 社区」的名称/类别变化；**正式撤村设居未证**（无调整批复、无继承关系证明）'),
    ('UNIT_TYPE_OR_NAME_DIVERGENCE',
     '历史名录记为社区、T02 记为同名村面、D03 现势为同名社区 → 跨来源实体表示冲突，方向未定'),
    ('CURRENT_VILLAGE_CANDIDATE',
     '现行行政村候选（B 级历史/业务身份支持，或 C 级快照+D03 双数据集佐证）；非官方确认现行'),
])
UPGRADE = {
    'MERGER_REPORTED': '定案需合并的正式批复与生效日期，以及后继单位的几何继承证据',
    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE':
        '升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED 需：①官方调整批复/正式名录沿革，或②继承关系证明',
    'UNIT_TYPE_OR_NAME_DIVERGENCE': '定案需：现行社区面采集或官方名录，能判定 T02 面对应哪一行政单位',
    'CURRENT_VILLAGE_CANDIDATE': '升级为现行官方确认需：A 级证据（官方现行名录/调整批复原文）',
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    elim = json.load(open(ELIM, encoding='utf-8'))
    led = json.load(open(LEDGER, encoding='utf-8'))
    by = {e['entity_key']: e for e in led['entities']}
    rel_by = {}
    for tbl in ('administrative_events', 'observed_label_changes', 'entity_representation_conflicts'):
        for r in led[tbl]:
            rel_by.setdefault(r['subject_entity_key'], []).append(dict(r, table=tbl))

    rows = []
    for v in elim['villages']:
        k = f"{v['village']}|{v['town']}"
        e = by[k]
        rels = rel_by.get(k, [])
        counterpart = None
        for r in e.get('entity_relation', []):
            if r.get('target_entity'):
                counterpart = r['target_entity']
        rows.append({
            'entity_key': k,
            'village': v['village'], 'town': v['town'], 'county': v['county'],
            'v3_category': CATEGORY[k],
            'v3.1_category': CATEGORY[k],
            'v3.1_verdict': CATEGORY[k],
            'entity_layer': e['entity_layer'],
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'counterpart_entity_key': counterpart,
            'counterpart_observation_status': (by[counterpart]['observation_status']
                                               if counterpart and counterpart in by else None),
            'counterpart_is_separate_entity': bool(counterpart),
            'observation_transfer_note': (
                '历史村实体的 observation_status **不因**现势同名社区的出现而升为 '
                'OBSERVED_IN_LATEST_SNAPSHOT；现势社区是独立实体（另立一条），'
                '两者之间只有 UNRESOLVED 的候选对应关系。'
                if e['entity_layer'] == 'HISTORICAL_PREDECESSOR' else
                '该实体本身在最新名录中以同名同类型出现 → 现势观察归属于本实体。'),
            'verification_status': e['verification_status'],
            'temporal_validity': e['temporal_validity'],
            'relation_records': [{'relation_id': r['relation_id'], 'table': r['table'],
                                   'relation_type': r['relation_type'],
                                   'relation_status': r.get('relation_status'),
                                   'is_confirmed_administrative_event': r.get('is_confirmed_administrative_event'),
                                   'effective_date': r['effective_date'],
                                   'formal_approval_status': r.get('formal_approval_status'),
                                   'administrative_event_verification': r.get('administrative_event_verification')}
                                  for r in rels],
            'anchor_block': e['anchor_block'],
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'max_claim_administrative_evidence_grade': e['verification_status']['max_claim_administrative_evidence_grade'],
            'upgrade_condition': UPGRADE[CATEGORY[k]],
        })
    for v in elim.get('removed_members', []):
        k = f"{v['village']}|{v['town']}"
        e = by[k]
        rows.append({
            'entity_key': k, 'village': v['village'], 'town': v['town'], 'county': v['county'],
            'v3_category': 'OUT_OF_NO_ANCHOR_COHORT',
            'v3.1_category': 'OUT_OF_NO_ANCHOR_COHORT',
            'v3.1_verdict': 'OUT_OF_NO_ANCHOR_COHORT__ENTITY_LEVEL_VALID_ANCHOR__GEOMETRY_UNRESOLVED',
            'entity_layer': e['entity_layer'],
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'counterpart_entity_key': None, 'counterpart_observation_status': None,
            'counterpart_is_separate_entity': False,
            'observation_transfer_note': '繁荣村两部件关系未解决；实体级 VALID_ANCHOR 不蕴含几何正确',
            'verification_status': e['verification_status'],
            'temporal_validity': e['temporal_validity'],
            'relation_records': [],
            'anchor_block': e['anchor_block'],
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'max_claim_administrative_evidence_grade': e['verification_status']['max_claim_administrative_evidence_grade'],
            'upgrade_condition': '几何完整性需独立审计（两部件 IoU=0、互不重叠、最近间距约 977 m）',
        })

    cohort_rows = [r for r in rows if r['v3.1_category'] != 'OUT_OF_NO_ANCHOR_COHORT']
    counterparts = [r for r in rows if r.get('counterpart_is_separate_entity')]

    out = {
        'gate_id': 'R12-ELIMINATION-VERDICT-V3.1',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_elimination_verdict_v31.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.json',
        'supersedes_scope': '只补 entity_layer / counterpart / relation_status 与观察状态更正；四类词表不变',
        'correction_block': 'ERRATA-23（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'inputs': {
            'entity_status_ledger_v3.1_sha256': sha256(LEDGER),
            'elimination_v1_sha256': sha256(ELIM),
        },
        'vocabulary': VOCAB,
        'upgrade_conditions': UPGRADE,
        'category_counts': dict(Counter(r['v3.1_category'] for r in cohort_rows)),
        'total_cohort': len(cohort_rows),
        'counterpart_pairs': [{
            'historical_entity_key': r['entity_key'],
            'counterpart_entity_key': r['counterpart_entity_key'],
            'historical_observation_status': r['observation_status'],
            'counterpart_observation_status': r['counterpart_observation_status'],
            'relation_status': 'UNRESOLVED',
        } for r in counterparts],
        'closure_conditions': {
            'research_screening_snapshot': 'FROZEN_RESEARCH_SCREENING_SNAPSHOT（首页须注明不等于正式行政建制分类的最终冻结）',
            'administrative_truth': 'fully_verified = false',
            'geometry_truth': 'fully_verified = false',
            'training_authorized': False, 'production_authorized': False, 'G10_G11': 'NOT_RELEASED',
        },
        'entities': rows,
        'notes': [
            '「撤村设居」本轮无可证实例；「拆分」本轮无可证实例',
            '现势社区的观察**不构成**历史村实体的现势存在证明',
            'VALID_ANCHOR 不蕴含现行行政村、不蕴含几何正确、不蕴含空间归属无歧义',
            '清江村·社港镇为同名歧义（AMBIGUOUS_ENTITY_MATCH）',
            'AMap POI 的行政身份证据等级上限 C，空间观测质量单列',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('cohort', len(cohort_rows), 'categories', out['category_counts'])
    print('counterpart pairs', len(counterparts))


if __name__ == '__main__':
    main()
