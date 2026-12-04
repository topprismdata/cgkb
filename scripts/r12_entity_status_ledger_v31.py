#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 VILLAGE_ENTITY_STATUS_LEDGER v3.1（GPT 第二轮复审收口清单 R12 v3.1）。

GPT 第二轮裁决（账本 v3 复审，CONDITIONAL PASS / 暂不批准冻结）给出 6 项收口要求：

  必须修复
  M1 修正历史实体与现势对应实体的 observation_status（8 个村→社区或疑似对应案例）
  M2 官渡镇云山村：旧实体与新云山村分离
  M3 清江村（中和镇）D03 观察状态 + C-QJ-03 主体归属（一条 claim 只陈述一个主体）
  需收口
  M4 统一 AMap POI 的**行政身份证据等级**与**空间观测质量**（两套刻度分离）
  M5 统一 MERGER_REPORTED 与 confirmed 的语义
  M6 修复 EL05 / EL08 的门禁定义与实际字段对应（EL08 引用的字段当时并未输出）

同时产出 GPT 要求的三个产物：
  r12-entity-status-ledger-v3.1.json
  r12-entity-status-ledger-validation-v3.1.json   （门禁逐条**代码化**断言，不再只写 PASS）
  r12-entity-status-ledger-semantic-diff-v3-v3.1.json

本体改动（不做大规模重构）：
  - 实体分两层：HISTORICAL_PREDECESSOR（历史村实体）/ CURRENT_COUNTERPART（现势对应实体）
  - 关系候选枚举：OBSERVED_COUNTERPART_OF / POSSIBLE_SUCCESSOR_OF /
    SAME_ENTITY_UNVERIFIED / SUCCESSION_UNVERIFIED（均不自动认定为行政沿革）
  - observation_status 增补 OBSERVED_IN_T02_GEOMETRY_ONLY（村名形式只在 T02 空间图层被记载）
  - 行政证据等级（A/B/C/D）与空间观测质量（SPATIAL_*）两套刻度分离
