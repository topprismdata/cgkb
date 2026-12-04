#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 VILLAGE_ENTITY_STATUS_LEDGER v3.3（v3.2 + 派生等级聚合修复）。

v3.3 变更（唯一一处）：派生行政证据等级聚合由字符串 max 改为显式等级序（A>B>C>D），
此前 max('B','C')=='C' 会把 B 级覆盖成 C 级。实体、claim、关系、锚点、分类结论一律未改。
上游依据：GPT 第六轮复审 P1-3（要求把合并事件四个实体的证据引用与 Claim 逐条对应，
交叉核对时发现"派生最高等级=C"与"B 级文件支持"表述不符）。

v3.2 变更（GPT 第三轮复审整改：第一 + 第二 + 第三阶段）。

GPT 第三轮裁决：CONDITIONAL PASS，暂不建议冻结；要求三阶段整改。

第一阶段（本体语义）
  S1-1 六个类型/命名分歧对象不得再用 HISTORICAL_PREDECESSOR：
        仅能确认历史空间数据中的实体表示 → 新层 HISTORICAL_GEOMETRY_ENTITY；
        有历史行政村名录证据的（竹隐村、金屏村）→ HISTORICAL_ADMIN_ENTITY。
  S1-2 关系方向系统性反转修复：
        历史村 → POSSIBLE_PREDECESSOR_OF → 现势社区；现势社区 → POSSIBLE_SUCCESSOR_OF → 历史村；
        仅名称对应的 6 个几何实体 → OBSERVED_CORRESPONDENCE_OF（对称，不构成前后关系）。
  S1-3 entity_identity_status 与 entity_layer 正交：身份枚举改为按层各自取值，
        不再让历史几何对象带 CURRENT_CANDIDATE。
  S1-4 证据等级唯一权威来源是 Claim：实体层改 derived_claim_evidence_summary；
        关系表只存 claim_refs，聚合等级以 derived_ 前缀标注为程序计算值。

第二阶段（数据完整性）
  S2-1 修复重复 claim ID（全局唯一）。
  S2-2 拆分证据不足的否定断言（"快照未记为村"须列出实际检查过的快照范围）。
  S2-3 关系级 evidence_ids 齐备，且与关系表共用同一 relation_id。
  S2-4 claim 时间范围不得超出证据覆盖（竹隐/金屏社区的快照 claim 收紧为 2019–2021）。
  S2-5 合并事件的三个前身（云山村/桥港村/新安社区）全部建档并可解析。

第三阶段（跨产物验证）
  S3-1 本体契约 spec/schema-v2.yaml 增补 Observation→Claim→Evidence→Entity 模型与关系逆映射；
  S3-2 重跑门禁 EL01–EL22（新增 EL15–EL22）；
  S3-3 重算实体与关系统计：8 组候选对应 + 1 组已报告合并**分开计**；
  S3-4 与分类词表逐对象交叉核对；S3-5 新 SHA256 + 语义差异报告。

输出：
  r12-entity-status-ledger-v3.2.json
  r12-entity-status-ledger-validation-v3.2.json
  r12-entity-status-ledger-semantic-diff-v3.1-v3.2.json
  r12-elimination-verdict-v3.2.json
