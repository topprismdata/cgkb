#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 排除法结论 v2 词表(GPT 勘误第 20 块 P0-1/P0-2/P0-3 的落地产物)。

v1 的 verdict 词表把三件事压在一个词里：
  「行政实体身份结论」×「时态」×「转制机制」。
GPT 要求分列，并要求把 15 个对象的分类按**转制类别**（合并/拆分/社区化/撤村设居/现行村候选）
分列统计，而不是按我自定义的因果词。

本脚本读：
  - r12-gap-village-elimination-v1.json   （v1 名单与 v1 verdict，保留不动）
  - r12-entity-status-ledger-v2.json       （v2 正交三维度与 claim 级证据）
输出：
  r12-elimination-verdict-v2.json  —— 逐实体 v1→v2 映射 + 四类转制分列统计
"""
import hashlib
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-elimination-verdict-v2.json')
ELIM = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-gap-village-elimination-v1.json')
LEDGER = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v2.json')

# entity_key -> (转制类别, v2 verdict)
V2 = {
    '云山村|官渡镇': ('MERGER__合并',
                      'HISTORICAL_MERGED_PREDECESSOR__MERGED_INTO_NEW_YUNSHAN_VILLAGE'),
    '竹隐村|新港镇': ('VILLAGE_TO_COMMUNITY__社区化',
                      'VILLAGE_TO_COMMUNITY_TRANSITION__EFFECTIVE_DATE_UNDATED'),
    '金屏村|跳马镇': ('VILLAGE_TO_COMMUNITY__社区化',
                      'VILLAGE_TO_COMMUNITY_TRANSITION__EFFECTIVE_DATE_UNDATED'),
    '金盆丘村|青竹湖镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                          'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '新源村|青竹湖镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                        'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '霞凝村|青竹湖镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                        'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '植基村|青竹湖镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                        'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '兴联村|新港镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                      'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '新安寺村|新港镇': ('UNIT_TYPE_NAME_DIVERGENCE__类型/命名分歧(撤村设居未证)',
                        'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH'),
    '蓝塘寺村|乔口镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                        'CURRENT_VILLAGE_CANDIDATE__HISTORICAL_B'),
    '永福村|永和镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                      'CURRENT_VILLAGE_CANDIDATE__HISTORICAL_B__ESTABLISHMENT_MECHANISM_NOT_ESTABLISHED'),
    '合金村|横市镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                      'CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C'),
    '福胜村|雨敞坪镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                        'CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C'),
    '华鑫市村|道林镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                        'CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C'),
    '清江村|社港镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                      'CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C__SAME_NAME_AMBIGUITY'),
    '云山村|横市镇': ('CURRENT_VILLAGE_CANDIDATE__现行行政村候选',
                      'CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C'),
}

VERBATIM_VOCAB = OrderedDict([
    ('HISTORICAL_MERGED_PREDECESSOR__MERGED_INTO_NEW_YUNSHAN_VILLAGE',
     '该实体在 ≤2022-04-18 前已被合并进新云山村；现势名录中无同名单位，后继单位已识别（B 级省政府公开答复 + C 级 D03 后继单位）'),
    ('VILLAGE_TO_COMMUNITY_TRANSITION__EFFECTIVE_DATE_UNDATED',
     '该实体在快照区间内由行政村变为社区（村→社区转换成立）；生效日期不可考，形式批准文件未取得'),
    ('COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT__T02_NAME_FORM_MISMATCH',
     '最早可得快照(2009)即为社区形态 → **不能断言「撤村设居」**；T02(2014–2015) 却是同名「村」面，两来源时间区间重叠，属类型/命名分歧'),
    ('CURRENT_VILLAGE_CANDIDATE__HISTORICAL_B',
     '有 B 级政府公开文件支持的**现行行政村候选**（历史时点），非「官方确认现行」'),
    ('CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C',
     '有快照 + D03 现势名录双数据集佐证（C 级）的现行行政村候选'),
    ('CURRENT_VILLAGE_CANDIDATE__CROSS_DATASET_CORROBORATED_C__SAME_NAME_AMBIGUITY',
     '同上，但存在同名实体（社港镇/中和镇各一），锚点名称匹配为歧义'),
    ('CURRENT_VILLAGE_CANDIDATE__HISTORICAL_B__ESTABLISHMENT_MECHANISM_NOT_ESTABLISHED',
     '同上；另「系本级新设」的成立机制无任何可采信证据（NOT_ESTABLISHED）'),
])


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    elim = json.load(open(ELIM, encoding='utf-8'))
    led = json.load(open(LEDGER, encoding='utf-8'))
    led_by = {e['entity_key']: e for e in led['entities']}

    rows = []
    for v in elim['villages']:
        key = f"{v['village']}|{v['town']}"
        cat, verdict = V2[key]
        e = led_by[key]
        rows.append({
            'entity_key': key,
            'village': v['village'], 'town': v['town'], 'county': v['county'],
            'v1_verdict': v['verdict'],
            'v2_transition_category': cat,
            'v2_verdict': verdict,
            'entity_identity_status': e['entity_identity_status'],
            'temporal_state': e['temporal_state'],
            'transition_mechanism': e['transition_mechanism'],
            'anchor_status': e.get('anchor_status'),
            'claim_evidence_grades': sorted({c['evidence_grade'] for c in e['claims']}),
            'max_claim_evidence_grade': 'B' if any(c['evidence_grade'] == 'B' for c in e['claims']) else 'C',
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'transition_ids': [t['transition_id'] for t in led['transitions']
                               if t['subject_entity_key'] == key],
            'temporal_scope_of_claims': sorted({c['temporal_scope'] for c in e['claims']}),
            'v1_verdict_status': 'SUPERSEDED_BY_V2（v1 词表保留在 r12-gap-village-elimination-v1.json，不删改）',
        })
    for v in elim.get('removed_members', []):
        key = f"{v['village']}|{v['town']}"
        e = led_by[key]
        rows.append({
            'entity_key': key,
            'village': v['village'], 'town': v['town'], 'county': v['county'],
            'v1_verdict': v.get('verdict_after'),
            'v2_transition_category': 'NOT_IN_COHORT__实体级已有锚点(移出无锚点队列)',
            'v2_verdict': 'OUT_OF_NO_ANCHOR_COHORT__ENTITY_LEVEL_VALID_ANCHOR__GEOMETRY_CONFLICT_OPEN',
            'entity_identity_status': e['entity_identity_status'],
            'temporal_state': e['temporal_state'],
            'transition_mechanism': e['transition_mechanism'],
            'anchor_status': 'VALID_ANCHOR',
            'claim_evidence_grades': sorted({c['evidence_grade'] for c in e['claims']}),
            'max_claim_evidence_grade': 'B',
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'transition_ids': [],
            'temporal_scope_of_claims': sorted({c['temporal_scope'] for c in e['claims']}),
            'v1_verdict_status': 'SUPERSEDED_BY_V2',
        })

    cat_counts = Counter(r['v2_transition_category'] for r in rows if r['entity_key'] != '繁荣村|坝塘镇')
    verdict_counts = Counter(r['v2_verdict'] for r in rows if r['entity_key'] != '繁荣村|坝塘镇')

    out = {
        'gate_id': 'R12-ELIMINATION-VERDICT-V2',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_elimination_verdict_v2.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-gap-village-elimination-v1.json :: villages[].verdict',
        'supersedes_scope': '只取代 verdict 词表；v1 名单成员、证据串、v1 词表本身一律保留不改',
        'inputs': {
            'elimination_v1_sha256': sha256(ELIM),
            'entity_status_ledger_v2_sha256': sha256(LEDGER),
        },
        'vocabulary': VERBATIM_VOCAB,
        'transition_category_counts': dict(cat_counts),
        'verdict_counts': dict(verdict_counts),
        'entities': rows,
        'notes': [
            'v2 把「身份 / 时态 / 转制机制 / 锚点」四件事分列；实体级条目不再用单一布尔词',
            '「撤村设居」在本轮**没有可证实例**：6 个青竹湖/新港对象最早快照(2009)即为社区',
            '「拆分」在本轮**没有可证实例**',
            '仍然没有任何对象达到 A 级；所有 transition 的生效日期与形式批准文件均未取得',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('rows', len(rows))
    print('category counts', dict(cat_counts))
    print('verdict counts', dict(verdict_counts))


if __name__ == '__main__':
    main()