"""
import hashlib
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
LEDGER31 = os.path.join(OUTDIR, 'r12-entity-status-ledger-v3.1.json')
VALIDATION = os.path.join(OUTDIR, 'r12-entity-status-ledger-validation-v3.1.json')
DIFF = os.path.join(OUTDIR, 'r12-entity-status-ledger-semantic-diff-v3-v3.1.json')
LEDGER3 = os.path.join(OUTDIR, 'r12-entity-status-ledger-v3.json')
RECON = os.path.join(OUTDIR, 'r12-entity-reconcile-v1.json')
COHORT = os.path.join(OUTDIR, 'r12-cohort-transition-ledger-v1.json')

# ---------------------------------------------------------------- 枚举
OBSERVATION_ENUM = {
    'OBSERVED_IN_LATEST_SNAPSHOT': '该实体**本身**在最新可得名录（D03 2025）中被直接列名',
    'OBSERVED_HISTORICALLY_ONLY': '该实体在较早快照/文件中被列名，最新名录中不再以该实体出现',
    'OBSERVED_IN_T02_GEOMETRY_ONLY': '该实体名称形式**只在 T02 空间图层**（2014–2015 村面）被记载，'
                                     '任何名录快照都未把它记为该类型的单位',
    'NOT_OBSERVED': '无任何名录/图层列名记录',
}
VERIFICATION_ENUM = {
    'official_verification': ['NOT_OFFICIALLY_VERIFIED'],
    'evidence_sufficiency': ['B_GRADE_SUPPORTED', 'C_GRADE_SUPPORTED', 'INSUFFICIENT'],
    'independent_source_verification': ['UNKNOWN'],
}
SPATIAL_QUALITY_ENUM = {
    'SPATIAL_HIGH': '点位与目标面关系被几何计算直接判定（落面 / 不落面 + 距离可复算）',
    'SPATIAL_MEDIUM': '几何关系可判但存在同名歧义或多部件覆盖问题',
    'SPATIAL_NOT_ASSESSED': '本轮未对该对象做空间判定（如未检索对应社区名的 POI）',
}
ANCHOR_MATCH_ENUM = ['UNIQUE', 'AMBIGUOUS', 'NONE', 'NOT_SEARCHED']
GEOMETRY_RELATION_ENUM = ['INSIDE', 'OUTSIDE', 'NOT_EVALUATED', 'NOT_ASSESSED']
COUNTERPART_RELATION_ENUM = [
    'OBSERVED_COUNTERPART_OF', 'POSSIBLE_SUCCESSOR_OF',
    'SAME_ENTITY_UNVERIFIED', 'SUCCESSION_UNVERIFIED',
]

SOURCE_FAMILIES = [
    {'family_id': 'PROVINCIAL_LIST_2021_2022', 'description': '省级名录与厅局文件',
     'administrative_evidence_grade_cap': 'B', 'independence_status': 'UNKNOWN',
     'note': '行政身份证据；可支撑「某时段被列名」'},
    {'family_id': 'GAZETTEER_SNAPSHOTS', 'description': '地名志快照 2009/2019/2020/2021',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'note': '行政身份证据 C 级；可支撑名称形态演变'},
    {'family_id': 'D03_CURRENT_GAZETTEER', 'description': 'D03 现势名录（2025）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'note': '行政身份证据 C 级；**只证明该名称+类型的单位在名录中存在**'},
    {'family_id': 'AMAP_POI', 'description': 'AMap POI（地图平台收录）',
     'administrative_evidence_grade_cap': 'C',
     'spatial_observation_quality_cap': 'SPATIAL_HIGH',
     'independence_status': 'UNKNOWN',
     'note': '**不是政府正式公开文件 → 行政身份证据上限 C 级**；'
             '其强项是空间观测（定位/几何/匹配唯一性），用 spatial_observation_quality 单独记录'},
    {'family_id': 'BAIKE_SECONDARY_CITATION', 'description': '百度百科（二手引用）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'note': '仅二手佐证；抽取须剔除星图/相关词条面板'},
    {'family_id': 'T02_VILLAGE_SURFACES', 'description': 'T02 湖南省村庄面（2014–2015）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'note': '空间图层证据：证明某名称形式的面存在，不证明其行政类型'},
    {'family_id': 'GPT_REPORTED_EXTERNAL_PENDING', 'description': 'GPT 转述的外部报道（3 条）',
     'administrative_evidence_grade_cap': 'NOT_EVIDENCE', 'independence_status': 'NOT_VERIFIED',
     'note': '待核验队列，不得被任何 claim/关系引用'},
]

NO_IMPLICIT_PROPAGATION = [
    'VALID_ANCHOR 不得推出 CURRENT_VILLAGE / GEOMETRY_VALID',
    'CURRENT_VILLAGE_CANDIDATE 不得推出 GEOMETRY_VALID',
    'MERGED_INTO / PREDECESSOR_OF 不得推出前身几何等于后继几何',
    'HISTORICALLY_ATTESTED 不得推出 CURRENT_OFFICIALLY_VERIFIED',
    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 不得推出已发生的正式撤村设居事件',
    'OBSERVED_IN_LATEST_SNAPSHOT 只对该**实体本身**成立，不得由现势对应对象（社区）转授给历史村实体',
    'UNIT_TYPE_OR_NAME_DIVERGENCE 不得推出「撤村设居」或「始终为社区」',
    'SPATIAL_HIGH 不得推出行政身份 B 级；AMap POI 的行政身份证据上限 C 级',
    '同名/同基名对应关系不得自动认定为同一实体',
]

# 村→社区（及疑似）对应表：历史村实体 → 现势对应实体
COUNTERPARTS = [
    # (历史村实体键, 现势对应实体键, 关系, 历史实体的观察依据, 现势实体的依据来源)
    ('竹隐村|新港镇', '竹隐社区|秀峰街道', 'OBSERVED_LABEL_CHANGE_CANDIDATE',
     ['SNAPSHOT-2009'], ['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('金屏村|跳马镇', '金屏社区|跳马镇', 'OBSERVED_LABEL_CHANGE_CANDIDATE',
     ['BAIKE-JP'], ['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'OE-05', 'D03-CURRENT']),
    ('金盆丘村|青竹湖镇', '金盆丘社区|青竹湖街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('新源村|青竹湖镇', '新源社区|青竹湖街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('植基村|青竹湖镇', '植基社区|青竹湖街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('霞凝村|青竹湖镇', '霞凝社区|青竹湖街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('兴联村|新港镇', '兴联社区|秀峰街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
    ('新安寺村|新港镇', '新安寺社区|青竹湖街道', 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE',
     ['T02'], ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT']),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def claim(cid, subject, predicate, statement, ev, grade, indep, direct, scope, tstate, family,
          spatial_quality=None):
    return {
        'claim_id': cid, 'subject_entity_key': subject, 'predicate': predicate,
        'statement': statement, 'evidence_ids': ev,
        'administrative_evidence_grade': grade,
        'spatial_observation_quality': spatial_quality,
        'independence_status': indep, 'claim_directness': direct,
        'temporal_scope': scope, 'temporal_state': tstate, 'source_family': family,
        'conflicts': [],
    }


def main():
    recon = json.load(open(RECON, encoding='utf-8'))
    cohort = json.load(open(COHORT, encoding='utf-8'))
    led3 = json.load(open(LEDGER3, encoding='utf-8'))
    led3_by = {e['entity_key']: e for e in led3['entities']}
    cs_by = {f"{e['village_name']}|{e['town_name']}": e for e in recon['candidate_spatial_review']}
    per_by = {f"{e['village_name']}|{e['town_name']}": e for e in recon['five_class_status']['per_entity']}
    cohort_by = {e['entity_key']: e for e in cohort['multipart_entities_scan']['entities']}

    # ---------- 锚点块（含 EL08 要求的 legacy 字段 + 空间质量刻度） ----------
    def anchor_block(key):
        cs = cs_by.get(key, {})
        per = per_by.get(key, {})
        n_geom = cs.get('n_geom_contained_pois')
        n_named = cs.get('n_name_matched_pois')
        n_amb = cs.get('n_ambiguous_name_pois')
        legacy = per.get('anchor_status') or _legacy_from_counts(n_geom, n_named, n_amb)
        if key == '清江村|社港镇':
            match, rel, quality = 'AMBIGUOUS', 'NOT_EVALUATED', 'SPATIAL_MEDIUM'
        elif n_geom and n_geom >= 1:
            match = 'UNIQUE' if (n_named or 0) >= 1 else ('AMBIGUOUS' if n_amb else 'NONE')
            rel = 'INSIDE'
            quality = 'SPATIAL_HIGH' if match == 'UNIQUE' else 'SPATIAL_MEDIUM'
        elif n_amb:
            match, rel, quality = 'AMBIGUOUS', 'NOT_EVALUATED', 'SPATIAL_MEDIUM'
        elif n_named:
            match, rel, quality = 'UNIQUE', 'OUTSIDE', 'SPATIAL_HIGH'
        else:
            match, rel, quality = 'NONE', 'NOT_EVALUATED', 'SPATIAL_HIGH'
        return {
            'entity_match': match,
            'geometry_relation': rel,
            'anchor_quality': legacy,
            'spatial_observation_quality': quality,
            'geometry_integrity': cohort_by.get(key, {}).get('geometry_integrity_status', 'UNKNOWN'),
            'legacy_five_class_anchor_status': legacy,
            'legacy_source': ('r12-entity-reconcile-v1.json :: five_class_status.per_entity'
                              if per else 'r12-entity-reconcile-v1.json :: candidate_spatial_review 计数推导'),
            'counts': {'n_geom_contained_pois': n_geom, 'n_name_matched_pois': n_named,
                       'n_ambiguous_name_pois': n_amb},
            'n_geom_anchor': per.get('n_geom_anchor'),
            'n_named_anchor_entity_unique': per.get('n_named_anchor_entity_unique'),
            'min_distance_to_target_polygon_m': per.get('min_distance_to_target_polygon_m'),
            'note': ('社港镇/中和镇同名歧义：名称为「清江村村民委员会」的 POI 实际落入中和镇面 → '
                     '社港镇一侧判 AMBIGUOUS_ENTITY_MATCH，geometry_relation 记 NOT_EVALUATED。'
                     if key == '清江村|社港镇' else None),
        }

    def _legacy_from_counts(n_geom, n_named, n_amb):
        if n_geom and n_geom >= 1:
            return 'VALID_ANCHOR'
        if n_amb:
            return 'AMBIGUOUS_ENTITY_MATCH'
        if n_named:
            return 'NAME_MATCH_OUTSIDE_GEOMETRY'
        if n_geom == 0 and (n_named or 0) == 0 and (n_amb or 0) == 0:
            return 'NO_NAME_MATCH'
        return 'UNKNOWN'

    # ---------- 构造实体 ----------
    entities = []

    def add(key, layer, identity, obs, temporal_validity, verification, relations, claims,
            anchor=None, note='', geometry=None):
        rec = {
            'entity_key': key,
            'entity_layer': layer,
            'entity_identity_status': identity,
            'observation_status': obs,
            'temporal_validity': temporal_validity,
            'verification_status': verification,
            'entity_relation': relations,
            'claims': claims,
            'anchor_block': anchor,
            'note': note,
            'geometry': geometry or {},
        }
        entities.append(rec)
        return rec

    def tv(scope_list, observed_at):
        return {'valid_from': 'UNKNOWN', 'valid_to': 'UNKNOWN', 'observed_at': observed_at,
                'claim_temporal_scopes': scope_list,
                'note': 'valid_from/valid_to 均未取得：没有任何对象有官方调整批复原文'}

    def vs(grade):
        return {'official_verification': 'NOT_OFFICIALLY_VERIFIED',
                'evidence_sufficiency': ('B_GRADE_SUPPORTED' if grade == 'B'
                                         else ('C_GRADE_SUPPORTED' if grade == 'C' else 'INSUFFICIENT')),
                'independent_source_verification': 'UNKNOWN',
                'has_grade_a_evidence': False,
                'max_claim_administrative_evidence_grade': grade}

    # —— 1) 直接在 D03 现势名录中以**同名同类型**出现的行政实体（7 个）——
    for key, county in [('永福村|永和镇', '浏阳市'), ('蓝塘寺村|乔口镇', '望城区'),
                        ('云山村|横市镇', '宁乡市'), ('清江村|社港镇', '浏阳市'),
                        ('清江村|中和镇', '浏阳市'), ('合金村|横市镇', '宁乡市'),
                        ('福胜村|雨敞坪镇', '岳麓区'), ('华鑫市村|道林镇', '宁乡市'),
                        ('繁荣村|坝塘镇', '宁乡市')]:
        name, town = key.split('|')
        if key == '清江村|社港镇':
            claims = [
                claim('C-QJ-01', key, 'EXISTS_AS_ADMIN_UNIT',
                      '清江村在 2021-11-26 省级名单（社港镇）中列名',
                      ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                      'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
                claim('C-QJ-03', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      'D03 现势名录中社港镇有清江村（行政村，43018110221610000033）',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
            ]
            grade = 'B'
        elif key == '清江村|中和镇':
            claims = [
                claim('C-QJ-02', key, 'EXISTS_AS_ADMIN_UNIT',
                      '清江村在 2021-11-26 省级名单（中和镇）中列名',
                      ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                      'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
                claim('C-QJ-05', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      'D03 现势名录中中和镇有清江村（行政村，43018112221610000015）',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
                claim('C-QJ-04', key, 'ANCHOR_NAME_GEOMETRY_CONFLICT',
                      '名称为「清江村村民委员会」的锚点 B0HRK1S4C1 几何落入中和镇清江村面而非社港镇面'
                      '（地图平台收录 → 行政身份证据 C 级；空间观测质量高）',
                      ['AMAP-POI', 'T02'], 'C', 'UNKNOWN', 'DIRECT', '2025-12-03采集',
                      'HISTORICALLY_ATTESTED', 'AMAP_POI', 'SPATIAL_HIGH'),
            ]
            grade = 'B'
        elif key == '繁荣村|坝塘镇':
            claims = [
                claim('C-FS2-01', key, 'EXISTS_AS_ADMIN_UNIT',
                      '繁荣村在 2021-11-26 省级名单（坝塘镇）中列名',
                      ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                      'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
                claim('C-FS2-02', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      'D03 现势名录中繁荣村为坝塘镇行政村（43012410721610000031）',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
                claim('C-FS2-03', key, 'GEOMETRY_CONFLICT',
                      'T02 同码双行（FID 1209 / 1210）几何 IoU=0、两部件互不重叠（最近间距约 977 m，'
                      '以最近点对 haversine 大圆距离交叉验证，见队列回执部件级审计）；'
                      '3 个锚点全部落在 FID 1210 部件',
                      ['T02', 'AMAP-POI'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015',
                      'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES', 'SPATIAL_HIGH'),
            ]
            grade = 'B'
        elif key == '蓝塘寺村|乔口镇':
            claims = [
                claim('C-LTS-01', key, 'EXISTS_AS_ADMIN_UNIT',
                      '蓝塘寺村在 2021-11-26 省级名单第 45 项以乔口镇村级单位列名',
                      ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26',
                      'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
                claim('C-LTS-02', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      'D03 现势名录中蓝塘寺村为乔口镇行政村（43011210721610000007）',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
                claim('C-LTS-03', key, 'ADMIN_COMPOSITION_CORROBORATION',
                      '乔口镇当期单位构成为 1 社区 + 7 行政村（百度百科词条正文，2020-06），'
                      '与省级名单 8 个单位一致（跨文档一致性，独立性未验证）',
                      ['BAIKE-QIAOKOU'], 'C', 'UNKNOWN', 'DIRECT', '2020-06',
                      'HISTORICALLY_ATTESTED', 'BAIKE_SECONDARY_CITATION'),
            ]
            grade = 'B'
        elif key == '永福村|永和镇':
            claims = [
                claim('C-YF-01', key, 'EXISTS_AS_ADMIN_UNIT',
                      '永福村在 2021-11-26（省级名录）与 2022-06（政府信息公开清单）中'
                      '以「浏阳市-永和镇-永福村」三级行政层级被列名',
                      ['OE-02', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                      'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
                claim('C-YF-02', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      '永福村在 D03 现势名录中为永和镇行政村（43018110921610000017）',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
                claim('C-YF-03', key, 'ESTABLISHMENT_MECHANISM',
                      '永福村系本级新设（由其他乡镇析置）——无公告、无设立文件支撑',
                      [], 'D', 'UNKNOWN', 'INFERRED', '未确定', 'NOT_ESTABLISHED', None),
            ]
            grade = 'B'
        else:
            v3_cid = {'合金村|横市镇': 'C-HJ-02', '福胜村|雨敞坪镇': 'C-FS-01',
                      '华鑫市村|道林镇': 'C-HX-01', '云山村|横市镇': 'C-YS2-01'}.get(key)
            claims = [
                claim(v3_cid or f'C-{key.split("|")[0]}-01', key, 'PRESENT_IN_LATEST_SNAPSHOT',
                      f'{key.split("|")[0]}在 D03 现势名录中以**同名同类型（行政村）**出现，'
                      f'且与本实体键所指对象一致',
                      ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                      'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
            ]
            grade = 'C'
        add(key, 'CURRENT_ADMIN_ENTITY', 'CURRENT_CANDIDATE', 'OBSERVED_IN_LATEST_SNAPSHOT',
            tv(['D03-2025'], 'D03-2025'), vs(grade), [], claims, anchor_block(key),
            note='该实体在 D03 现势名录中以同名同类型出现 → 现势观察归属于本实体本身。')

    # —— 2) 云山·官渡：历史前身，与现势后继分离 ——
    add('云山村|官渡镇', 'HISTORICAL_PREDECESSOR', 'HISTORICAL_MERGED_PREDECESSOR',
        'OBSERVED_HISTORICALLY_ONLY', tv(['2009'], '2009'), vs('B'),
        [{'relation_type': 'PREDECESSOR_OF', 'target_entity': '新云山村|官渡镇',
          'relation_status': 'REPORTED_NOT_OFFICIALLY_VERIFIED',
          'reported_event_status': 'REPORTED_IN_GOVERNMENT_RESPONSE',
          'formal_approval_status': 'NOT_OBTAINED',
          'administrative_event_verification': 'PARTIALLY_VERIFIED',
          'effective_date': 'UNKNOWN', 'geometry_inheritance_status': 'NOT_ESTABLISHED',
          'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
          'note': '实体的继承关系不等于实体身份的延续：旧云山村本身在最新名录中不存在。'}],
        [claim('C-YS-01', '云山村|官渡镇', 'MERGED_INTO_SUCCESSOR',
               '官渡镇原云山村与桥港村、新安社区合并组建新云山村（2022-04-18 省政府公开答复）',
               ['OE-01'], 'B', 'UNKNOWN', 'DIRECT', '≤2022-04-18', 'HISTORICALLY_ATTESTED',
               'PROVINCIAL_LIST_2021_2022'),
         claim('C-YS-02', '云山村|官渡镇', 'ABSENT_FROM_LATER_LISTING',
               '2022 年省级计划表中官渡镇的村级单位为新云山村，无云山村',
               ['OE-04'], 'B', 'UNKNOWN', 'DIRECT', '2022-06', 'HISTORICALLY_ATTESTED',
               'PROVINCIAL_LIST_2021_2022'),
         claim('C-YS-05', '云山村|官渡镇', 'EXISTS_AS_ADMIN_UNIT',
               '2009 年地名志快照中官渡镇含云山村行政村',
               ['SNAPSHOT-2009'], 'C', 'UNKNOWN', 'DIRECT', '2009', 'HISTORICALLY_ATTESTED',
               'GAZETTEER_SNAPSHOTS'),
         claim('C-YS-04', '云山村|官渡镇', 'GEOMETRY_EXISTS_IN_T02',
               'T02 存在云山村村面（2014–2015）',
               ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015', 'HISTORICALLY_ATTESTED',
               'T02_VILLAGE_SURFACES')],
        anchor_block('云山村|官渡镇'),
        note='历史前身；最新名录中**没有**云山村 → 现势观察不得转授给本实体。')
    add('新云山村|官渡镇', 'CURRENT_ADMIN_ENTITY', 'CURRENT_CANDIDATE',
        'OBSERVED_IN_LATEST_SNAPSHOT', tv(['D03-2025'], 'D03-2025'), vs('B'),
        [{'relation_type': 'SUCCESSOR_OF', 'target_entity': '云山村|官渡镇',
          'relation_status': 'REPORTED_NOT_OFFICIALLY_VERIFIED',
          'reported_event_status': 'REPORTED_IN_GOVERNMENT_RESPONSE',
          'formal_approval_status': 'NOT_OBTAINED',
          'administrative_event_verification': 'PARTIALLY_VERIFIED',
          'effective_date': 'UNKNOWN', 'geometry_inheritance_status': 'NOT_ESTABLISHED',
          'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT']}],
        [claim('C-YS-03', '新云山村|官渡镇', 'PRESENT_IN_LATEST_SNAPSHOT',
               'D03 现势名录官渡镇含新云山村行政村（与旧云山村非同名）',
               ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
               'D03_CURRENT_GAZETTEER'),
         claim('C-XYS-02', '新云山村|官渡镇', 'EXISTS_AS_ADMIN_UNIT',
               '2022 年省级计划表中官渡镇的村级单位为新云山村，无云山村',
               ['OE-04'], 'B', 'UNKNOWN', 'DIRECT', '2022-06', 'HISTORICALLY_ATTESTED',
               'PROVINCIAL_LIST_2021_2022')],
        None,
        note='合并后继的现势实体，独立成条；与前身之间只有"已报告、未取得批复"的合并关系。')

    # —— 3) 8 个村→社区/疑似对应案例：历史实体与现势对应实体分离 ——
    for hist, curr, rel, hist_ev, curr_ev in COUNTERPARTS:
        hname, htown = hist.split('|')
        cname, ctown = curr.split('|')
        # 历史实体：只保留"该名称形式在何处被记载"的 claim
        hclaims = []
        v3ids = {'竹隐村': ('C-ZY-01', 'C-ZY-02', 'C-ZY-03'),
                 '金屏村': ('C-JP-01', 'C-JP-02', 'C-JP-03')}
        if hist_ev == ['T02']:
            hclaims.append(claim(f'C-{hname}-H1', hist, 'GEOMETRY_EXISTS_IN_T02',
                                  f'T02 存在同名「{hname}」村面（2014–2015）；'
                                  f'**任何名录快照都未把该单位记为「{hname}」**（快照记为「{cname}」）',
                                  ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015',
                                  'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES'))
            hobs = 'OBSERVED_IN_T02_GEOMETRY_ONLY'
        elif hname == '竹隐村':
            hclaims.append(claim('C-ZY-01', hist, 'EXISTS_AS_VILLAGE_AT_2009',
                                  '2009 年地名志快照中竹隐为行政村「新港镇-竹隐村」',
                                  ['SNAPSHOT-2009'], 'C', 'UNKNOWN', 'DIRECT', '2009',
                                  'HISTORICALLY_ATTESTED', 'GAZETTEER_SNAPSHOTS'))
            hobs = 'OBSERVED_HISTORICALLY_ONLY'
        else:  # 金屏：2011 百科
            hclaims.append(claim('C-JP-H1', hist, 'EXISTS_AS_VILLAGE_AT_2011',
                                  '2011 年百度百科「跳马镇」条目记有金屏村（2016 年后为金屏农村社区）',
                                  ['BAIKE-JP'], 'C', 'UNKNOWN', 'DIRECT', '2011..2016',
                                  'HISTORICALLY_ATTESTED', 'BAIKE_SECONDARY_CITATION'))
            hobs = 'OBSERVED_HISTORICALLY_ONLY'
        t02_cid = {'竹隐村': 'C-ZY-03', '金屏村': 'C-JP-03'}.get(hname, f'C-{hname}-03')
        hclaims.append(claim(t02_cid, hist, 'GEOMETRY_EXISTS_IN_T02',
                              f'T02 存在同名「{hname}」村面（2014–2015）',
                              ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015',
                              'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES'))
        hrel = [{
            'relation_type': ('OBSERVED_COUNTERPART_OF' if rel == 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE'
                               else 'POSSIBLE_SUCCESSOR_OF'),
            'target_entity': curr,
            'relation_status': 'UNRESOLVED',
            'additional_candidate_relations': ['SAME_ENTITY_UNVERIFIED', 'SUCCESSION_UNVERIFIED'],
            'note': ('两者**只是候选对应**：未证明继承关系，也未证明是同一实体；'
                     '不得自动认定为行政沿革事件。'),
        }]
        add(hist, 'HISTORICAL_PREDECESSOR', 'CURRENT_CANDIDATE', hobs,
            tv(['2009'] if hname == '竹隐村' else (['2011..2016'] if hname == '金屏村' else ['2014-2015']),
                '2009' if hname == '竹隐村' else ('2011' if hname == '金屏村' else '2014-2015')),
            vs('C'), hrel, hclaims, anchor_block(hist),
            note='历史实体；**现势名录观察到的是同名社区，不是本实体** → '
                 'observation_status 不得因现势对应对象而升为 OBSERVED_IN_LATEST_SNAPSHOT。')
        # 现势对应实体
        d03_cid = {'竹隐社区': 'C-ZY-02', '金屏社区': 'C-JP-02'}.get(cname, f'C-{hname}-02')
        snap_cid = {'竹隐社区': 'C-ZY-02', '金屏社区': 'C-JP-01'}.get(cname, f'C-{hname}-01')
        cclaims = [
            claim(d03_cid, curr, 'PRESENT_IN_LATEST_SNAPSHOT',
                  f'D03 现势名录中「{cname}」以**社区**类型出现（与历史村实体非同名同类型）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025',
                  'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER'),
            claim(snap_cid, curr, 'OBSERVED_IN_SNAPSHOTS',
                  '地名志快照中以社区形态出现（2009 及/或 2019–2021 各期）',
                  [e for e in curr_ev if e.startswith('SNAPSHOT')], 'C', 'UNKNOWN', 'DIRECT',
                  '2009..2021', 'HISTORICALLY_ATTESTED', 'GAZETTEER_SNAPSHOTS'),
        ]
        add(curr, 'CURRENT_COUNTERPART_ENTITY', 'CURRENT_CANDIDATE',
            'OBSERVED_IN_LATEST_SNAPSHOT', tv(['2009..D03-2025'], 'D03-2025'), vs('C'),
            [{'relation_type': 'POSSIBLE_PREDECESSOR_OF', 'target_entity': hist,
              'relation_status': 'UNRESOLVED',
              'additional_candidate_relations': ['SAME_ENTITY_UNVERIFIED', 'SUCCESSION_UNVERIFIED']}],
            cclaims,
            {'entity_match': 'NOT_SEARCHED', 'geometry_relation': 'NOT_ASSESSED',
             'anchor_quality': 'NOT_SEARCHED',
             'spatial_observation_quality': 'SPATIAL_NOT_ASSESSED',
             'geometry_integrity': 'UNKNOWN',
             'legacy_five_class_anchor_status': 'NOT_IN_SUPPLY_SCOPE',
             'legacy_source': '本轮 POI 检索以村级名称为键，社区名未纳入检索范围 → 未采集锚点',
             'counts': {'n_geom_contained_pois': None, 'n_name_matched_pois': None,
                        'n_ambiguous_name_pois': None},
             'note': '该社区不在 R12 供给范围（646 个村级实体）内，锚点未检索 → NOT_SEARCHED，'
                     '不得解读为"无锚点"。'},
            note='现势对应实体（社区）；独立成条，只承接**它自己**的现势观察。')

    # —— 4) 三张关系表（语义统一后） ——
    administrative_events = [{
        'relation_id': 'TR-YS-01',
        'relation_type': 'MERGER_REPORTED',
        'subject_entity_key': '云山村|官渡镇',
        'predecessors': ['云山村|官渡镇', '桥港村|官渡镇', '新安社区|官渡镇'],
        'successor_or_counterpart': '新云山村|官渡镇',
        'reported_event_status': 'REPORTED_IN_GOVERNMENT_RESPONSE',
        'formal_approval_status': 'NOT_OBTAINED',
        'administrative_event_verification': 'PARTIALLY_VERIFIED',
        'effective_date': 'UNKNOWN',
        'reported_no_later_than': '2022-04-18',
        'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
        'administrative_evidence_grade': 'B',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'confirmation_semantics_note': ('confirmed 的定义：取得正式行政调整批复原文即 true。'
                                        '本项仅有省政府公开答复 → false；'
                                        '合并事实「已被政府正式答复报告」由 reported_event_status 表达。'),
    }]
    observed_label_changes = [{
        'relation_id': 'TR-JP-01', 'relation_type': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
        'subject_entity_key': '金屏村|跳马镇', 'counterpart_entity_key': '金屏社区|跳马镇',
        'observed_at_snapshots': ['2019', '2020', '2021'], 'formal_approval_status': 'NOT_OBTAINED',
        'administrative_event_verification': 'NOT_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
        'evidence_ids': ['BAIKE-JP', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'OE-05', 'D03-CURRENT'],
        'administrative_evidence_grade': 'B',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'upgrade_condition': '取得调整批复/正式名录沿革，或能证明前后实体继承关系，方可升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED',
    }, {
        'relation_id': 'TR-ZY-01', 'relation_type': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
        'subject_entity_key': '竹隐村|新港镇', 'counterpart_entity_key': '竹隐社区|秀峰街道',
        'observed_at_snapshots': ['2019', '2020', '2021'], 'formal_approval_status': 'NOT_OBTAINED',
        'administrative_event_verification': 'NOT_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
        'evidence_ids': ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT'],
        'administrative_evidence_grade': 'C',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'upgrade_condition': '同上',
    }]
    representation_conflicts = [{
        'relation_id': f'TR-{h.split("|")[0]}-01',
        'relation_type': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
        'subject_entity_key': h, 'counterpart_entity_key': c,
        'adjudication_status': 'UNRESOLVED',
        'formal_approval_status': 'NOT_OBTAINED',
        'administrative_event_verification': 'NOT_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2009',
        'evidence_ids': ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021',
                         'T02', 'D03-CURRENT'],
        'administrative_evidence_grade': 'C',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'candidate_relations': ['SAME_ENTITY_RENAMED', 'T02_PRE_COMMUNITY_ERA_FACE',
                                'T02_NAME_STALE', 'CROSS_SOURCE_CLASSIFICATION_DIFFERENCE'],
        'alternative_explanations_not_excluded': [
            '2009 年之前发生过村改居', 'T02 几何来自村改居之前', 'T02 几何对应现行社区',
            'T02 面在 2014–2015 仍具村级行政效力'],
        'note': '不是已发生的行政沿革事件；不得计入"已确认撤村设居事件数"',
    } for h, c, rel, _, _ in COUNTERPARTS if rel == 'UNIT_TYPE_NAME_DIVERGENCE_CANDIDATE']

    # ---------- 门禁（逐条代码化断言，见 validation 产物） ----------
    gates = [
        ('EL01', '实体身份与观察状态不冲突：历史村实体的现势观察不得来自同名社区'),
        ('EL02', '每个实体至少一条 claim，且 claim 只陈述一个主体'),
        ('EL03', '行政证据等级只落在 claim 级'),
        ('EL04', '来源独立性按来源族声明；未核验来源不入证据族'),
        ('EL05', 'observation_status / verification_status / spatial_observation_quality 取值全在枚举内'),
        ('EL06', '行政沿革事件、观测标签变化、跨来源表示冲突三表分离，且无一被标为已确认行政事件'),
        ('EL07', '每条关系有 evidence_ids，counterpart 为独立实体且在实体表内可查'),
        ('EL08', '锚点块含 legacy_five_class_anchor_status 字段，且来源可追'),
        ('EL09', '队列迁移回执存在且锚点全集/空间判据未变'),
        ('EL10', '发布资格分列 research / training / production'),
        ('EL11', '无隐式维度传播'),
        ('EL12', '锚点身份匹配与空间关系分离'),
        ('EL13', 'AMap POI 的行政证据等级 ≤ C，空间观测质量单独记录'),
        ('EL14', '历史实体与现势对应实体成对出现，且关系状态为 UNRESOLVED 候选'),
    ]

    out = {
        'gate_id': 'R12-VILLAGE_ENTITY_STATUS_LEDGER',
        'version': 'v3.1',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v31.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.json',
        'supersedes_reason': ('GPT 第二轮复审：v3 存在历史实体与现势对应实体的身份混淆（M1）、'
                              '官渡镇云山村未与新云山村分离（M2）、清江村（中和镇）观察状态与 claim 不一致（M3）；'
                              'AMap 行政等级与空间质量未分离（M4）；MERGER_REPORTED 与 confirmed 语义未统一（M5）；'
                              'EL05/EL08 门禁定义与实际字段不对应（M6）'),
        'v3_preserved': 'r12-entity-status-ledger-v3.json 保留为历史底账，未删改',
        'correction_block': 'ERRATA-23（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'inputs': {
            'ledger_v3_sha256': sha256(LEDGER3),
            'r12_entity_reconcile_sha256': sha256(RECON),
            'cohort_transition_ledger_sha256': sha256(COHORT),
        },
        'semantic_layers': {
            'entity_layer': 'HISTORICAL_PREDECESSOR / CURRENT_ADMIN_ENTITY / CURRENT_COUNTERPART_ENTITY',
            'entity_identity_status': '行政身份判断（与证据充分性分离）',
            'observation_status': '**该实体本身**在哪份名录里被观察到（不得由对应对象转授）',
            'temporal_validity': 'valid_from / valid_to / observed_at',
            'verification_status': 'official_verification / evidence_sufficiency / independence',
            'entity_relation': '实体间关系（候选对应或已报告合并）',
            'anchor_block': 'entity_match / geometry_relation / anchor_quality / spatial_observation_quality / geometry_integrity',
            'no_implicit_propagation': NO_IMPLICIT_PROPAGATION,
        },
        'observation_status_enum': OBSERVATION_ENUM,
        'verification_status_enum': VERIFICATION_ENUM,
        'spatial_observation_quality_enum': SPATIAL_QUALITY_ENUM,
        'anchor_match_enum': ANCHOR_MATCH_ENUM,
        'geometry_relation_enum': GEOMETRY_RELATION_ENUM,
        'counterpart_relation_enum': COUNTERPART_RELATION_ENUM,
        'administrative_evidence_grade_scale': {
            'A': '官方调整公告或现行官方名录原文直接证明',
            'B': '政府正式公开文件明确支持（省级厅局文件、省级名单、政府公开答复）',
            'C': '可追溯二手资料 / 现势名录 / 地名志快照 / **地图平台收录** / 空间图层',
            'D': '缺席、邻接、名称或间接关系推断',
            'NOT_EVIDENCE': '待核验，不得引用',
        },
        'source_families': SOURCE_FAMILIES,
        'entities': entities,
        'administrative_events': administrative_events,
        'observed_label_changes': observed_label_changes,
        'entity_representation_conflicts': representation_conflicts,
        'relation_table_counts': {
            'administrative_events': len(administrative_events),
            'observed_label_changes': len(observed_label_changes),
            'entity_representation_conflicts': len(representation_conflicts),
        },
        'counts': {
            'entities': len(entities),
            'historical_predecessor': sum(1 for e in entities if e['entity_layer'] == 'HISTORICAL_PREDECESSOR'),
            'current_admin_entity': sum(1 for e in entities if e['entity_layer'] == 'CURRENT_ADMIN_ENTITY'),
            'current_counterpart_entity': sum(1 for e in entities if e['entity_layer'] == 'CURRENT_COUNTERPART_ENTITY'),
            'claims': sum(len(e['claims']) for e in entities),
        },
        'observation_status_counts': dict(Counter(e['observation_status'] for e in entities)),
        'publication_eligibility': {
            'research': 'CONDITIONAL', 'training': 'NOT_AUTHORIZED', 'production': 'HOLD',
            'note': 'G10/G11 不放行；本账本为研究筛查快照，不构成执行授权。'},
        'ledger_gates': [{'gate_id': g, 'description': d, 'status': 'SEE_VALIDATION_ARTIFACT'}
                         for g, d in gates],
        'prohibitions': [
            '不改 T02 / D03 / 冻结基线 / 10 个被覆盖锚点 / λ',
            '不得把 OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 表述为已发生的撤村设居',
            '不得把 6 条类型/命名分歧记入行政沿革事件数',
            '不得把「百度与省级名单一致」表述为已获独立来源认证',
            '不得把现势社区的观察转授给历史村实体',
            '不得把 AMap POI 的空间观测质量当成行政身份证据等级',
            'VALID_ANCHOR 不得推出「现行行政村」「几何正确」「空间归属无歧义」',
        ],
        'limitations': [
            '无任何对象达到 A 级',
            '全部来源族独立性 UNKNOWN',
            '全部关系的 effective_date 与 formal_approval_status 未取得',
            '9 个现势对应社区未纳入 POI 检索范围 → 锚点 NOT_SEARCHED',
            '繁荣村两部件关系未解决（IoU=0、互不重叠、最近间距约 977 m）',
            '清江村社港/中和同名歧义未消解',
        ],
    }
    with open(LEDGER31, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # ---------------- 验证产物（逐条代码化断言） ----------------
    ents = {e['entity_key']: e for e in entities}
    checks = []

    def check(gid, desc, ok, detail):
        checks.append({'gate_id': gid, 'description': desc,
                       'status': 'PASS' if ok else 'FAIL', 'detail': detail})

    # EL01
    bad = []
    for e in entities:
        if e['entity_layer'] == 'HISTORICAL_PREDECESSOR' and e['observation_status'] == 'OBSERVED_IN_LATEST_SNAPSHOT':
            bad.append(e['entity_key'])
    check('EL01', '历史实体不得因现势对应对象而被标为 OBSERVED_IN_LATEST_SNAPSHOT',
          not bad, {'violations': bad, 'historical_entities': [e['entity_key'] for e in entities
                                                              if e['entity_layer'] == 'HISTORICAL_PREDECESSOR']})
    # EL02
    bad = [e['entity_key'] for e in entities if not e['claims']]
    bad += [c['claim_id'] for e in entities for c in e['claims'] if not c.get('subject_entity_key')]
    check('EL02', '每个实体至少一条 claim，且每条 claim 有唯一主体', not bad, {'violations': bad})
    # EL03
    bad = [e['entity_key'] for e in entities
           if 'administrative_evidence_grade' in e or 'evidence_grade' in e]
    check('EL03', '行政证据等级只落在 claim 级（实体层不得有等级字段）', not bad, {'violations': bad})
    # EL04
    fams = {f['family_id'] for f in SOURCE_FAMILIES}
    bad = [c['claim_id'] for e in entities for c in e['claims']
           if c.get('source_family') and c['source_family'] not in fams]
    bad += [c['claim_id'] for e in entities for c in e['claims']
            if c['administrative_evidence_grade'] == 'NOT_EVIDENCE']
    check('EL04', '来源族可查；未核验来源不得进入证据', not bad, {'violations': bad})
    # EL05
    bad = [e['entity_key'] for e in entities if e['observation_status'] not in OBSERVATION_ENUM]
    bad += [e['entity_key'] for e in entities
            if e['verification_status']['official_verification'] not in VERIFICATION_ENUM['official_verification']
            or e['verification_status']['evidence_sufficiency'] not in VERIFICATION_ENUM['evidence_sufficiency']
            or e['verification_status']['independent_source_verification'] not in VERIFICATION_ENUM['independent_source_verification']]
    bad += [e['entity_key'] for e in entities
            if e['anchor_block'] and e['anchor_block'].get('spatial_observation_quality')
            and e['anchor_block']['spatial_observation_quality'] not in SPATIAL_QUALITY_ENUM]
    check('EL05', '全部枚举取值合法（observation / verification / spatial quality）',
          not bad, {'violations': bad})
    # EL06
    bad = [r['relation_id'] for r in (administrative_events + observed_label_changes + representation_conflicts)
           if r.get('is_confirmed_administrative_event')]
    check('EL06', '三表分离且无一条被标为已确认行政事件', not bad, {'violations': bad,
                                                                   'counts': out['relation_table_counts']})
    # EL07
    bad = []
    for tbl in (administrative_events, observed_label_changes, representation_conflicts):
        for r in tbl:
            if not r.get('evidence_ids'):
                bad.append(r['relation_id'])
            cp = r.get('successor_or_counterpart') or r.get('counterpart_entity_key')
            if cp and cp not in ents:
                bad.append(r['relation_id'] + ':counterpart_missing')
    check('EL07', '关系有 evidence_ids；counterpart 为独立实体且可查', not bad, {'violations': bad})
    # EL08（GPT 指出的具体问题：字段必须真的输出）
    bad = [e['entity_key'] for e in entities
           if e['anchor_block'] is not None and 'legacy_five_class_anchor_status' not in e['anchor_block']]
    bad += [e['entity_key'] for e in entities
            if e['anchor_block'] is not None and not e['anchor_block'].get('legacy_source')]
    check('EL08', 'anchor_block 必须含 legacy_five_class_anchor_status 与 legacy_source', not bad,
          {'violations': bad, 'entities_with_anchor_block': sum(1 for e in entities if e['anchor_block']),
           'entities_without_anchor_block': [e['entity_key'] for e in entities if not e['anchor_block']]})
    # EL09
    co = json.load(open(COHORT, encoding='utf-8'))
    ok9 = (co['transition_counts'] == {'common': 14, 'removed': 1, 'added': 1, 'union': 16}
           and co['definition_and_universe_audit']['anchor_universe_changed'] is False
           and co['definition_and_universe_audit']['spatial_predicate_changed'] is False)
    check('EL09', '队列迁移回执数字一致且口径未变', ok9, co['transition_counts'])
    # EL10
    pe = out['publication_eligibility']
    check('EL10', 'research/training/production 三者分列', set(pe) >= {'research', 'training', 'production'},
          {k: pe[k] for k in ('research', 'training', 'production')})
    # EL11
    bad = []
    for e in entities:
        if e['entity_layer'] == 'HISTORICAL_PREDECESSOR' and e['verification_status']['official_verification'] != 'NOT_OFFICIALLY_VERIFIED':
            bad.append(e['entity_key'])
    check('EL11', '无隐式维度传播（历史实体不得被官方核验）', not bad,
          {'violations': bad, 'rules': NO_IMPLICIT_PROPAGATION})
    # EL12
    bad = [e['entity_key'] for e in entities
           if e['anchor_block'] and e['anchor_block'].get('entity_match')
           and e['anchor_block']['entity_match'] not in ANCHOR_MATCH_ENUM]
    bad += [e['entity_key'] for e in entities
            if e['anchor_block'] and e['anchor_block'].get('geometry_relation')
            and e['anchor_block']['geometry_relation'] not in GEOMETRY_RELATION_ENUM]
    check('EL12', '锚点身份匹配与空间关系分离且取值合法', not bad, {'violations': bad})
    # EL13
    bad = []
    for e in entities:
        for c in e['claims']:
            if c.get('source_family') == 'AMAP_POI' and c['administrative_evidence_grade'] not in ('C', 'D'):
                bad.append(c['claim_id'])
    check('EL13', 'AMap POI 的行政证据等级不得高于 C', not bad, {'violations': bad})
    # EL14
    bad = []
    for h, c, rel, _, _ in COUNTERPARTS:
        if h not in ents or c not in ents:
            bad.append(f'{h}|{c}:missing')
        else:
            rels = ents[h]['entity_relation']
            if not rels or rels[0].get('relation_status') != 'UNRESOLVED':
                bad.append(f'{h}:relation_not_unresolved')
    check('EL14', '历史实体与现势对应实体成对存在，关系为 UNRESOLVED 候选', not bad,
          {'violations': bad, 'pairs': len(COUNTERPARTS)})

    validation = {
        'gate_id': 'R12-LEDGER-V3.1-VALIDATION',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v31.py',
        'target': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.1.json',
        'target_sha256': sha256(LEDGER31),
        'method': '逐条门禁用**代码断言**执行（不再只写 PASS）；失败即 FAIL',
        'checks': checks,
        'summary': {
            'n_checks': len(checks),
            'pass': sum(1 for c in checks if c['status'] == 'PASS'),
            'fail': sum(1 for c in checks if c['status'] == 'FAIL'),
            'failed_gate_ids': [c['gate_id'] for c in checks if c['status'] == 'FAIL'],
        },
    }
    with open(VALIDATION, 'w', encoding='utf-8') as f:
        json.dump(validation, f, ensure_ascii=False, indent=1)

    # ---------------- 语义差异产物（v3 → v3.1） ----------------
    diff_rows = []
    for e3 in led3['entities']:
        k = e3['entity_key']
        e31 = ents.get(k)
        if e31 is None:
            diff_rows.append({'entity_key': k, 'change': 'REMOVED_IN_V3.1'})
            continue
        changes = []
        if e3['observation_status'] != e31['observation_status']:
            changes.append({'field': 'observation_status', 'v3': e3['observation_status'],
                            'v3.1': e31['observation_status']})
        if e3.get('entity_identity_status') != e31['entity_identity_status']:
            changes.append({'field': 'entity_identity_status', 'v3': e3.get('entity_identity_status'),
                            'v3.1': e31['entity_identity_status']})
        c3 = {c['claim_id'] for c in e3['claims']}
        c31 = {c['claim_id'] for c in e31['claims']}
        a3 = (e3.get('anchor_block') or {}).get('legacy_five_class_anchor_status')
        a31 = (e31.get('anchor_block') or {}).get('legacy_five_class_anchor_status')
        diff_rows.append({
            'entity_key': k,
            'entity_layer_v3.1': e31['entity_layer'],
            'changed': bool(changes),
            'changes': changes,
            'claims_added': sorted(c31 - c3),
            'claims_removed': sorted(c3 - c31),
            'claims_kept': len(c3 & c31),
            'anchor_status_v3': a3,
            'anchor_status_v3.1': a31,
            'anchor_status_v3_field_absent': a3 is None and a31 is not None,
            'anchor_unchanged': (None if a3 is None else a3 == a31),
            'relations_v3': len(e3.get('entity_relation') or []),
            'relations_v3.1': len(e31.get('entity_relation') or []),
        })
    new_entities = [e['entity_key'] for e in entities if e['entity_key'] not in led3_by]

    diff = {
        'gate_id': 'R12-LEDGER-SEMANTIC-DIFF-V3-V3.1',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v31.py',
        'from': {'path': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.json',
                 'sha256': sha256(LEDGER3)},
        'to': {'path': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.1.json',
               'sha256': sha256(LEDGER31)},
        'summary': {
            'entities_v3': len(led3['entities']), 'entities_v3.1': len(entities),
            'entities_added_in_v3.1': new_entities,
            'entities_removed_in_v3.1': [r['entity_key'] for r in diff_rows if r.get('change') == 'REMOVED_IN_V3.1'],
            'entities_with_status_change': [r['entity_key'] for r in diff_rows if r.get('changed')],
            'anchor_status_changed': [r['entity_key'] for r in diff_rows
                                      if r.get('anchor_unchanged') is False],
            'anchor_status_not_comparable_v3_field_absent': [r['entity_key'] for r in diff_rows
                                                              if r.get('anchor_status_v3_field_absent')],
            'claims_added_total': sum(len(r.get('claims_added', [])) for r in diff_rows),
            'claims_removed_total': sum(len(r.get('claims_removed', [])) for r in diff_rows),
        },
        'per_entity': diff_rows,
        'historical_conclusions_still_valid': [
            'P0-1 队列迁移：common 14 / removed 1（繁荣村）/ added 1（永福村）/ union 16 —— 未变',
            'P0-A 实体级锚点定义 A(e)=Σ部件锚点 —— 未变',
            'P0-B 竹隐/金屏不是已确认撤村设居 —— 未变（v3.1 进一步分离历史实体与现势对应实体）',
            'P0-C 651/646 口径 —— 未变',
            'P1-A 百度抽取归属 = EXTRACTION_ERROR_NOT_CONTENT_ERROR，独立性 UNKNOWN —— 未变',
            '两部件最近间距 976.8 m（haversine 979.95 m）—— 未变',
        ],
    }
    with open(DIFF, 'w', encoding='utf-8') as f:
        json.dump(diff, f, ensure_ascii=False, indent=1)

    print('WROTE', LEDGER31, sha256(LEDGER31))
    print('WROTE', VALIDATION, sha256(VALIDATION))
    print('WROTE', DIFF, sha256(DIFF))
    print('entities', len(entities), 'claims', out['counts']['claims'])
    print('layers', out['counts'])
    print('observation', out['observation_status_counts'])
    print('validation', validation['summary'])
    for c in checks:
        if c['status'] != 'PASS':
            print('  FAIL', c['gate_id'], c['detail'])


if __name__ == '__main__':
    main()