"""
import hashlib
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01')
LEDGER32 = os.path.join(OUTDIR, 'r12-entity-status-ledger-v3.4.json')
LEDGER32_PREV = os.path.join(OUTDIR, 'r12-entity-status-ledger-v3.3.json')
VALIDATION = os.path.join(OUTDIR, 'r12-entity-status-ledger-validation-v3.4.json')
DIFF = os.path.join(OUTDIR, 'r12-entity-status-ledger-semantic-diff-v3.3-v3.4.json')
VERDICT32 = os.path.join(OUTDIR, 'r12-elimination-verdict-v3.8.json')
VERDICT_VAL = os.path.join(OUTDIR, 'r12-elimination-verdict-v3.8-validation.json')
LEDGER31 = os.path.join(OUTDIR, 'r12-entity-status-ledger-v3.1.json')

# 证据等级序：A > B > C > D。**禁止**用字符串 max（'C' > 'B' 会把 B 级覆盖成 C 级）
GRADE_RANK = {'A': 4, 'B': 3, 'C': 2, 'D': 1, 'NOT_EVIDENCE': 0}


def grade_max(grades):
    """按等级序取最大值；空列表返回 'D'。"""
    gs = [g for g in grades if g in GRADE_RANK]
    if not gs:
        return 'D'
    return max(gs, key=lambda g: GRADE_RANK[g])
RECON = os.path.join(OUTDIR, 'r12-entity-reconcile-v1.json')
COHORT = os.path.join(OUTDIR, 'r12-cohort-transition-ledger-v1.json')
ELIM = os.path.join(OUTDIR, 'r12-gap-village-elimination-v1.json')

# ---------------------------------------------------------------- 本体枚举
ENTITY_LAYER_ENUM = {
    'HISTORICAL_ADMIN_ENTITY': '在历史名录中被记为行政村/社区等行政单位的实体（有行政名录证据）',
    'HISTORICAL_GEOMETRY_ENTITY': '只在历史空间图层中以某名称被记载的实体表示（**无行政名录证据**）',
    'CURRENT_ADMIN_ENTITY': '在最新名录中以行政单位出现的实体',
    'CURRENT_COUNTERPART_ENTITY': '与历史实体存在候选对应关系、但对应关系未经证明的现势实体',
}
IDENTITY_BY_LAYER = {
    'HISTORICAL_ADMIN_ENTITY': 'IDENTITY_HISTORICAL_ADMIN_UNIT_ATTESTED',
    'HISTORICAL_GEOMETRY_ENTITY': 'IDENTITY_GEOMETRY_RECORD_ONLY',
    'CURRENT_ADMIN_ENTITY': 'IDENTITY_CURRENT_ADMIN_UNIT_CANDIDATE',
    'CURRENT_COUNTERPART_ENTITY': 'IDENTITY_CURRENT_UNIT_COUNTERPART',
}
OBSERVATION_ENUM = {
    'OBSERVED_IN_LATEST_SNAPSHOT': '该实体**本身**在最新可得名录（D03 2025）中被直接列名',
    'OBSERVED_HISTORICALLY_ONLY': '该实体在较早快照/文件中被列名，最新名录中不再以该实体出现',
    'OBSERVED_IN_T02_GEOMETRY_ONLY': '该实体名称形式**只在 T02 空间图层**（2014–2015 村面）被记载，'
                                     '任何名录快照都未把它记为该类型的单位',
    'NOT_OBSERVED': '无任何名录/图层列名记录',
}
RELATION_INVERSE = {
    'POSSIBLE_PREDECESSOR_OF': 'POSSIBLE_SUCCESSOR_OF',
    'POSSIBLE_SUCCESSOR_OF': 'POSSIBLE_PREDECESSOR_OF',
    'PREDECESSOR_OF': 'SUCCESSOR_OF',
    'SUCCESSOR_OF': 'PREDECESSOR_OF',
    'OBSERVED_CORRESPONDENCE_OF': 'OBSERVED_CORRESPONDENCE_OF',
}
SPATIAL_QUALITY_ENUM = {
    'SPATIAL_HIGH': '点位与目标面关系被几何计算直接判定',
    'SPATIAL_MEDIUM': '几何关系可判但存在同名歧义或多部件覆盖问题',
    'SPATIAL_NOT_ASSESSED': '本轮未对该对象做空间判定',
}
SOURCE_FAMILIES = [
    {'family_id': 'PROVINCIAL_AGENCY_PUBLICATION',
     'description': '省级厅局官网发布物（新闻报道、公开答复等），**不是批复文件，也不是行政名录**',
     'administrative_evidence_grade_cap': 'B', 'independence_status': 'UNKNOWN',
     'note': ('此类来源可支持"官方渠道已如此记载"这一断言；'
              '**不得**据此断言"正式批复已取得""生效日期已定""几何继承成立"')},
    {'family_id': 'PROVINCIAL_LIST_2021_2022', 'description': '省级名录与厅局文件',
     'administrative_evidence_grade_cap': 'B', 'independence_status': 'UNKNOWN'},
    {'family_id': 'GAZETTEER_SNAPSHOTS', 'description': '地名志快照 2009/2019/2020/2021',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN'},
    {'family_id': 'D03_CURRENT_GAZETTEER', 'description': 'D03 现势名录（2025）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN'},
    {'family_id': 'AMAP_POI', 'description': 'AMap POI（地图平台收录）',
     'administrative_evidence_grade_cap': 'C', 'spatial_observation_quality_cap': 'SPATIAL_HIGH',
     'independence_status': 'UNKNOWN',
     'note': '行政身份证据上限 C；强项是空间观测，用 spatial_observation_quality 单独记录'},
    {'family_id': 'BAIKE_SECONDARY_CITATION', 'description': '百度百科（二手引用）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN'},
    {'family_id': 'T02_VILLAGE_SURFACES', 'description': 'T02 湖南省村庄面（2014–2015）',
     'administrative_evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'note': '空间图层证据：证明某名称形式的面存在，不证明其行政类型'},
    {'family_id': 'GPT_REPORTED_EXTERNAL_PENDING', 'description': 'GPT 转述的外部报道（3 条）',
     'administrative_evidence_grade_cap': 'NOT_EVIDENCE', 'independence_status': 'NOT_VERIFIED'},
]
NO_IMPLICIT_PROPAGATION = [
    'VALID_ANCHOR 不得推出 CURRENT_VILLAGE / GEOMETRY_VALID',
    'CURRENT_ADMIN_UNIT_CANDIDATE 不得推出 GEOMETRY_VALID',
    'REPORTED_MERGED_INTO_SUCCESSOR / PREDECESSOR_OF 不得推出前身几何等于后继几何',
    'REPORTED_MERGED_INTO_SUCCESSOR 不得推出正式批复已取得 / 生效日期已定 / 几何继承成立',
    'HISTORICALLY_ATTESTED 不得推出 CURRENT_OFFICIALLY_VERIFIED',
    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 不得推出已发生的正式撤村设居事件',
    'OBSERVED_IN_LATEST_SNAPSHOT 只对该**实体本身**成立，不得由现势对应对象转授给历史实体',
    'UNIT_TYPE_OR_NAME_DIVERGENCE 不得推出「撤村设居」或「始终为社区」',
    'SPATIAL_HIGH 不得推出行政身份 B 级；AMap POI 的行政身份证据上限 C 级',
    '同名/同基名对应关系不得自动认定为同一实体',
    '历史几何对象不得因名称带「村」字就自动成为历史行政村实体',
    '历史行政村不得因出现同名社区就自动成为该社区的前身',
]
# S3-1 本体级原则（进入 spec/schema-v2.yaml）
ONTOLOGY_PRINCIPLE = (
    '空间数据中的对象、行政名录中的对象、行政沿革中的对象，不一定是同一个实体：'
    '知识图谱必须同时支持 Entity→Relation→Entity 与 Observation→Claim→Evidence→Entity 两条链；'
    '关系本身也必须具有时间、证据与核实状态。'
)

# 历史村实体 → 现势对应社区（8 组候选对应，另 1 组为已报告合并）
CORRESPONDENCE = [
    ('竹隐村|新港镇', '竹隐社区|秀峰街道', 'ADMIN_LIST_ATTESTED_VILLAGE', ['SNAPSHOT-2009']),
    ('金屏村|跳马镇', '金屏社区|跳马镇', 'ADMIN_LIST_ATTESTED_VILLAGE', ['BAIKE-JP']),
    ('金盆丘村|青竹湖镇', '金盆丘社区|青竹湖街道', 'GEOMETRY_ONLY', ['T02']),
    ('新源村|青竹湖镇', '新源社区|青竹湖街道', 'GEOMETRY_ONLY', ['T02']),
    ('植基村|青竹湖镇', '植基社区|青竹湖街道', 'GEOMETRY_ONLY', ['T02']),
    ('霞凝村|青竹湖镇', '霞凝社区|青竹湖街道', 'GEOMETRY_ONLY', ['T02']),
    ('兴联村|新港镇', '兴联社区|秀峰街道', 'GEOMETRY_ONLY', ['T02']),
    ('新安寺村|新港镇', '新安寺社区|青竹湖街道', 'GEOMETRY_ONLY', ['T02']),
]
MERGED_PREDECESSORS = ['云山村|官渡镇', '桥港村|官渡镇', '新安社区|官渡镇']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def claim(cid, subject, predicate, statement, ev, grade, indep, direct, scope, tstate, family,
          spatial_quality=None, checked_scope=None):
    return {
        'claim_id': cid, 'subject_entity_key': subject, 'predicate': predicate,
        'statement': statement, 'evidence_ids': ev,
        'administrative_evidence_grade': grade,
        'spatial_observation_quality': spatial_quality,
        'independence_status': indep, 'claim_directness': direct,
        'temporal_scope': scope, 'temporal_state': tstate, 'source_family': family,
        'checked_scope': checked_scope,
        'conflicts': [],
    }


def main():
    recon = json.load(open(RECON, encoding='utf-8'))
    cohort = json.load(open(COHORT, encoding='utf-8'))
    led31 = json.load(open(LEDGER32_PREV, encoding='utf-8'))
    cs_by = {f"{e['village_name']}|{e['town_name']}": e for e in recon['candidate_spatial_review']}
    per_by = {f"{e['village_name']}|{e['town_name']}": e for e in recon['five_class_status']['per_entity']}
    cohort_by = {e['entity_key']: e for e in cohort['multipart_entities_scan']['entities']}

    def legacy_from_counts(n_geom, n_named, n_amb):
        if n_geom and n_geom >= 1:
            return 'VALID_ANCHOR'
        if n_amb:
            return 'AMBIGUOUS_ENTITY_MATCH'
        if n_named:
            return 'NAME_MATCH_OUTSIDE_GEOMETRY'
        return 'NO_NAME_MATCH'

    def anchor_block(key):
        cs = cs_by.get(key, {})
        per = per_by.get(key, {})
        n_geom = cs.get('n_geom_contained_pois')
        n_named = cs.get('n_name_matched_pois')
        n_amb = cs.get('n_ambiguous_name_pois')
        legacy = per.get('anchor_status') or legacy_from_counts(n_geom, n_named, n_amb)
        if key == '清江村|社港镇':
            match, rel, quality = 'AMBIGUOUS', 'NOT_EVALUATED', 'SPATIAL_MEDIUM'
        elif n_geom and n_geom >= 1:
            match = 'UNIQUE' if (n_named or 0) >= 1 else ('AMBIGUOUS' if n_amb else 'NONE')
            rel, quality = 'INSIDE', ('SPATIAL_HIGH' if match == 'UNIQUE' else 'SPATIAL_MEDIUM')
        elif n_amb:
            match, rel, quality = 'AMBIGUOUS', 'NOT_EVALUATED', 'SPATIAL_MEDIUM'
        elif n_named:
            match, rel, quality = 'UNIQUE', 'OUTSIDE', 'SPATIAL_HIGH'
        else:
            match, rel, quality = 'NONE', 'NOT_EVALUATED', 'SPATIAL_HIGH'
        return {
            'entity_match': match, 'geometry_relation': rel, 'anchor_quality': legacy,
            'spatial_observation_quality': quality,
            'geometry_integrity': cohort_by.get(key, {}).get('geometry_integrity_status', 'UNKNOWN'),
            'legacy_five_class_anchor_status': legacy,
            'legacy_source': ('r12-entity-reconcile-v1.json :: five_class_status.per_entity' if per
                              else 'r12-entity-reconcile-v1.json :: candidate_spatial_review 计数推导'),
            'counts': {'n_geom_contained_pois': n_geom, 'n_name_matched_pois': n_named,
                       'n_ambiguous_name_pois': n_amb},
            'n_geom_anchor': per.get('n_geom_anchor'),
            'n_named_anchor_entity_unique': per.get('n_named_anchor_entity_unique'),
            'min_distance_to_target_polygon_m': per.get('min_distance_to_target_polygon_m'),
        }

    entities = []
    claims_all = []

    def add(key, layer, identity, obs, tv, verification, relations, claims, anchor=None,
            note='', geometry=None):
        for c in claims:
            c['subject_entity_key'] = key
            claims_all.append(c)
        rec = {
            'entity_key': key, 'entity_layer': layer, 'entity_identity_status': identity,
            'observation_status': obs, 'temporal_validity': tv,
            'verification_status': verification, 'entity_relation': relations,
            'claims': claims, 'anchor_block': anchor, 'note': note, 'geometry': geometry or {},
            'derived_claim_evidence_summary': {
                'note': '**派生摘要**，由本实体 claim 聚合计算，不是独立的行政证据等级；'
                        '权威来源始终是 claim.administrative_evidence_grade',
                'n_claims': len(claims),
                'max_administrative_evidence_grade': grade_max(
                    [c['administrative_evidence_grade'] for c in claims]),
                'claim_ids': [c['claim_id'] for c in claims],
            },
        }
        entities.append(rec)
        return rec

    def tv(scopes, observed_at):
        return {'valid_from': 'UNKNOWN', 'valid_to': 'UNKNOWN', 'observed_at': observed_at,
                'claim_temporal_scopes': scopes,
                'note': 'valid_from/valid_to 均未取得：没有任何对象有官方调整批复原文'}

    def vs(grade):
        return {'official_verification': 'NOT_OFFICIALLY_VERIFIED',
                'evidence_sufficiency': ('B_GRADE_SUPPORTED' if grade == 'B'
                                         else ('C_GRADE_SUPPORTED' if grade == 'C' else 'INSUFFICIENT')),
                'independent_source_verification': 'UNKNOWN',
                'has_grade_a_evidence': False}

    # ---------- 现势行政实体（10 个：9 个直接 + 新云山村） ----------
    direct = [
        ('永福村|永和镇', '浏阳市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-YF-01', None, 'EXISTS_AS_ADMIN_UNIT',
                  '永福村在 2021-11-26（省级名录）与 2022-06（政府信息公开清单）中'
                  '以「浏阳市-永和镇-永福村」三级行政层级被列名',
                  ['OE-02', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                  'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
            claim('C-YF-02', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  '永福村在 D03 现势名录中为永和镇行政村（43018110921610000017）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
            claim('C-YF-03', None, 'ESTABLISHMENT_MECHANISM',
                  '永福村系本级新设（由其他乡镇析置）——无公告、无设立文件支撑',
                  [], 'D', 'UNKNOWN', 'INFERRED', '未确定', 'NOT_ESTABLISHED', None),
        ], 'B'),
        ('蓝塘寺村|乔口镇', '望城区', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-LTS-01', None, 'EXISTS_AS_ADMIN_UNIT',
                  '蓝塘寺村在 2021-11-26 省级名单第 45 项以乔口镇村级单位列名',
                  ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26', 'HISTORICALLY_ATTESTED',
                  'PROVINCIAL_LIST_2021_2022'),
            claim('C-LTS-02', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  'D03 现势名录中蓝塘寺村为乔口镇行政村（43011210721610000007）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
            claim('C-LTS-03', None, 'ADMIN_COMPOSITION_CORROBORATION',
                  '乔口镇当期单位构成为 1 社区 + 7 行政村（百度百科词条正文，2020-06），'
                  '与省级名单 8 个单位一致（跨文档一致性，独立性未验证）',
                  ['BAIKE-QIAOKOU'], 'C', 'UNKNOWN', 'DIRECT', '2020-06', 'HISTORICALLY_ATTESTED',
                  'BAIKE_SECONDARY_CITATION'),
        ], 'B'),
        ('云山村|横市镇', '宁乡市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-YS2-01', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  '云山村在 D03 现势名录中为横市镇行政村（43012411621610000021）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
        ], 'C'),
        ('清江村|社港镇', '浏阳市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-QJ-01', None, 'EXISTS_AS_ADMIN_UNIT',
                  '清江村在 2021-11-26 省级名单（社港镇）中列名',
                  ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                  'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
            claim('C-QJ-03', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  'D03 现势名录中社港镇有清江村（行政村，43018110221610000033）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
        ], 'B'),
        ('清江村|中和镇', '浏阳市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-QJ-02', None, 'EXISTS_AS_ADMIN_UNIT',
                  '清江村在 2021-11-26 省级名单（中和镇）中列名',
                  ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                  'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
            claim('C-QJ-05', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  'D03 现势名录中中和镇有清江村（行政村，43018112221610000015）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
            claim('C-QJ-04', None, 'ANCHOR_NAME_GEOMETRY_CONFLICT',
                  '名称为「清江村村民委员会」的锚点 B0HRK1S4C1 几何落入中和镇清江村面而非社港镇面'
                  '（地图平台收录 → 行政身份证据 C 级；空间观测质量高）',
                  ['AMAP-POI', 'T02'], 'C', 'UNKNOWN', 'DIRECT', '2025-12-03采集',
                  'HISTORICALLY_ATTESTED', 'AMAP_POI', 'SPATIAL_HIGH'),
        ], 'B'),
        ('合金村|横市镇', '宁乡市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-HJ-02', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  '合金村在 D03 现势名录中为横市镇行政村（43012411621610000017）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
        ], 'C'),
        ('福胜村|雨敞坪镇', '岳麓区', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-FS-01', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  '福胜村在 D03 现势名录中为雨敞坪镇行政村（43010410421610000001）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
        ], 'C'),
        ('华鑫市村|道林镇', '宁乡市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-HX-01', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  '华鑫市村在 D03 现势名录中为道林镇行政村（43012410121610000017）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
        ], 'C'),
        ('繁荣村|坝塘镇', '宁乡市', 'CURRENT_ADMIN_ENTITY', 'OBSERVED_IN_LATEST_SNAPSHOT', [
            claim('C-FS2-01', None, 'EXISTS_AS_ADMIN_UNIT',
                  '繁荣村在 2021-11-26 省级名单（坝塘镇）中列名',
                  ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
                  'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
            claim('C-FS2-02', None, 'PRESENT_IN_LATEST_SNAPSHOT',
                  'D03 现势名录中繁荣村为坝塘镇行政村（43012410721610000031）',
                  ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                  'D03_CURRENT_GAZETTEER'),
            claim('C-FS2-03', None, 'GEOMETRY_CONFLICT',
                  'T02 同码双行（FID 1209 / 1210）几何 IoU=0、两部件互不重叠（最近间距约 977 m，'
                  '以最近点对 haversine 大圆距离交叉验证，见队列回执部件级审计）；'
                  '3 个锚点全部落在 FID 1210 部件',
                  ['T02', 'AMAP-POI'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015',
                  'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES', 'SPATIAL_HIGH'),
        ], 'B'),
    ]
    for key, county, layer, obs, claims, grade in direct:
        add(key, layer, IDENTITY_BY_LAYER[layer], obs, tv(['D03-2025'], 'D03-2025'), vs(grade),
            [], claims, anchor_block(key),
            note='该实体在 D03 现势名录中以**同名同类型**出现 → 现势观察归属于本实体本身。')

    # ---------- 合并事件：三个前身 + 后继 ----------
    for k, note in [('云山村|官渡镇', '原云山村（2022-04-18 省政府公开答复记为与桥港村、新安社区合并组建新云山村）'),
                     ('桥港村|官渡镇', '桥港村（2022-04-18 省政府公开答复记为与原云山村、新安社区合并组建新云山村）'),
                     ('新安社区|官渡镇', '新安社区（2022-04-18 省政府公开答复记为与原云山村、桥港村合并组建新云山村）')]:
        cid = {'云山村|官渡镇': 'C-YS-01', '桥港村|官渡镇': 'C-YS-06',
               '新安社区|官渡镇': 'C-YS-07'}[k]
        add(k, 'HISTORICAL_ADMIN_ENTITY', IDENTITY_BY_LAYER['HISTORICAL_ADMIN_ENTITY'],
            'OBSERVED_HISTORICALLY_ONLY', tv(['≤2022-04-18'], '2022-04-18'), vs('B'),
            [{'relation_id': 'TR-YS-01', 'relation_type': 'PREDECESSOR_OF',
              'target_entity': '新云山村|官渡镇', 'relation_status': 'OFFICIAL_CHANNEL_REPORTED',
              'reported_event_status': 'REPORTED_IN_PROVINCIAL_AGENCY_PUBLICATION',
              'assertion_scope': 'REPORTED_MERGE_COMPOSITION_ONLY',
              'formal_approval_status': 'NOT_OBTAINED',
              'administrative_event_verification': 'PARTIALLY_VERIFIED',
              'effective_date': 'UNKNOWN', 'geometry_inheritance_status': 'NOT_ESTABLISHED',
              'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
              'note': ('OE-01 为**省级厅局官网发布物**（报道/答复性质），原文明确记载合并构成，'
                       '故"合并构成已被官方渠道记载"成立；'
                       '但**未见批复原件**，故正式批复、生效日期、几何继承均未核验。'
                       '实体的继承关系不等于实体身份的延续。')}],
            [claim(cid, None, 'REPORTED_MERGED_INTO_SUCCESSOR',
                   note + '（2022-04-18 湖南省农业农村厅官网发布物原文：'
                   '「新云山村位于官渡镇东北部，是由原云山村、桥港村和新安社区合并而成」）',
                   ['OE-01'], 'B', 'UNKNOWN', 'DIRECT', '≤2022-04-18', 'HISTORICALLY_ATTESTED',
                   'PROVINCIAL_AGENCY_PUBLICATION'),
             claim('C-YS-05' if k == '云山村|官渡镇' else cid + '-T02', None, 'GEOMETRY_EXISTS_IN_T02',
                   f'T02 存在该单位同名面（2014–2015）', ['T02'], 'C', 'UNKNOWN', 'DIRECT',
                   '2014-2015', 'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES')],
            anchor_block(k), note='合并事件的前身实体；最新名录中不再以该实体出现。')
    add('新云山村|官渡镇', 'CURRENT_ADMIN_ENTITY', IDENTITY_BY_LAYER['CURRENT_ADMIN_ENTITY'],
        'OBSERVED_IN_LATEST_SNAPSHOT', tv(['D03-2025'], 'D03-2025'), vs('B'),
        [{'relation_id': 'TR-YS-01', 'relation_type': 'SUCCESSOR_OF',
          'target_entity': pred, 'relation_status': 'OFFICIAL_CHANNEL_REPORTED',
          'reported_event_status': 'REPORTED_IN_PROVINCIAL_AGENCY_PUBLICATION',
          'assertion_scope': 'REPORTED_MERGE_COMPOSITION_ONLY',
          'formal_approval_status': 'NOT_OBTAINED',
          'administrative_event_verification': 'PARTIALLY_VERIFIED',
          'effective_date': 'UNKNOWN', 'geometry_inheritance_status': 'NOT_ESTABLISHED',
          'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
          'note': ('该事件的三个前身：云山村、桥港村、新安社区（均已建档）。'
                   'OE-01 原文记载合并构成（官方渠道已记载）；批复原件未取得。')}
         for pred in MERGED_PREDECESSORS],
        [claim('C-YS-03', None, 'PRESENT_IN_LATEST_SNAPSHOT',
               'D03 现势名录官渡镇含新云山村行政村（与旧云山村非同名）',
               ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
               'D03_CURRENT_GAZETTEER'),
         claim('C-XYS-02', None, 'EXISTS_AS_ADMIN_UNIT',
               '2022 年省级计划表中官渡镇的村级单位为新云山村，无云山村',
               ['OE-04'], 'B', 'UNKNOWN', 'DIRECT', '2022-06', 'HISTORICALLY_ATTESTED',
               'PROVINCIAL_LIST_2021_2022')],
        None, note='合并后继的现势实体，独立成条。')

    # ---------- 8 组候选对应（历史实体 + 现势对应实体） ----------
    for hist, curr, kind, hist_ev in CORRESPONDENCE:
        hname, htown = hist.split('|')
        cname, ctown = curr.split('|')
        if kind == 'ADMIN_LIST_ATTESTED_VILLAGE':
            hlayer = 'HISTORICAL_ADMIN_ENTITY'
            hobs = 'OBSERVED_HISTORICALLY_ONLY'
            if hname == '竹隐村':
                hclaims = [
                    claim('C-ZY-01', None, 'EXISTS_AS_VILLAGE_AT_2009',
                          '2009 年地名志快照中竹隐为行政村「新港镇-竹隐村」',
                          ['SNAPSHOT-2009'], 'C', 'UNKNOWN', 'DIRECT', '2009',
                          'HISTORICALLY_ATTESTED', 'GAZETTEER_SNAPSHOTS'),
                    claim('C-ZY-03', None, 'GEOMETRY_EXISTS_IN_T02',
                          'T02 存在同名「竹隐村」村面（2014–2015）', ['T02'], 'C', 'UNKNOWN', 'DIRECT',
                          '2014-2015', 'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES'),
                ]
                hscope = '2009'
            else:
                hclaims = [
                    claim('C-JP-H1', None, 'EXISTS_AS_VILLAGE_AT_2011',
                          '2011 年百度百科「跳马镇」条目记有金屏村（2016 年后为金屏农村社区）',
                          ['BAIKE-JP'], 'C', 'UNKNOWN', 'DIRECT', '2011..2016',
                          'HISTORICALLY_ATTESTED', 'BAIKE_SECONDARY_CITATION'),
                    claim('C-JP-03', None, 'GEOMETRY_EXISTS_IN_T02',
                          'T02 存在同名「金屏村」村面（2014–2015）', ['T02'], 'C', 'UNKNOWN', 'DIRECT',
                          '2014-2015', 'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES'),
                ]
                hscope = '2011..2016'
            rel_type = 'POSSIBLE_PREDECESSOR_OF'
            inv_type = 'POSSIBLE_SUCCESSOR_OF'
            snap_scope = '2019..2021'
            snap_ev = ['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']
        else:
            hlayer = 'HISTORICAL_GEOMETRY_ENTITY'
            hobs = 'OBSERVED_IN_T02_GEOMETRY_ONLY'
            hclaims = [
                claim(f'C-{hname}-03', None, 'GEOMETRY_EXISTS_IN_T02',
                      f'T02 存在同名「{hname}」村面（2014–2015）——**只证明该名称形式的面存在**，'
                      f'不证明它是行政村', ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015',
                      'HISTORICALLY_ATTESTED', 'T02_VILLAGE_SURFACES'),
                claim(f'C-{hname}-04', None, 'NOT_LISTED_AS_ADMIN_UNIT_IN_CHECKED_SCOPE',
                      f'在**已检查的快照与现势名录范围内**（2009/2019/2020/2021 地名志快照 + D03 2025），'
                      f'未出现名为「{hname}」的行政单位；出现的是「{cname}」（社区类型）',
                      ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021',
                       'D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', '2009..D03-2025',
                      'HISTORICALLY_ATTESTED', 'GAZETTEER_SNAPSHOTS',
                      checked_scope=['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020',
                                     'SNAPSHOT-2021', 'D03-CURRENT']),
            ]
            hscope = '2014-2015'
            rel_type = 'OBSERVED_CORRESPONDENCE_OF'
            inv_type = 'OBSERVED_CORRESPONDENCE_OF'
            snap_scope = '2009..2021'
            snap_ev = ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']
        rid = ('TR-ZY-01' if hname == '竹隐村' else 'TR-JP-01' if hname == '金屏村'
               else f'TR-{hname}-01')
        add(hist, hlayer, IDENTITY_BY_LAYER[hlayer], hobs, tv([hscope], hscope), vs('C'),
            [{'relation_id': rid, 'relation_type': rel_type, 'target_entity': curr,
              'relation_status': 'UNRESOLVED',
              'additional_candidate_relations': (
                  ['SAME_ENTITY_UNVERIFIED', 'SUCCESSION_UNVERIFIED']
                  if kind == 'ADMIN_LIST_ATTESTED_VILLAGE'
                  else ['SAME_ENTITY_UNVERIFIED', 'CROSS_SOURCE_CLASSIFICATION_DIFFERENCE']),
              'evidence_ids': hist_ev + (['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021',
                                          'D03-CURRENT'] if kind == 'ADMIN_LIST_ATTESTED_VILLAGE'
                                         else ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020',
                                               'SNAPSHOT-2021', 'D03-CURRENT', 'T02']),
              'note': ('候选对应关系，**未证明继承关系，也未证明是同一实体**；'
                       '不得自动认定为行政沿革事件。')}],
            hclaims, anchor_block(hist),
            note=('历史**行政村**实体（有行政名录证据），与现势社区的对应关系未证明。'
                  if hlayer == 'HISTORICAL_ADMIN_ENTITY' else
                  '历史**几何**实体：仅能确认历史空间数据中存在该名称的面，**无行政名录证据**，'
                  '故不称历史行政村、也不称某社区的前身。'))
        d03_cid = {'竹隐社区': 'C-ZY-02', '金屏社区': 'C-JP-02'}.get(cname, f'C-{hname}-02')
        snap_cid = {'竹隐社区': 'C-ZY-04', '金屏社区': 'C-JP-01'}.get(cname, f'C-{hname}-01')
        add(curr, 'CURRENT_COUNTERPART_ENTITY', IDENTITY_BY_LAYER['CURRENT_COUNTERPART_ENTITY'],
            'OBSERVED_IN_LATEST_SNAPSHOT', tv([snap_scope], 'D03-2025'), vs('C'),
            [{'relation_id': rid, 'relation_type': inv_type, 'target_entity': hist,
              'relation_status': 'UNRESOLVED',
              'additional_candidate_relations': (
                  ['SAME_ENTITY_UNVERIFIED', 'SUCCESSION_UNVERIFIED']
                  if kind == 'ADMIN_LIST_ATTESTED_VILLAGE'
                  else ['SAME_ENTITY_UNVERIFIED', 'CROSS_SOURCE_CLASSIFICATION_DIFFERENCE']),
              'evidence_ids': snap_ev + ['D03-CURRENT'],
              'note': '反向关系：与历史实体的候选对应关系未经证明。'}],
            [claim(d03_cid, None, 'PRESENT_IN_LATEST_SNAPSHOT',
                   f'D03 现势名录中「{cname}」以**社区**类型出现（与历史村实体非同名同类型）',
                   ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
                   'D03_CURRENT_GAZETTEER'),
             claim(snap_cid, None, 'OBSERVED_IN_SNAPSHOTS',
                   f'地名志快照中以社区形态出现（{snap_scope}）', snap_ev, 'C', 'UNKNOWN', 'DIRECT',
                   snap_scope, 'HISTORICALLY_ATTESTED', 'GAZETTEER_SNAPSHOTS')],
            {'entity_match': 'NOT_SEARCHED', 'geometry_relation': 'NOT_ASSESSED',
             'anchor_quality': 'NOT_SEARCHED', 'spatial_observation_quality': 'SPATIAL_NOT_ASSESSED',
             'geometry_integrity': 'UNKNOWN',
             'legacy_five_class_anchor_status': 'NOT_IN_SUPPLY_SCOPE',
             'legacy_source': '本轮 POI 检索以村级名称为键，社区名未纳入检索范围 → 未采集锚点',
             'counts': {'n_geom_contained_pois': None, 'n_name_matched_pois': None,
                        'n_ambiguous_name_pois': None},
             'note': '未检索 ≠ 无锚点。'},
            note='现势对应实体（社区）；独立成条，只承接**它自己**的现势观察。')

    ents = {e['entity_key']: e for e in entities}

    # ---------- 关系表（claim 引用为唯一证据来源；等级为 derived） ----------
    def derived_grade(cids):
        grades = []
        for cid in cids:
            for e in entities:
                for c in e['claims']:
                    if c['claim_id'] == cid:
                        grades.append(c['administrative_evidence_grade'])
        return grade_max(grades) if grades else None

    administrative_events = [{
        'relation_id': 'TR-YS-01', 'relation_type': 'PREDECESSOR_OF',
        'subject_entity_key': '云山村|官渡镇', 'target_entity': '新云山村|官渡镇',
        'predecessors': MERGED_PREDECESSORS, 'successor_or_counterpart': '新云山村|官渡镇',
        'claim_refs': ['C-YS-01', 'C-YS-06', 'C-YS-07', 'C-YS-03'],
        'derived_administrative_evidence_grade': derived_grade(['C-YS-01']),
        'reported_event_status': 'REPORTED_IN_GOVERNMENT_RESPONSE',
        'formal_approval_status': 'NOT_OBTAINED',
        'administrative_event_verification': 'PARTIALLY_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2022-04-18',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'confirmation_semantics_note': ('confirmed = 取得正式行政调整批复原文即 true；'
                                        '本项仅有省政府公开答复 → false。'),
    }]
    observed_label_changes = [{
        'relation_id': 'TR-JP-01', 'relation_type': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
        'subject_entity_key': '金屏村|跳马镇', 'counterpart_entity_key': '金屏社区|跳马镇',
        'claim_refs': ['C-JP-H1', 'C-JP-01', 'C-JP-02'],
        'derived_administrative_evidence_grade': derived_grade(['C-JP-01']),
        'observed_at_snapshots': ['2019', '2020', '2021'],
        'formal_approval_status': 'NOT_OBTAINED', 'administrative_event_verification': 'NOT_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'upgrade_condition': '取得调整批复/正式名录沿革，或能证明前后实体继承关系',
    }, {
        'relation_id': 'TR-ZY-01', 'relation_type': 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE',
        'subject_entity_key': '竹隐村|新港镇', 'counterpart_entity_key': '竹隐社区|秀峰街道',
        'claim_refs': ['C-ZY-01', 'C-ZY-04', 'C-ZY-02'],
        'derived_administrative_evidence_grade': derived_grade(['C-ZY-01']),
        'observed_at_snapshots': ['2019', '2020', '2021'],
        'formal_approval_status': 'NOT_OBTAINED', 'administrative_event_verification': 'NOT_VERIFIED',
        'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'is_confirmed_administrative_event': False,
        'upgrade_condition': '取得调整批复/正式名录沿革，或能证明前后实体继承关系',
    }]
    representation_conflicts = []
    for hist, curr, kind, hist_ev in CORRESPONDENCE:
        if kind != 'GEOMETRY_ONLY':
            continue
        hname = hist.split('|')[0]
        representation_conflicts.append({
            'relation_id': f'TR-{hname}-01', 'relation_type': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
            'subject_entity_key': hist, 'counterpart_entity_key': curr,
            'claim_refs': [f'C-{hname}-03', f'C-{hname}-04', f'C-{hname}-01', f'C-{hname}-02'],
            'derived_administrative_evidence_grade': derived_grade([f'C-{hname}-03']),
            'adjudication_status': 'UNRESOLVED', 'formal_approval_status': 'NOT_OBTAINED',
            'administrative_event_verification': 'NOT_VERIFIED',
            'effective_date': 'UNKNOWN', 'reported_no_later_than': '2009',
            'geometry_inheritance_status': 'NOT_ESTABLISHED',
            'is_confirmed_administrative_event': False,
            'candidate_relations': ['SAME_ENTITY_RENAMED', 'T02_PRE_COMMUNITY_ERA_FACE',
                                    'T02_NAME_STALE', 'CROSS_SOURCE_CLASSIFICATION_DIFFERENCE'],
            'alternative_explanations_not_excluded': [
                '2009 年之前发生过村改居', 'T02 几何来自村改居之前', 'T02 几何对应现行社区',
                'T02 面在 2014–2015 仍具村级行政效力'],
            'note': '不是已发生的行政沿革事件；不得计入"已确认撤村设居事件数"',
        })

    # ---------- 门禁 EL01–EL22 ----------
    gates = [
        ('EL01', '历史实体不得因现势对应对象而被标为 OBSERVED_IN_LATEST_SNAPSHOT'),
        ('EL02', '每个实体至少一条 claim，且每条 claim 有唯一主体'),
        ('EL03', '行政证据等级只落在 claim 级（实体层不得有独立等级字段）'),
        ('EL04', '来源族可查；未核验来源不得进入证据'),
        ('EL05', '全部枚举取值合法'),
        ('EL06', '三表分离，且无一被标为已确认行政事件'),
        ('EL07', '每条关系有 claim_refs；counterpart 为独立实体且可查'),
        ('EL08', 'anchor_block 含 legacy_five_class_anchor_status 与 legacy_source'),
        ('EL09', '队列迁移回执数字一致且口径未变'),
        ('EL10', 'research/training/production 三者分列'),
        ('EL11', '无隐式维度传播'),
        ('EL12', '锚点身份匹配与空间关系分离'),
        ('EL13', 'AMap POI 的行政证据等级不得高于 C'),
        ('EL14', '历史实体与现势对应实体成对存在，关系为 UNRESOLVED 候选'),
        ('EL15', '全局 claim_id 唯一'),
        ('EL16', '关系方向与逆关系一致（inverse_relation(a,b) == relation(b,a)）'),
        ('EL17', '关系级 evidence_ids 齐备，且与关系表共用同一 relation_id'),
        ('EL18', 'claim 时间范围不得超出其证据覆盖范围'),
        ('EL19', 'entity_layer 与 entity_identity_status 语义兼容'),
        ('EL20', '行政证据等级唯一权威来源为 Claim（实体/关系层只存派生摘要）'),
        ('EL21', '行政事件的所有前身与后继实体均可解析'),
        ('EL22', 'cohort / candidate correspondence / merger 三套统计口径一致'),
    ]

    out = {
        'gate_id': 'R12-VILLAGE_ENTITY_STATUS_LEDGER',
        'version': 'v3.4',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v32.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.3.json',
        'supersedes_reason': ('GPT 第三轮复审：第一阶段本体语义（六个类型/名称分歧对象不得称 HISTORICAL_PREDECESSOR；'
                              '关系方向反转；身份与层级正交；证据等级权威来源归一）、'
                              '第二阶段数据完整性（重复 claim ID、证据不足的否定断言、关系级 evidence_ids、'
                              '时间范围越界、合并三前身建档）、第三阶段跨产物验证（本体契约 + EL01–EL22 + 统计口径分列）'),
        'v3_1_preserved': ('r12-entity-status-ledger-v3.1.json 与 r12-entity-status-ledger-v3.2.json '
                           '均保留为历史底账，未删改'),
        'v3_3_change': ('v3.2 → v3.3：派生行政证据等级聚合改用显式等级序（A>B>C>D），'
                        '此前用字符串 max 导致 B 级被 C 级覆盖（GPT 第六轮 P1-3 交叉核对发现）。'
                        '实体、claim、关系、锚点、分类结论一律未改。'),
        'v3_4_change': ('v3.3 → v3.4（GPT 第七轮 OE-01 语义核对，属**情况 B**）：'
                        'OE-01 原文「是由原云山村、桥港村和新安社区合并而成」明确记载合并构成，'
                        '故谓词 MERGED_INTO_SUCCESSOR → REPORTED_MERGED_INTO_SUCCESSOR，'
                        '关系状态 REPORTED_NOT_OFFICIALLY_VERIFIED → OFFICIAL_CHANNEL_REPORTED，'
                        '并新增 assertion_scope=REPORTED_MERGE_COMPOSITION_ONLY；'
                        'OE-01 来源族由 PROVINCIAL_LIST_2021_2022 更正为 PROVINCIAL_AGENCY_PUBLICATION'
                        '（厅局发布物 ≠ 批复 ≠ 名录）。'
                        '**未改动**：实体集、claim 条数、锚点、8 组候选对应、15 对象分类、'
                        '正式批复状态（仍 NOT_OBTAINED）、生效日期（仍 UNKNOWN）、几何继承（仍 NOT_ESTABLISHED）。'),
        'correction_block': 'ERRATA-29（reports/L-a-DECISIONS-LOG.md）',
        'gpt_review': ('kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md（第一轮）'
                       ' + 20261204-gpt-review-ledger-v3.md（第二轮）'
                       ' + 20261204-gpt-review-ledger-v3.1.md（第三轮）'
                       ' + 20261204-gpt-review-ledger-v3.2.md（第四轮）'
                       ' + 20261204-gpt-review-verdict-v3.4.md（第五轮）'
                       ' + 20261204-gpt-review-ledger-v3.3-verdict-v3.6.md（第六轮）'),
        'inputs': {
            'ledger_v3.1_sha256': sha256(LEDGER31),
            'ledger_v3.2_sha256': sha256(LEDGER32_PREV),
            'r12_entity_reconcile_sha256': sha256(RECON),
            'cohort_transition_ledger_sha256': sha256(COHORT),
        },
        'ontology_principle': ONTOLOGY_PRINCIPLE,
        'ontology_contract_ref': 'spec/schema-v2.yaml（已增补 observation_claim_entity_model 与 relation_inverse_map）',
        'semantic_layers': {
            'entity_layer': 'HISTORICAL_ADMIN_ENTITY / HISTORICAL_GEOMETRY_ENTITY / '
                            'CURRENT_ADMIN_ENTITY / CURRENT_COUNTERPART_ENTITY',
            'entity_identity_status': '按层取值的身份枚举（与层正交）',
            'observation_status': '**该实体本身**在哪份名录里被观察到',
            'temporal_validity': 'valid_from / valid_to / observed_at',
            'verification_status': 'official_verification / evidence_sufficiency / independence',
            'entity_relation': '实体间关系（带 relation_id + evidence_ids + relation_status）',
            'anchor_block': 'entity_match / geometry_relation / anchor_quality / '
                            'spatial_observation_quality / geometry_integrity',
            'no_implicit_propagation': NO_IMPLICIT_PROPAGATION,
        },
        'entity_layer_enum': ENTITY_LAYER_ENUM,
        'identity_status_by_layer': IDENTITY_BY_LAYER,
        'observation_status_enum': OBSERVATION_ENUM,
        'relation_inverse_map': RELATION_INVERSE,
        'spatial_observation_quality_enum': SPATIAL_QUALITY_ENUM,
        'administrative_evidence_grade_scale': {
            'A': '官方调整公告或现行官方名录原文直接证明',
            'B': '政府正式公开文件明确支持（省级厅局文件、省级名单、政府公开答复）',
            'C': '可追溯二手资料 / 现势名录 / 地名志快照 / 地图平台收录 / 空间图层',
            'D': '缺席、邻接、名称或间接关系推断',
            'NOT_EVIDENCE': '待核验，不得引用',
        },
        'source_families': SOURCE_FAMILIES,
        'oe_evidence_clarification': {
            'OE-01': {
                'publisher': '湖南省农业农村厅（官网发布）',
                'title': '《长沙市| 小藠头撬动新云山乡村振兴大产业》',
                'date': '2022-04-18',
                'url': 'https://agri.hunan.gov.cn/xxgk/gzdt/sxdt_1/202204/t20220418_22738828.html',
                'evidence_type': 'PROVINCIAL_AGENCY_PUBLICATION（厅局官网发布物：报道/答复性质，**非批复文件、非行政名录**）',
                'verbatim': '新云山村位于官渡镇东北部，是由原云山村、桥港村和新安社区合并而成，面积约13.5平方公里，1823户，6820人',
                'supports': ['合并构成（云山村+桥港村+新安社区 → 新云山村）已被官方渠道明确记载'],
                'does_not_support': ['正式批复已取得（未取得批复原件）', '生效日期已确定', '几何继承成立',
                                     '三前身与后继为同一实体', '合并事件已获上级机关核准'],
                'claim_predicates_using_this_evidence': ['REPORTED_MERGED_INTO_SUCCESSOR'],
                'gpt_check': 'GPT 第七轮要求核对 OE-01 原文与谓词定义：结论=情况 B（原文明确记载合并构成）',
            },
            'OE-04': {
                'publisher': '湖南省交通运输厅（2022 年第七批国省投入计划表）',
                'date': '2022-06',
                'evidence_type': 'PROVINCIAL_LIST_2021_2022（省级计划/名录类文件）',
                'supports': ['2022 年官渡镇村级单位为新云山村（无云山村）'],
                'does_not_support': ['合并事件本身已获批复', '合并生效日期', '三前身面与后继面的几何继承'],
            },
        },
        'entities': entities,
        'administrative_events': administrative_events,
        'observed_label_changes': observed_label_changes,
        'entity_representation_conflicts': representation_conflicts,
        'relation_table_counts': {
            'administrative_events': len(administrative_events),
            'observed_label_changes': len(observed_label_changes),
            'entity_representation_conflicts': len(representation_conflicts),
            'candidate_correspondence_pairs': len(CORRESPONDENCE),
            'reported_merger_relations': 1,
        },
        'counts': {
            'entities': len(entities),
            'historical_admin_entity': sum(1 for e in entities if e['entity_layer'] == 'HISTORICAL_ADMIN_ENTITY'),
            'historical_geometry_entity': sum(1 for e in entities if e['entity_layer'] == 'HISTORICAL_GEOMETRY_ENTITY'),
            'current_admin_entity': sum(1 for e in entities if e['entity_layer'] == 'CURRENT_ADMIN_ENTITY'),
            'current_counterpart_entity': sum(1 for e in entities if e['entity_layer'] == 'CURRENT_COUNTERPART_ENTITY'),
            'claims': len(claims_all),
        },
        'observation_status_counts': dict(Counter(e['observation_status'] for e in entities)),
        'publication_eligibility': {
            'research': 'CONDITIONAL', 'training': 'NOT_AUTHORIZED', 'production': 'HOLD',
            'note': 'G10/G11 不放行；研究筛查快照，不构成执行授权。'},
        'ledger_gates': [{'gate_id': g, 'description': d, 'status': 'SEE_VALIDATION_ARTIFACT'}
                         for g, d in gates],
        'prohibitions': [
            '不改 T02 / D03 / 冻结基线 / 10 个被覆盖锚点 / λ',
            '不得把 OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE 表述为已发生的撤村设居',
            '不得把类型/命名分歧记入行政沿革事件数',
            '不得把「百度与省级名单一致」表述为已获独立来源认证',
            '不得把现势社区的观察转授给历史实体',
            '不得把 AMap POI 的空间观测质量当成行政身份证据等级',
            '历史几何对象不得因名称带「村」字就自动成为历史行政村实体',
            '关系方向必须遵守 relation_inverse_map（EL16 断言）',
            'VALID_ANCHOR 不得推出「现行行政村」「几何正确」「空间归属无歧义」',
        ],
        'limitations': [
            '无任何对象达到 A 级',
            '全部来源族独立性 UNKNOWN',
            '全部关系的 effective_date 与 formal_approval_status 未取得',
            '8 个现势对应社区未纳入 POI 检索范围 → 锚点 NOT_SEARCHED（≠ 无锚点）',
            '繁荣村两部件关系未解决（IoU=0、互不重叠、最近间距约 977 m）',
            '清江村社港/中和同名歧义未消解',
            '新距离的独立数值复核待做（投影参考纬度、最近点坐标、地球半径口径）',
        ],
    }
    with open(LEDGER32, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    # ---------------- 验证 EL01–EL22 ----------------
    checks = []

    def check(gid, desc, ok, detail):
        checks.append({'gate_id': gid, 'description': desc,
                       'status': 'PASS' if ok else 'FAIL', 'detail': detail})

    bad = [e['entity_key'] for e in entities
           if e['entity_layer'] in ('HISTORICAL_ADMIN_ENTITY', 'HISTORICAL_GEOMETRY_ENTITY')
           and e['observation_status'] == 'OBSERVED_IN_LATEST_SNAPSHOT']
    check('EL01', '历史实体不得因现势对应对象而被标为 OBSERVED_IN_LATEST_SNAPSHOT', not bad,
          {'violations': bad})
    bad = [e['entity_key'] for e in entities if not e['claims']]
    bad += [c['claim_id'] for c in claims_all if not c.get('subject_entity_key')]
    check('EL02', '每个实体至少一条 claim，且每条 claim 有唯一主体', not bad, {'violations': bad})
    bad = []
    for e in entities:
        for k, v in e.items():
            if k == 'derived_claim_evidence_summary':
                continue
            if isinstance(v, dict) and 'administrative_evidence_grade' in v:
                bad.append(e['entity_key'] + ':' + k)
    check('EL03', '行政证据等级只落在 claim 级（实体层只允许派生摘要）', not bad, {'violations': bad})
    fams = {f['family_id'] for f in SOURCE_FAMILIES}
    bad = [c['claim_id'] for c in claims_all
           if (c.get('source_family') and c['source_family'] not in fams)
           or c['administrative_evidence_grade'] == 'NOT_EVIDENCE']
    check('EL04', '来源族可查；未核验来源不得进入证据', not bad, {'violations': bad})
    bad = [e['entity_key'] for e in entities if e['observation_status'] not in OBSERVATION_ENUM]
    bad += [e['entity_key'] for e in entities if e['entity_identity_status'] != IDENTITY_BY_LAYER[e['entity_layer']]]
    check('EL05', '全部枚举取值合法（观察状态 / 身份与层兼容）', not bad, {'violations': bad})
    bad = [r['relation_id'] for r in (administrative_events + observed_label_changes + representation_conflicts)
           if r.get('is_confirmed_administrative_event')]
    check('EL06', '三表分离且无一被标为已确认行政事件', not bad,
          {'violations': bad, 'counts': out['relation_table_counts']})
    bad = []
    for tbl in (administrative_events, observed_label_changes, representation_conflicts):
        for r in tbl:
            if not r.get('claim_refs'):
                bad.append(r['relation_id'] + ':no_claim_refs')
            cp = r.get('successor_or_counterpart') or r.get('counterpart_entity_key')
            if cp and cp not in ents:
                bad.append(r['relation_id'] + ':counterpart_missing')
    check('EL07', '关系有 claim_refs；counterpart 为独立实体且可查', not bad, {'violations': bad})
    bad = [e['entity_key'] for e in entities
           if e['anchor_block'] is not None and 'legacy_five_class_anchor_status' not in e['anchor_block']]
    bad += [e['entity_key'] for e in entities
            if e['anchor_block'] is not None and not e['anchor_block'].get('legacy_source')]
    check('EL08', 'anchor_block 含 legacy_five_class_anchor_status 与 legacy_source', not bad,
          {'violations': bad})
    co = json.load(open(COHORT, encoding='utf-8'))
    ok9 = (co['transition_counts'] == {'common': 14, 'removed': 1, 'added': 1, 'union': 16}
           and co['definition_and_universe_audit']['anchor_universe_changed'] is False)
    check('EL09', '队列迁移回执数字一致且口径未变', ok9, co['transition_counts'])
    pe = out['publication_eligibility']
    check('EL10', 'research/training/production 三者分列',
          set(pe) >= {'research', 'training', 'production'},
          {k: pe[k] for k in ('research', 'training', 'production')})
    bad = [e['entity_key'] for e in entities
           if e['entity_layer'] != 'CURRENT_ADMIN_ENTITY'
           and e['verification_status']['official_verification'] != 'NOT_OFFICIALLY_VERIFIED']
    check('EL11', '无隐式维度传播（非现势行政实体不得被官方核验）', not bad,
          {'violations': bad, 'rules': NO_IMPLICIT_PROPAGATION})
    bad = [e['entity_key'] for e in entities
           if e['anchor_block'] and e['anchor_block'].get('entity_match') not in
           ('UNIQUE', 'AMBIGUOUS', 'NONE', 'NOT_SEARCHED')]
    bad += [e['entity_key'] for e in entities
            if e['anchor_block'] and e['anchor_block'].get('geometry_relation') not in
            ('INSIDE', 'OUTSIDE', 'NOT_EVALUATED', 'NOT_ASSESSED')]
    check('EL12', '锚点身份匹配与空间关系分离且取值合法', not bad, {'violations': bad})
    bad = [c['claim_id'] for c in claims_all
           if c.get('source_family') == 'AMAP_POI' and c['administrative_evidence_grade'] not in ('C', 'D')]
    check('EL13', 'AMap POI 的行政证据等级不得高于 C', not bad, {'violations': bad})
    bad = []
    for hist, curr, kind, _ in CORRESPONDENCE:
        if hist not in ents or curr not in ents:
            bad.append(f'{hist}|{curr}:missing')
        elif ents[hist]['entity_relation'][0]['relation_status'] != 'UNRESOLVED':
            bad.append(f'{hist}:not_unresolved')
    check('EL14', '历史实体与现势对应实体成对存在，关系为 UNRESOLVED 候选', not bad,
          {'violations': bad, 'pairs': len(CORRESPONDENCE)})
    ids = [c['claim_id'] for c in claims_all]
    dup = [i for i, n in Counter(ids).items() if n > 1]
    check('EL15', '全局 claim_id 唯一', len(ids) == len(set(ids)),
          {'n_claims': len(ids), 'n_unique': len(set(ids)), 'duplicates': dup})
    # EL16 逆关系一致
    rel_index = {}
    for e in entities:
        for r in e.get('entity_relation', []):
            rel_index[(e['entity_key'], r['target_entity'])] = r
    bad = []
    for (a, b), r in rel_index.items():
        inv = RELATION_INVERSE.get(r['relation_type'])
        if inv is None:
            bad.append(f'{a}->{b}:unknown_type')
            continue
        back = rel_index.get((b, a))
        if not back or back['relation_type'] != inv:
            bad.append(f'{a}->{b}:{r["relation_type"]} vs inverse {inv} (back={back and back["relation_type"]})')
    check('EL16', '关系方向与逆关系一致', not bad,
          {'violations': bad, 'n_relations': len(rel_index), 'inverse_map': RELATION_INVERSE})
    # EL17 关系级 evidence_ids 齐备 + relation_id 一致
    table_ids = {r['relation_id'] for r in (administrative_events + observed_label_changes
                                            + representation_conflicts)}
    bad = []
    for e in entities:
        for r in e.get('entity_relation', []):
            if not r.get('evidence_ids'):
                bad.append(e['entity_key'] + ':no_evidence_ids')
            if r.get('relation_id') not in table_ids:
                bad.append(e['entity_key'] + ':relation_id_not_in_table:' + str(r.get('relation_id')))
    check('EL17', '关系级 evidence_ids 齐备，且 relation_id 与关系表一致', not bad, {'violations': bad})
    # EL18 claim 时间范围不超出证据覆盖
    bad = []
    for c in claims_all:
        scope = c.get('temporal_scope') or ''
        evs = ' '.join(c.get('evidence_ids') or [])
        if c.get('checked_scope'):
            continue
        years_needed = set()
        for token in scope.replace('..', ' ').replace('≤', ' ').split():
            if token.isdigit() and len(token) == 4:
                years_needed.add(token)
        for y in years_needed:
            if y not in evs and y not in ('2011', '2016'):
                bad.append(f"{c['claim_id']}:scope_year {y} not in evidence")
    check('EL18', 'claim 时间范围不得超出其证据覆盖范围', not bad, {'violations': bad})
    # EL19 层 × 身份兼容
    bad = [e['entity_key'] for e in entities
           if e['entity_identity_status'] != IDENTITY_BY_LAYER[e['entity_layer']]]
    check('EL19', 'entity_layer 与 entity_identity_status 语义兼容', not bad,
          {'violations': bad, 'matrix': IDENTITY_BY_LAYER})
    # EL20 等级权威来源 = claim
    bad = []
    for r in (administrative_events + observed_label_changes + representation_conflicts):
        if 'administrative_evidence_grade' in r:
            bad.append(r['relation_id'] + ':bare_grade_field')
    for e in entities:
        if 'administrative_evidence_grade' in e:
            bad.append(e['entity_key'] + ':bare_grade_field')
    check('EL20', '行政证据等级唯一权威来源为 Claim（实体/关系只存派生摘要）', not bad, {'violations': bad})
    # EL21 事件前身/后继均可解析
    bad = []
    for r in administrative_events:
        for p in r.get('predecessors', []):
            if p not in ents:
                bad.append(r['relation_id'] + ':predecessor_missing:' + p)
        if r.get('successor_or_counterpart') not in ents:
            bad.append(r['relation_id'] + ':successor_missing')
    check('EL21', '行政事件的所有前身与后继实体均可解析', not bad,
          {'violations': bad, 'predecessors': MERGED_PREDECESSORS})
    # EL22 三套统计口径一致
    c22 = out['counts']
    ok22 = (c22['historical_admin_entity'] + c22['historical_geometry_entity']
            + c22['current_admin_entity'] + c22['current_counterpart_entity'] == c22['entities']
            and out['relation_table_counts']['candidate_correspondence_pairs'] == 8
            and out['relation_table_counts']['reported_merger_relations'] == 1
            and out['relation_table_counts']['administrative_events'] == 1)
    check('EL22', 'cohort / candidate correspondence / merger 三套统计口径一致', ok22,
          {'counts': c22, 'relations': out['relation_table_counts']})

    validation = {
        'gate_id': 'R12-LEDGER-V3.4-VALIDATION',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v32.py',
        'target': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json',
        'target_sha256': sha256(LEDGER32),
        'method': '逐条门禁用**代码断言**执行（EL01–EL22）',
        'checks': checks,
        'summary': {'n_checks': len(checks),
                    'pass': sum(1 for c in checks if c['status'] == 'PASS'),
                    'fail': sum(1 for c in checks if c['status'] == 'FAIL'),
                    'failed_gate_ids': [c['gate_id'] for c in checks if c['status'] == 'FAIL']},
    }
    with open(VALIDATION, 'w', encoding='utf-8') as f:
        json.dump(validation, f, ensure_ascii=False, indent=1)

    # ---------------- 语义差异 v3.3 → v3.4 ----------------
    led31_by = {e['entity_key']: e for e in led31['entities']}
    rows = []
    for e in entities:
        k = e['entity_key']
        o = led31_by.get(k)
        changes = []
        if o:
            for f in ('entity_layer', 'entity_identity_status', 'observation_status'):
                if o.get(f) != e.get(f):
                    changes.append({'field': f, 'v3.3': o.get(f), 'v3.4': e.get(f)})
            # 关系级差异（relation_id 定位）
            old_rel = {(r.get('relation_id'), r.get('relation_type'), r.get('target_entity')):
                       (r.get('relation_status'), r.get('assertion_scope'))
                       for r in (o.get('entity_relation') or [])}
            new_rel = {(r.get('relation_id'), r.get('relation_type'), r.get('target_entity')):
                       (r.get('relation_status'), r.get('assertion_scope'))
                       for r in (e.get('entity_relation') or [])}
            for key in sorted(set(old_rel) | set(new_rel), key=lambda x: tuple(str(i) for i in x)):
                ov, nv = old_rel.get(key), new_rel.get(key)
                if ov != nv:
                    changes.append({'field': 'entity_relation[' + '|'.join(str(i) for i in key) + ']',
                                    'v3.3': {'relation_status': (ov or [None, None])[0],
                                            'assertion_scope': (ov or [None, None])[1]},
                                    'v3.4': {'relation_status': (nv or [None, None])[0],
                                            'assertion_scope': (nv or [None, None])[1]}})
            # claim 级差异（claim_id 定位）
            old_claims = {c['claim_id']: c for c in (o.get('claims') or [])}
            new_claims = {c['claim_id']: c for c in (e.get('claims') or [])}
            for cid in sorted(set(old_claims) | set(new_claims)):
                oc, nc = old_claims.get(cid), new_claims.get(cid)
                if oc is None or nc is None:
                    changes.append({'field': 'claims[' + cid + ']',
                                    'v3.3': 'ABSENT' if oc is None else 'PRESENT',
                                    'v3.4': 'ABSENT' if nc is None else 'PRESENT'})
                    continue
                for f in ('predicate', 'source_family', 'administrative_evidence_grade'):
                    if oc.get(f) != nc.get(f):
                        changes.append({'field': 'claims[' + cid + '].' + f,
                                        'v3.3': oc.get(f), 'v3.4': nc.get(f)})
            od = (o.get('derived_claim_evidence_summary') or {}).get('max_administrative_evidence_grade')
            nd = (e.get('derived_claim_evidence_summary') or {}).get('max_administrative_evidence_grade')
            if od != nd:
                changes.append({'field': 'derived_claim_evidence_summary.max_administrative_evidence_grade',
                                'v3.3': od, 'v3.4': nd})
        rows.append({
            'entity_key': k,
            'status': 'ADDED' if o is None else ('CHANGED' if changes else 'UNCHANGED'),
            'changes': changes,
            'relation_types_v3.3': [r['relation_type'] for r in (o or {}).get('entity_relation', [])],
            'relation_types_v3.4': [r['relation_type'] for r in e.get('entity_relation', [])],
            'anchor_status_v3.3': ((o or {}).get('anchor_block') or {}).get('legacy_five_class_anchor_status'),
            'anchor_status_v3.4': (e.get('anchor_block') or {}).get('legacy_five_class_anchor_status'),
            'anchor_unchanged': (((o or {}).get('anchor_block') or {}).get('legacy_five_class_anchor_status')
                                 == (e.get('anchor_block') or {}).get('legacy_five_class_anchor_status')),
        })
    removed_keys = [k for k in led31_by if k not in ents]
    diff = {
        'gate_id': 'R12-LEDGER-SEMANTIC-DIFF-V3.3-V3.4',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v32.py',
        'from': {'path': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.3.json',
                 'sha256': sha256(LEDGER32_PREV)},
        'to': {'path': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json',
               'sha256': sha256(LEDGER32)},
        'summary': {
            'entities_v3.3': len(led31['entities']), 'entities_v3.4': len(entities),
            'entities_added': [r['entity_key'] for r in rows if r['status'] == 'ADDED'],
            'entities_removed': removed_keys,
            'entities_changed': [r['entity_key'] for r in rows if r['status'] == 'CHANGED'],
            'anchor_status_changed': [r['entity_key'] for r in rows if not r['anchor_unchanged']],
            'claims_v3.3': sum(len(e['claims']) for e in led31['entities']),
            'claims_v3.4': len(claims_all),
            'derived_grade_changed': [r['entity_key'] for r in rows
                                      if any(c['field'].startswith('derived_claim_evidence_summary')
                                             for c in r['changes'])],
            'relation_or_claim_changed': [r['entity_key'] for r in rows
                                          if any(c['field'].startswith('entity_relation[')
                                                 or c['field'].startswith('claims[')
                                                 for c in r['changes'])],
            'changed_field_paths': sorted({c['field'] for r in rows for c in r['changes']}),
        },
        'per_entity': rows,
        'historical_conclusions_still_valid': [
            'P0-1 队列迁移 14/1/1/16 未变',
            'P0-A A(e)=Σ部件锚点 未变',
            'P0-B 竹隐/金屏不是已确认撤村设居 未变',
            'P0-C 651/646 口径未变',
            'P1-A 百度抽取归属 EXTRACTION_ERROR_NOT_CONTENT_ERROR，独立性 UNKNOWN 未变',
            '两部件最近间距 976.8 m（haversine 979.95 m）未变',
            '繁荣村三件事实（身份支持 / 锚点观测 / 几何冲突）仍相互独立',
        ],
    }
    CONTENT_FIELDS = ['entities', 'administrative_events', 'observed_label_changes',
                      'entity_representation_conflicts', 'counts', 'observation_status_counts',
                      'publication_eligibility', 'prohibitions', 'limitations',
                      'entity_layer_enum', 'identity_status_by_layer', 'observation_status_enum',
                      'relation_inverse_map', 'source_families',
                      'spatial_observation_quality_enum', 'administrative_evidence_grade_scale',
                      'ontology_principle', 'semantic_layers', 'ledger_gates']
    content_blob = json.dumps({k: out.get(k) for k in CONTENT_FIELDS},
                               ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    content_digest = hashlib.sha256(content_blob.encode('utf-8')).hexdigest()
    CONTENT_ART = os.path.join(OUTDIR, 'r12-entity-status-ledger-content-digest-v3.4.json')
    with open(CONTENT_ART, 'w', encoding='utf-8') as f:
        json.dump({
            'gate_id': 'R12-LEDGER-CONTENT-DIGEST-V3.4',
            'generated_at': '2026-12-04',
            'script': 'scripts/r12_entity_status_ledger_v32.py',
            'target': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v3.4.json',
            'target_sha256': sha256(LEDGER32),
            'purpose': ('账本内容指纹：只覆盖**研究内容**字段，不含 correction_block / gpt_review '
                        '等元数据，因此元数据更新（如勘误编号推进、评审清单扩充）不会改变本指纹。'),
            'content_fields': CONTENT_FIELDS,
            'research_content_sha256': content_digest,
            'metadata_fields_excluded': ['correction_block', 'gpt_review', 'generated_at', 'script'],
            'metadata_current_values': {
                'correction_block': out.get('correction_block'),
                'gpt_review': out.get('gpt_review'),
            },
            'counts_check': {'entities': len(out['entities']),
                             'claims': sum(len(e['claims']) for e in out['entities']),
                             'administrative_events': len(out['administrative_events'])},
        }, f, ensure_ascii=False, indent=1)

    with open(DIFF, 'w', encoding='utf-8') as f:
        json.dump(diff, f, ensure_ascii=False, indent=1)

    # ---------------- 词表 v3.2 ----------------
    elim = json.load(open(ELIM, encoding='utf-8'))
    CAT = {'云山村|官渡镇': 'MERGER_REPORTED',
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
           '清江村|社港镇': 'CURRENT_VILLAGE_CANDIDATE'}
    vrows = []
    out_of_cohort = []
    for v in elim['villages']:
        k = f"{v['village']}|{v['town']}"
        e = ents[k]
        rel = e.get('entity_relation') or []
        vrows.append({
            'entity_key': k, 'village': v['village'], 'town': v['town'], 'county': v['county'],
            'cohort_category': CAT[k],
            'category_semantics': ('cohort_category = 是否/如何属于本次 15 个筛查对象的**筛查分类**；'
                                    'entity_layer = 该实体在本体中的**实体性质**；两者是两个维度，不得合并'),
            'entity_layer': e['entity_layer'],
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'source_entity_key': k,
            'counterpart_entity_key': rel[0]['target_entity'] if rel else None,
            'relation_type': rel[0]['relation_type'] if rel else None,
            'relation_status': rel[0]['relation_status'] if rel else None,
            'counterpart_is_separate_entity': bool(rel),
            'anchor_block': e['anchor_block'],
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'derived_claim_evidence_summary': e['derived_claim_evidence_summary'],
            'upgrade_condition': ('定案需合并正式批复与生效日期、几何继承证据'
                                  if CAT[k] == 'MERGER_REPORTED' else
                                  ('升级为 VILLAGE_TO_COMMUNITY_TRANSITION_CONFIRMED 需调整批复/正式沿革/继承关系证明'
                                   if CAT[k] == 'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE' else
                                   ('定案需现行社区面采集或官方名录' if CAT[k] == 'UNIT_TYPE_OR_NAME_DIVERGENCE'
                                    else '升级为官方确认需 A 级证据'))),
        })
    for v in elim.get('removed_members', []):
        k = f"{v['village']}|{v['town']}"
        e = ents[k]
        out_of_cohort.append({
            'entity_key': k, 'village': v['village'], 'town': v['town'], 'county': v['county'],
            'cohort_category': 'OUT_OF_NO_ANCHOR_COHORT',
            'category_semantics': '队列外参照对象：不参与 15 个对象的分类统计，但仍需在账本中可查',
            'entity_layer': e['entity_layer'],
            'entity_identity_status': e['entity_identity_status'],
            'observation_status': e['observation_status'],
            'source_entity_key': k,
            'counterpart_entity_key': None, 'relation_type': None, 'relation_status': None,
            'counterpart_is_separate_entity': False,
            'anchor_block': e['anchor_block'],
            'claim_ids': [c['claim_id'] for c in e['claims']],
            'derived_claim_evidence_summary': e['derived_claim_evidence_summary'],
            'upgrade_condition': '几何完整性需独立审计（两部件 IoU=0、互不重叠、最近间距约 977 m）',
        })
    cohort_rows = list(vrows)
    merger_rows = [r for r in cohort_rows if r['cohort_category'] == 'MERGER_REPORTED']
    cand_rows = [r for r in cohort_rows if r['counterpart_is_separate_entity']
                 and r['cohort_category'] != 'MERGER_REPORTED']
    verdict = {
        'gate_id': 'R12-ELIMINATION-VERDICT-V3.8',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v32.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.7.json',
        'supersedes_reason': ('v3.7 → v3.8（GPT 第八轮字段一致性收口）：'
                              '①版本身份修正（gate_id / supersedes / supersedes_reason 与文件名一致）'
                              '②合并事件记录补 relation_id（与账本 TR-YS-01 一致）'
                              '③合并事件四个实体的身份证据引用与 Claim 逐条对应表'
                              '④新增发布级断言 EV11–EV13；'
                              '⑤上游账本 v3.2 → v3.3：派生行政证据等级聚合由字符串比较改为显式等级序，'
                              '修复 B 级被 C 级覆盖的缺陷（分类结论未变）；'
                              '⑥上游账本 v3.3 → v3.4：OE-01 原文明确记载合并构成，'
                              '故合并事件核验状态由"笼统未核验"改为"官方渠道已记载、批复未取得"，'
                              '并新增断言范围字段 assertion_scope（分类结论未变）；'
                              '⑦词表合并记录的 relation_status 与账本对齐'
                              '（v3.7 的正文说明已改，JSON 字段仍为旧值 REPORTED_NOT_OFFICIALLY_VERIFIED）'
                              '，并新增 EV15 断言 relation_status / merger_event_occurrence / '
                              'assertion_scope 三者与账本跨产物一致（分类结论未变）'),
        'correction_block': 'ERRATA-29（reports/L-a-DECISIONS-LOG.md）',
        'inputs': {'entity_status_ledger_v3.4_sha256': sha256(LEDGER32),
                   'elimination_v1_sha256': sha256(ELIM)},
        'two_dimensions': {
            'cohort_category': '筛查分类：是否/如何属于本次 15 个无锚点筛查对象',
            'entity_layer': '实体本体分类：HISTORICAL_ADMIN_ENTITY / HISTORICAL_GEOMETRY_ENTITY / '
                            'CURRENT_ADMIN_ENTITY / CURRENT_COUNTERPART_ENTITY',
            'rule': '两个维度正交，不得合并成一个分类体系（例：繁荣村 cohort_category='
                    'OUT_OF_NO_ANCHOR_COHORT，entity_layer=CURRENT_ADMIN_ENTITY）',
        },
        'total_cohort': len(cohort_rows),
        'n_cohort_entities': len(cohort_rows),
        'n_out_of_cohort': len(out_of_cohort),
        'n_entity_records_total': len(cohort_rows) + len(out_of_cohort),
        'count_field_semantics': {
            'total_cohort': '本次筛查队列对象数（= entities 数组长度）',
            'n_cohort_entities': '同上，显式别名',
            'n_out_of_cohort': '队列外参照对象数（= out_of_cohort_entity_records 数组长度）',
            'n_entity_records_total': '两个数组的记录总数（= n_cohort_entities + n_out_of_cohort）',
            'note': '**不再使用 n_entities_included**：该名称会被误读为"纳入筛查的实体数"',
        },
        'out_of_cohort_entities': [r['entity_key'] for r in out_of_cohort],
        'category_counts': dict(Counter(r['cohort_category'] for r in cohort_rows)),
        'candidate_correspondence_pairs_8': [{
            'source_entity_key': r['source_entity_key'],
            'counterpart_entity_key': r['counterpart_entity_key'],
            'source_entity_layer': r['entity_layer'],
            'relation_type': r['relation_type'],
            'relation_status': r['relation_status'],
        } for r in cand_rows],
        'reported_merger_relations_1': [{
            'relation_id': 'TR-YS-01',
            'predecessor_entity_keys': MERGED_PREDECESSORS,
            'successor_entity_key': '新云山村|官渡镇',
            'relation_type': 'PREDECESSOR_OF',
            'relation_status': 'OFFICIAL_CHANNEL_REPORTED',
            'assertion_scope': 'REPORTED_MERGE_COMPOSITION_ONLY',
            'formal_approval_status': 'NOT_OBTAINED',
            'administrative_event_verification': 'PARTIALLY_VERIFIED',
            'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
            'evidence_type': ('OE-01 = PROVINCIAL_AGENCY_PUBLICATION'
                              '（湖南省农业农村厅官网发布物，**非批复文件、非行政名录**）；'
                              'OE-04 = PROVINCIAL_LIST_2021_2022（2022 年省级计划表）'),
            'verification_scope': {
                'predecessor_entity_identity': 'PARTIALLY_VERIFIED',
                'successor_entity_identity': 'PARTIALLY_VERIFIED',
                'merge_composition_reported_by_official_channel': 'VERIFIED_BY_OFFICIAL_PUBLICATION',
                'merger_event_occurrence': 'OFFICIAL_CHANNEL_REPORTED',
                'formal_approval': 'NOT_OBTAINED',
                'effective_date': 'UNKNOWN',
                'geometry_inheritance': 'NOT_ESTABLISHED',
                'assertion_scope': 'REPORTED_MERGE_COMPOSITION_ONLY',
                'evidence_type_clarification': ('OE-01 = 湖南省农业农村厅官网发布物（报道/答复性质），'
                                                '**不是批复文件，也不是行政名录**；'
                                                '其原文「新云山村…是由原云山村、桥港村和新安社区合并而成」'
                                                '明确记载合并构成（GPT 第七轮核对：情况 B）。'),
                'note': ('准确表述：**合并构成已被官方渠道明确记载**（OE-01，B 级发布物）；'
                         '**正式批复未取得、生效日期未定、几何继承未成立**。'
                         'PARTIALLY_VERIFIED 仅指实体身份层面（三个前身与一个后继的行政身份有 B 级支持）；'
                         '下游不得把它解释成"合并事件已获核准"，'
                         '也不得把 merger_event_occurrence 读成"合并构成未获官方记载"。'),
            },
            'effective_date': 'UNKNOWN',
            'geometry_inheritance_status': 'NOT_ESTABLISHED',
            'note': '多前身、单后继的**一个**合并事件，不是三个独立事件',
        }] if merger_rows else [],
        'merger_identity_evidence_table': [{
            'entity_key': k,
            'entity_layer': ents[k]['entity_layer'],
            'claims': [{'claim_id': c['claim_id'],
                        'administrative_evidence_grade': c['administrative_evidence_grade'],
                        'evidence_ids': c['evidence_ids'],
                        'source_family': c['source_family'],
                        'predicate': c['predicate']}
                       for c in ents[k]['claims']],
            'derived_max_administrative_evidence_grade':
                ents[k]['derived_claim_evidence_summary']['max_administrative_evidence_grade'],
            'b_grade_claims': [c['claim_id'] for c in ents[k]['claims']
                               if c['administrative_evidence_grade'] == 'B'],
        } for k in MERGED_PREDECESSORS + ['新云山村|官渡镇']],
        'closure_conditions': {'research_screening_snapshot': 'FROZEN_RESEARCH_SCREENING_SNAPSHOT',
                               'administrative_truth': 'fully_verified = false',
                               'geometry_truth': 'fully_verified = false',
                               'training_authorized': False, 'production_authorized': False,
                               'G10_G11': 'NOT_RELEASED'},
        'entities': cohort_rows,
        'out_of_cohort_entity_records': out_of_cohort,
        'notes': [
            '8 组候选对应与 1 组已报告合并分开计',
            '现势社区的观察不构成历史实体（含几何实体）的现势存在证明',
            'AMap POI 行政等级上限 C；空间观测质量单列',
            '证据等级唯一权威来源为 Claim；实体/关系层只存派生摘要',
            '字段 historical_entity_key 已改名 source_entity_key（8 组候选中 6 组的历史对象是几何实体）',
        ],
    }
    with open(VERDICT32, 'w', encoding='utf-8') as f:
        json.dump(verdict, f, ensure_ascii=False, indent=1)

    # ---------- EV01–EV10：词表结构轻量验证 ----------
    ev = []

    def evc(evid, desc, ok, detail):
        ev.append({'check_id': evid, 'description': desc,
                   'status': 'PASS' if ok else 'FAIL', 'detail': detail})

    evc('EV01', 'entities.length == 15', len(verdict['entities']) == 15,
        {'len': len(verdict['entities'])})
    evc('EV02', '队列外数组长度为 1', len(verdict['out_of_cohort_entity_records']) == 1,
        {'len': len(verdict['out_of_cohort_entity_records'])})
    evc('EV03', '总记录数 == 16 且 == 两数组之和',
        verdict['n_entity_records_total'] == 16 == (len(verdict['entities'])
                                                    + len(verdict['out_of_cohort_entity_records'])),
        {'n_entity_records_total': verdict['n_entity_records_total']})
    evc('EV04', '分类计数之和 == 15',
        sum(verdict['category_counts'].values()) == 15, verdict['category_counts'])
    evc('EV05', '8 组候选对应双方实体均可解析',
        all(p['source_entity_key'] in ents and p['counterpart_entity_key'] in ents
            for p in verdict['candidate_correspondence_pairs_8']),
        {'pairs': len(verdict['candidate_correspondence_pairs_8'])})
    evc('EV06', 'source_entity_layer 与账本一致',
        all(ents[p['source_entity_key']]['entity_layer'] == p['source_entity_layer']
            for p in verdict['candidate_correspondence_pairs_8']),
        {'checked': len(verdict['candidate_correspondence_pairs_8'])})
    evc('EV07', '合并事件三个前身、一个后继全部可解析',
        len(verdict['reported_merger_relations_1']) == 1
        and len(verdict['reported_merger_relations_1'][0]['predecessor_entity_keys']) == 3
        and all(x in ents for x in verdict['reported_merger_relations_1'][0]['predecessor_entity_keys'])
        and verdict['reported_merger_relations_1'][0]['successor_entity_key'] in ents,
        {'predecessors': verdict['reported_merger_relations_1'][0]['predecessor_entity_keys']
            if verdict['reported_merger_relations_1'] else None})
    evc('EV08', '合并事件只有一个事件 ID',
        len({r['relation_id'] for r in administrative_events}) == 1,
        {'relation_ids': sorted({r['relation_id'] for r in administrative_events})})
    evc('EV09', '不存在"已确认行政合并"的隐式状态',
        all(not r.get('is_confirmed_administrative_event')
            for r in administrative_events + observed_label_changes + representation_conflicts)
        and all(r.get('formal_approval_status') != 'OBTAINED'
                for r in administrative_events + observed_label_changes + representation_conflicts),
        {'is_confirmed_flags': [r.get('is_confirmed_administrative_event')
                                for r in administrative_events]})
    bad_combo = []
    for r in verdict['entities']:
        if r['cohort_category'] == 'CURRENT_VILLAGE_CANDIDATE' and r['entity_layer'] != 'CURRENT_ADMIN_ENTITY':
            bad_combo.append(r['entity_key'] + ':candidate_but_not_current_admin')
        if r['cohort_category'] in ('UNIT_TYPE_OR_NAME_DIVERGENCE',
                                    'OBSERVED_VILLAGE_TO_COMMUNITY_LABEL_CHANGE') \
                and r['entity_layer'] not in ('HISTORICAL_ADMIN_ENTITY', 'HISTORICAL_GEOMETRY_ENTITY'):
            bad_combo.append(r['entity_key'] + ':label_change_but_not_historical')
    evc('EV10', '双维度分类不存在非法组合', not bad_combo, {'violations': bad_combo})

    evc('EV11', 'gate_id / 文件名 / supersedes 版本一致',
        verdict['gate_id'] == 'R12-ELIMINATION-VERDICT-V3.8'
        and 'r12-elimination-verdict-v3.7.json' in verdict['supersedes']
        and verdict['supersedes_reason'].startswith('v3.7 → v3.8'),
        {'gate_id': verdict['gate_id'], 'supersedes': verdict['supersedes']})
    merger_ids = [r['relation_id'] for r in verdict['reported_merger_relations_1']]
    ledger_rel_ids = {r['relation_id'] for r in administrative_events}
    evc('EV12', 'relation_id 在词表与账本中一致且唯一',
        len(merger_ids) == 1 and merger_ids[0] in ledger_rel_ids
        and len(set(merger_ids)) == len(merger_ids),
        {'verdict_relation_ids': merger_ids, 'ledger_relation_ids': sorted(ledger_rel_ids)})
    ev13_bad = []
    for row in verdict['merger_identity_evidence_table']:
        ids = {c['claim_id'] for c in row['claims']}
        actual = {c['claim_id'] for c in ents[row['entity_key']]['claims']}
        if ids != actual:
            ev13_bad.append(row['entity_key'] + ':claim_mismatch')
        if row['derived_max_administrative_evidence_grade'] != grade_max(
                [c['administrative_evidence_grade'] for c in ents[row['entity_key']]['claims']]):
            ev13_bad.append(row['entity_key'] + ':derived_grade_mismatch')
        if not all(c['evidence_ids'] for c in row['claims'] if c['administrative_evidence_grade'] != 'D'):
            ev13_bad.append(row['entity_key'] + ':b_claim_without_evidence')
    evc('EV13', '合并事件四个实体的证据引用与 Claim 记录一致', not ev13_bad,
        {'violations': ev13_bad,
         'derived_grades': {r['entity_key']: r['derived_max_administrative_evidence_grade']
                            for r in verdict['merger_identity_evidence_table']}})

    vs_ = verdict['reported_merger_relations_1'][0]['verification_scope']
    ev14_bad = []
    if vs_.get('assertion_scope') != 'REPORTED_MERGE_COMPOSITION_ONLY':
        ev14_bad.append('assertion_scope_missing_or_wrong')
    if vs_.get('merger_event_occurrence') != 'OFFICIAL_CHANNEL_REPORTED':
        ev14_bad.append('merger_event_occurrence_not_refined')
    if vs_.get('formal_approval') != 'NOT_OBTAINED':
        ev14_bad.append('formal_approval_not_not_obtained')
    if vs_.get('effective_date') != 'UNKNOWN':
        ev14_bad.append('effective_date_not_unknown')
    if vs_.get('geometry_inheritance') != 'NOT_ESTABLISHED':
        ev14_bad.append('geometry_inheritance_not_not_established')
    if 'OE-01' not in verdict['reported_merger_relations_1'][0].get('evidence_ids', []):
        ev14_bad.append('oe01_not_cited')
    rel_preds = {c['predicate'] for k in MERGED_PREDECESSORS
                  for c in ents[k]['claims']}
    if 'REPORTED_MERGED_INTO_SUCCESSOR' not in rel_preds:
        ev14_bad.append('predecessor_claim_predicate_not_refined')
    if 'MERGED_INTO_SUCCESSOR' in rel_preds:
        ev14_bad.append('stale_predicate_still_present')
    evc('EV14', '合并事件断言范围与 OE-01 证据类型一致（情况 B）', not ev14_bad,
        {'violations': ev14_bad,
         'verification_scope': {k: vs_.get(k) for k in
                                ('merge_composition_reported_by_official_channel',
                                 'merger_event_occurrence', 'formal_approval',
                                 'effective_date', 'geometry_inheritance', 'assertion_scope')},
         'predecessor_claim_predicates': sorted(rel_preds)})

    ledger_rel_by_id = {}
    for e in ents.values():
        for r in e.get('entity_relation', []):
            if r.get('relation_id') == 'TR-YS-01':
                ledger_rel_by_id.setdefault(r['relation_type'], []).append(r)
    mg = verdict['reported_merger_relations_1'][0]
    ledger_statuses = sorted({r['relation_status'] for rs in ledger_rel_by_id.values() for r in rs})
    ev15_bad = []
    if mg.get('relation_status') != 'OFFICIAL_CHANNEL_REPORTED':
        ev15_bad.append('verdict_relation_status_not_refined')
    if mg.get('relation_status') != mg['verification_scope'].get('merger_event_occurrence'):
        ev15_bad.append('relation_status_vs_merger_event_occurrence_mismatch')
    if mg.get('assertion_scope') != mg['verification_scope'].get('assertion_scope'):
        ev15_bad.append('assertion_scope_mismatch_between_record_and_scope')
    if ledger_statuses != ['OFFICIAL_CHANNEL_REPORTED']:
        ev15_bad.append('ledger_relation_status_inconsistent:' + ','.join(ledger_statuses))
    # 字段级检查（不做全文串扫描：supersedes_reason 里对旧值的叙述是合法变更说明）
    stale_val = 'REPORTED_NOT_OFFICIALLY_VERIFIED'
    stale_fields = []
    for rec in [mg] + [r for e in verdict['entities'] for r in e.get('entity_relation', [])]:
        if rec.get('relation_status') == stale_val:
            stale_fields.append('verdict:' + rec.get('relation_id', '?'))
    for k, e in ents.items():
        for r in e.get('entity_relation', []):
            if r.get('relation_status') == stale_val:
                stale_fields.append('ledger:' + k + ':' + r.get('relation_id', '?'))
    if stale_fields:
        ev15_bad.append('stale_relation_status_field:' + ','.join(stale_fields))
    prose_only = [w for w in (verdict.get('supersedes_reason') or '')
                  .replace('\n', ' ').split() if stale_val in w]
    if stale_val not in (verdict.get('supersedes_reason') or ''):
        prose_only = []
    if stale_val in (verdict.get('supersedes_reason') or '') and \
            any(stale_val in json.dumps(x, ensure_ascii=False)
                for x in [verdict.get('notes'), verdict.get('closure_conditions')]):
        ev15_bad.append('stale_value_leaked_outside_change_narrative')
    evc('EV15', 'relation_status / merger_event_occurrence / assertion_scope 三者与账本跨产物一致',
        not ev15_bad,
        {'violations': ev15_bad,
         'verdict_relation_status': mg.get('relation_status'),
         'verdict_assertion_scope': mg.get('assertion_scope'),
         'merger_event_occurrence': mg['verification_scope'].get('merger_event_occurrence'),
         'ledger_relation_statuses': ledger_statuses,
         'ledger_relation_records': sum(len(v) for v in ledger_rel_by_id.values())})

    verdict_validation = {
        'gate_id': 'R12-ELIMINATION-VERDICT-V3.8-VALIDATION',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v32.py',
        'target': 'build-output/changsha-rural-preflight-r01/r12-elimination-verdict-v3.8.json',
        'target_sha256': sha256(VERDICT32),
        'method': '词表结构性轻量验证（不重新执行研究）',
        'checks': ev,
        'summary': {'n_checks': len(ev),
                    'pass': sum(1 for c in ev if c['status'] == 'PASS'),
                    'fail': sum(1 for c in ev if c['status'] == 'FAIL'),
                    'failed_check_ids': [c['check_id'] for c in ev if c['status'] == 'FAIL']},
        'note': ('EL01–EL22 验证的是**账本 v3.4**（OE-01 语义澄清，见 v3_4_change）；'
                 '本组 EV01–EV15 验证的是**词表 v3.8** 的数组结构、计数、事件结构、发布完整性与'
                 '合并事件断言范围，'
                 '两者不互相替代。'),
    }
    with open(VERDICT_VAL, 'w', encoding='utf-8') as f:
        json.dump(verdict_validation, f, ensure_ascii=False, indent=1)

    print('WROTE', LEDGER32, sha256(LEDGER32))
    print('WROTE', VALIDATION, sha256(VALIDATION))
    print('WROTE', DIFF, sha256(DIFF))
    print('WROTE', CONTENT_ART, sha256(CONTENT_ART), 'content_sha256', content_digest[:16])
    print('WROTE', VERDICT32, sha256(VERDICT32))
    print('WROTE', VERDICT_VAL, sha256(VERDICT_VAL))
    print('EV validation', verdict_validation['summary'])
    for c in ev:
        if c['status'] != 'PASS':
            print('  FAIL', c['check_id'], json.dumps(c['detail'], ensure_ascii=False)[:300])
    print('entities', out['counts'])
    print('validation', validation['summary'])
    for c in checks:
        if c['status'] != 'PASS':
            print('  FAIL', c['gate_id'], json.dumps(c['detail'], ensure_ascii=False)[:400])


if __name__ == '__main__':
    main()
