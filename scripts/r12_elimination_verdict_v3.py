#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 排除法结论 v3（GPT 复审 P0-3 / P0-B 收口）。

复审依据：kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md
  P0-3 PARTIAL / P0-B：
  「竹隐、金屏的『社区化』仍然过强……前后两份名录出现不同类别，不等于已经证明发生了正式撤村设居」
    → 类别名改为 OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE（跨时间观测到的类型变化，正式转制未证）；
      只有取得调整批复/正式名录沿革/继承关系证明，方可升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED。
  「六个类型/命名分歧对象……不应当进入正式行政沿革事件表」→ 单列 entity_representation_conflicts。

v3 四类（GPT 建议的分类体系）：
  MERGER_REPORTED 1 / OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 2 /
  UNIT_TYPE_OR_NAME_DIVERGENCE 6 / CURRENT_VILLAGE_CANDIDATE 6 = 15

输出：build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.json
v2（0c4f67af…）保留为历史底账，未删改。
"""
import hashlib
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-elimination-verdict-v3.json')
ELIM = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-gap-village-elimination-v1.json')
LEDGER = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.json')
COHORT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-cohort-transition-ledger-v1.json')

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
     '有 B 级直接沿革材料（省政府公开答复）支持的合并前身；后继单位已识别，但生效日期与几何继承未核验'),
    ('OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
     '跨时间名录观测到「村 → 社区」的名称/类别变化；**正式撤村设居未证**（无调整批复、无继承关系证明）'),
    ('UNIT_TYPE_OR_NAME_DIVERGENCE',
     '历史名录记为社区、T02 记为同名村面、D03 现势为同名社区 → 跨来源实体表示冲突，方向未定'),
    ('CURRENT_VILLAGE_CANDIDATE',
     '现行行政村候选（B 级历史/业务身份支持，或 C 级快照+D03 双数据集佐证）；非官方确认现行'),
])

UPGRADE_CONDITIONS = {
    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE':
        '升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED 需：①官方调整批复/正式名录沿革，'
        '或②能证明前后实体继承关系的材料',
    'UNIT_TYPE_OR_NAME_DIVERGENCE':
        '定案需：现行社区面采集或官方名录，能判定 T02 面对应哪一行政单位',
    'MERGER_REPORTED':
        '定案需：合并的正式批复与生效日期，以及后继单位的几何继承证据',
    'CURRENT_VILLAGE_CANDIDATE':
        '升级为现行官方确认需：A 级证据（官方现行名录/调整批复原文）',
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
    cohort = json.load(open(COHORT, encoding='utf-8'))
    led_by = {e['entity_key']: e for e in led['entities']}
    rel_by = {}
    for tbl in ('administrative_events', 'observed_label_changes', 'entity_representation_conflicts'):
        for r in led[tbl]:
            rel_by.setdefault(r['subject_entity_key'], []).append(dict(r, table=tbl))

    rows = []
    for v in elim['villages']:
        k = f"{v['village']}|{v['town']}"
        e = led_by[k]
        rels = rel_by.get(k, [])
        rows.append({
            'entity_key': k,
            'village': v['village'], 'town': v['town'], 'county': v['county'],
            'village_code': e.get('village_code') or v.get('t02_code'),
            'v1_verdict': v['verdict'],
            'v2_verdict': 'SUPERSEDED_BY_V3',
            'v3_category': CATEGORY[k],
            'v3_verdict': f"{CATEGORY[k]}",
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'temporal_validity': e['temporal_validity'],
            'verification_status': e['verification_status'],
            'entity_relation': e['entity_relation'],
            'relation_records': [{'relation_id': r['relation_id'], 'table': r['table'],
                                   'relation_type': r['relation_type'],
                                   'is_confirmed_administrative_event': r['is_confirmed_administrative_event'],
                                   'effective_date': r['effective_date'],
                                   'formal_approval_status': r['formal_approval_status']}
                                  for r in rels],
            'anchor_block': e['anchor_block'],
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'max_claim_evidence_grade': e['verification_status']['max_claim_evidence_grade'],
            'upgrade_condition': UPGRADE_CONDITIONS[CATEGORY[k]],
            'v1_verdict_status': 'SUPERSEDED_BY_V3（v1/v2 词表保留在各自产物中，不删改）',
        })
    for v in elim.get('removed_members', []):
        k = f"{v['village']}|{v['town']}"
        e = led_by[k]
        audit = next((a for a in cohort['multipart_entities_scan']['entities']
                      if a['entity_key'] == k), {})
        rows.append({
            'entity_key': k,
            'village': v['village'], 'town': v['town'], 'county': v['county'],
            'v1_verdict': v.get('verdict_after'),
            'v2_verdict': 'SUPERSEDED_BY_V3',
            'v3_category': 'OUT_OF_NO_ANCHOR_COHORT',
            'v3_verdict': 'OUT_OF_NO_ANCHOR_COHORT__ENTITY_LEVEL_VALID_ANCHOR__GEOMETRY_UNRESOLVED',
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'temporal_validity': e['temporal_validity'],
            'verification_status': e['verification_status'],
            'entity_relation': e['entity_relation'],
            'relation_records': [],
            'anchor_block': e['anchor_block'],
            'component_geometry_audit': {
                'n_components': audit.get('n_components'),
                'entity_anchor_count': audit.get('entity_anchor_count'),
                'component_anchor_count': audit.get('component_anchor_count'),
                'component_coverage_status': audit.get('component_coverage_status'),
                'geometry_integrity_status': audit.get('geometry_integrity_status'),
            },
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'max_claim_evidence_grade': e['verification_status']['max_claim_evidence_grade'],
            'upgrade_condition': '几何完整性需独立审计：两部件 IoU=0、互不重叠、相距约 977 m，'
                                 '不得断言属同一多部件行政几何对象',
            'v1_verdict_status': 'SUPERSEDED_BY_V3',
        })

    cohort_rows = [r for r in rows if r['v3_category'] != 'OUT_OF_NO_ANCHOR_COHORT']
    cat_counts = Counter(r['v3_category'] for r in cohort_rows)

    out = {
        'gate_id': 'R12-ELIMINATION-VERDICT-V3',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_elimination_verdict_v3.py',
        'supersedes': ('build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v2.json '
                       ':: entities[].v2_verdict'),
        'supersedes_scope': '只取代类别词表与实体维度；v1/v2 词表与成员名单一律保留不改',
        'correction_block': 'ERRATA-21（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'inputs': {
            'elimination_v1_sha256': sha256(ELIM),
            'entity_status_ledger_v3_sha256': sha256(LEDGER),
            'cohort_transition_ledger_sha256': sha256(COHORT),
        },
        'vocabulary': VOCAB,
        'upgrade_conditions': UPGRADE_CONDITIONS,
        'category_counts': dict(cat_counts),
        'total_cohort': len(cohort_rows),
        'closure_conditions': {
            'research_screening_snapshot': 'FROZEN_RESEARCH_SCREENING_SNAPSHOT（需在文件首页注明'
                                            '不等于正式行政建制分类的最终冻结）',
            'administrative_truth': 'fully_verified = false',
            'geometry_truth': 'fully_verified = false',
            'training_authorized': False,
            'production_authorized': False,
            'G10_G11': 'NOT_RELEASED',
        },
        'entities': rows,
        'notes': [
            '「撤村设居」在本轮**无可证实例**；「拆分」本轮亦无可证实例',
            'MERGED_INTO / PREDECESSOR_OF 不蕴含前身几何等于后继几何',
            'VALID_ANCHOR 不蕴含现行行政村、不蕴含几何正确、不蕴含空间归属无歧义',
            '清江村·社港镇为同名歧义（AMBIGUOUS_ENTITY_MATCH），不判 NAME_MATCH_OUTSIDE_GEOMETRY',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('cohort rows', len(cohort_rows), 'categories', dict(cat_counts))


if __name__ == '__main__':
    main()
