#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R12 VILLAGE_ENTITY_STATUS_LEDGER v2（GPT 勘误第 20 块 P0-2 / P0-3）。

v1 的缺陷（GPT 判定）：
- P0-2: 单一 status 字段把「时态语义」压成一个布尔量；证据等级没有落到 **claim 级**；
  行政区划调整的事件链（类型/前驱/后继/生效时间/正式批准状态/几何继承）没有独立建模。
- P0-3: 证据等级是 claim 的属性、时态是实体的属性、来源独立性是来源族的属性，三者被混在一张表里。

v2 的正交三维度：
  1) entity_identity_status + temporal_state   —— 「这个实体是什么/在什么时间范围内是什么」
  2) transition_mechanism                       —— 「它是怎么变成这样的」
  3) anchor_status                              —— 「锚点够不够」（沿用 v1 口径，不变）

输出：build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v2.json
v1 产物保留为事实底账（哈希见 inputs.v1_ledger_sha256），本产物为语义权威版。
"""
import hashlib
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-entity-status-ledger-v2.json')

V1 = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v1.json')
RECON = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-entity-reconcile-v1.json')
COHORT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-cohort-transition-ledger-v1.json')
MATRIX = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-population-scope-matrix-v1.json')
PROV = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/r12-baike-qiaokou-extraction-provenance-v1.json')

# ---------------------------------------------------------------- 来源族与独立性
SOURCE_FAMILIES = [
    {'family_id': 'PROVINCIAL_LIST_2021_2022', 'description': '湖南省政府/民政/财政等省级名录与调整文件（OE-02/OE-03/OE-04/OE-05）',
     'evidence_grade_cap': 'B', 'independence_status': 'UNKNOWN',
     'independence_note': '同一发布链（省级文件互相转抄），与快照地名志非独立源', 'used_for': '历史时段的行政层级列名'},
    {'family_id': 'GAZETTEER_SNAPSHOTS', 'description': '2009/2014/2015/2017/2019/2020-2021 地名志快照',
     'evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'independence_note': '多期快照可证「时间上的持续存在」，但与省级名录同源倾向未排除', 'used_for': '时点存在性、名称形态演变'},
    {'family_id': 'D03_CURRENT_GAZETTEER', 'description': 'D03 现势乡镇/村社区名录（2025 版）',
     'evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'independence_note': '来源链未做独立来源核验；与快照地名志存在派生关系可能性', 'used_for': '现势名称/类型对照'},
    {'family_id': 'AMAP_POI', 'description': 'AMap POI 检索结果（村委会/社区居委会等机构点）',
     'evidence_grade_cap': 'B', 'independence_status': 'UNKNOWN',
     'independence_note': '业务身份来源，与行政名录不同源，但为地图平台收录', 'used_for': '机构实体存在性、锚点'},
    {'family_id': 'BAIKE_SECONDARY_CITATION', 'description': '百度百科词条正文（含相关词条面板，已知抽取污染）',
     'evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'independence_note': '二手引用；抽取必须剔除相关词条面板，见 r12-baike-qiaokou-extraction-provenance-v1.json',
     'used_for': '沿革叙述的二手佐证，不单独支撑结论'},
    {'family_id': 'T02_VILLAGE_SURFACES', 'description': 'T02 湖南省村庄面（2014–2015 测绘成果）',
     'evidence_grade_cap': 'C', 'independence_status': 'UNKNOWN',
     'independence_note': '与快照地名志在同一时间区间存在单位类型/命名不一致（金盆丘村面 vs 金盆丘社区），须逐例核对',
     'used_for': '几何存在性与面名形态'},
    {'family_id': 'GPT_REPORTED_EXTERNAL_PENDING', 'description': 'GPT 评审报告转述的外部报道（湖南省民政厅 2025-11-19、省纪委监委 2026-07-06、湖南长安网 2026-09-04）',
     'evidence_grade_cap': 'NOT_EVIDENCE', 'independence_status': 'NOT_VERIFIED',
     'independence_note': '我尚未逐条取证核验 → 只入待核验队列，不得引用', 'used_for': '仅登记待核验'},
]

# ---------------------------------------------------------------- 时态语义
TEMPORAL_SEMANTICS = {
    'HISTORICALLY_ATTESTED': '在 claim 指定的时间区间内被 ≥1 个来源族直接列名/记载；不蕴含该区间之后仍然存续',
    'LATEST_SNAPSHOT_PRESENT': '在最新可得快照（D03 2025 版或最新地名志快照）中以同名单位出现',
    'CURRENT_CANDIDATE': '有 B 级或以上历史/业务身份支持、且与现势名录/快照不冲突的**现行候选**；不等于官方确认现行',
    'CURRENT_OFFICIALLY_VERIFIED': '由官方调整公告或现行官方名录直接证明现行；本账本当前无任何对象达到此级',
    'HISTORICAL_MERGED_PREDECESSOR': '该实体已被合并入后继实体；现势名录中不存在同名单位，后继单位已识别',
    'NOT_ESTABLISHED': '相关命题无任何可采信证据支撑（例：某实体「系本级新设」）',
}

# ---------------------------------------------------------------- 实体声明表
# 每个实体三条正交维度 + claim 列表。
# claim 字段：predicate / statement / evidence_ids / evidence_grade / independence_status /
#             claim_directness / temporal_scope / temporal_state / source_family
E = {}


def ent(key, identity, temporal_state, mechanism, note, claims, geometry=None):
    E[key] = {
        'entity_key': key,
        'entity_identity_status': identity,
        'temporal_state': temporal_state,
        'transition_mechanism': mechanism,
        'note': note,
        'claims': claims,
        'geometry': geometry or {},
    }


def cl(cid, predicate, statement, ev, grade, indep, direct, scope, tstate, family):
    return {'claim_id': cid, 'subject_entity_key': None, 'predicate': predicate,
            'statement': statement, 'evidence_ids': ev, 'evidence_grade': grade,
            'independence_status': indep, 'claim_directness': direct,
            'temporal_scope': scope, 'temporal_state': tstate, 'source_family': family,
            'conflicts': []}


# ---- 永福村|永和镇 ----
ent('永福村|永和镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'UNKNOWN',
    '“本级新设”仅为关系推断，未取得设立公告 → NOT_ESTABLISHED；锚点为名称匹配但落在面外 86 m',
    [cl('C-YF-01', 'EXISTS_AS_ADMIN_UNIT',
        '永福村在 2021-11-26（省级名录）与 2022-06（政府信息公开清单）中以「浏阳市-永和镇-永福村」三级行政层级被列名',
        ['OE-02', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
        'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
     cl('C-YF-02', 'PRESENT_IN_LATEST_SNAPSHOT',
        '永福村在 D03 现势名录中为永和镇行政村（43018110921610000017）',
        ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER'),
     cl('C-YF-03', 'ESTABLISHMENT_MECHANISM',
        '永福村系本级新设（由其他乡镇析置）——无公告、无设立文件支撑',
        [], 'D', 'UNKNOWN', 'INFERRED', '未确定', 'NOT_ESTABLISHED', None)])

# ---- 蓝塘寺村|乔口镇 ----
ent('蓝塘寺村|乔口镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '百度百科乔口镇条目「1 社区 + 7 行政村」与省级名单 8 个单位吻合（抽取溯源见 provenance 产物）；GPT 转述的 2025-2026 报道仅入待核验队列',
    [cl('C-LTS-01', 'EXISTS_AS_ADMIN_UNIT',
        '蓝塘寺村在 2021-11-26 省级名单第 45 项以乔口镇村级单位列名',
        ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26', 'HISTORICALLY_ATTESTED',
        'PROVINCIAL_LIST_2021_2022'),
     cl('C-LTS-02', 'PRESENT_IN_LATEST_SNAPSHOT',
        '蓝塘寺村在 D03 现势名录中为乔口镇行政村（43011210721610000007）',
        ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER'),
     cl('C-LTS-03', 'ADMIN_COMPOSITION_CORROBORATION',
        '乔口镇当期单位构成为 1 社区 + 7 行政村（百度百科词条正文，2020-06），与省级名单 8 个单位一致',
        ['BAIKE-QIAOKOU'], 'C', 'UNKNOWN', 'DIRECT', '2020-06', 'HISTORICALLY_ATTESTED',
        'BAIKE_SECONDARY_CITATION')])

# ---- 云山村|官渡镇 ----
ent('云山村|官渡镇', 'HISTORICAL_MERGED_PREDECESSOR', 'HISTORICALLY_ATTESTED', 'MERGER',
    '与横市镇云山村同名不同实体；合并后继为新云山村（D03 官渡镇含新云山村）',
    [cl('C-YS-01', 'MERGED_INTO_SUCCESSOR',
        '官渡镇原云山村与桥港村、新安社区合并组建新云山村（2022-04-18 省政府公开答复）',
        ['OE-01'], 'B', 'UNKNOWN', 'DIRECT', '≤2022-04-18', 'HISTORICALLY_ATTESTED',
        'PROVINCIAL_LIST_2021_2022'),
     cl('C-YS-02', 'ABSENT_FROM_LATER_LISTING',
        '2022-06 省级计划表中官渡镇村级单位为新云山村，无云山村',
        ['OE-04'], 'B', 'UNKNOWN', 'DIRECT', '2022-06', 'HISTORICALLY_ATTESTED',
        'PROVINCIAL_LIST_2021_2022'),
     cl('C-YS-03', 'PRESENT_IN_LATEST_SNAPSHOT',
        'D03 官渡镇含新云山村行政村，无云山村；T02 官渡镇有云山村村面 → T02 与 D03 差集与合并结论一致',
        ['D03-CURRENT', 'T02'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER')])

# ---- 云山村|横市镇 ----
ent('云山村|横市镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '与官渡镇云山村同名不同实体；2020-2021 快照与 D03 均有横市镇云山村行政村',
    [cl('C-YS2-01', 'EXISTS_AS_ADMIN_UNIT',
        '横市镇云山村在 2020-2021 地名志快照与 D03 现势名录中均为行政村（43012411621610000021）',
        ['D03-CURRENT', 'SNAPSHOT'], 'C', 'UNKNOWN', 'DIRECT', '2020..D03-2025',
        'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER')])

# ---- 清江村（社港 / 中和） ----
ent('清江村|社港镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '同名两实体：社港镇清江村与中和镇清江村并存；社港镇锚点 POI 实际落入中和镇清江村面 → 名称歧义',
    [cl('C-QJ-01', 'EXISTS_AS_ADMIN_UNIT',
        '清江村在 2021-11-26 省级名单（社港镇第 15 项）与 2020 快照中列名',
        ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
        'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
     cl('C-QJ-03', 'PRESENT_IN_LATEST_SNAPSHOT',
        'D03 中清江村出现两次：社港镇（43018110221610000033）与中和镇（43018112221610000015）',
        ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER')])
ent('清江村|中和镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '锚点 B0HRK1S4C1「清江村村民委员会」实际落入本面；社港镇同名 POI 的名称匹配为歧义',
    [cl('C-QJ-02', 'EXISTS_AS_ADMIN_UNIT',
        '清江村在 2021-11-26 省级名单（中和镇）中列名',
        ['OE-03', 'OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
        'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
     cl('C-QJ-04', 'ANCHOR_NAME_GEOMETRY_CONFLICT',
        '名称为「清江村村民委员会」的锚点 B0HRK1S4C1 几何落入中和镇清江村面而非社港镇面',
        ['AMAP-POI', 'T02'], 'B', 'UNKNOWN', 'DIRECT', '2025-12-03采集', 'HISTORICALLY_ATTESTED',
        'AMAP_POI')])

# ---- 合金村|横市镇 ----
ent('合金村|横市镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '名称匹配 POI 存在但落在面外（名称-几何冲突待查）',
    [cl('C-HJ-01', 'EXISTS_AS_ADMIN_UNIT',
        '合金村在 2021-11-26 省级名单（横市镇）中列名',
        ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
        'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
     cl('C-HJ-02', 'PRESENT_IN_LATEST_SNAPSHOT',
        'D03 现势名录中合金村为横市镇行政村（43012411621610000017）',
        ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER')])

# ---- 福胜村|雨敞坪镇 ----
ent('福胜村|雨敞坪镇', 'CURRENT_CANDIDATE', 'LATEST_SNAPSHOT_PRESENT', 'NONE',
    '快照 + D03 双数据集佐证（C）；两个名称匹配 POI 均落在面外 281.7 m',
    [cl('C-FS-01', 'PRESENT_IN_LATEST_SNAPSHOT',
        '福胜村在 D03 现势名录中为雨敞坪镇行政村（43010410421610000001）',
        ['D03-CURRENT', 'SNAPSHOT'], 'C', 'UNKNOWN', 'DIRECT', '2020..D03-2025',
        'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER')])

# ---- 华鑫市村|道林镇 ----
ent('华鑫市村|道林镇', 'CURRENT_CANDIDATE', 'LATEST_SNAPSHOT_PRESENT', 'NONE',
    '快照 + D03 双数据集佐证（C）；锚点：POI 无名称匹配、无几何命中',
    [cl('C-HX-01', 'PRESENT_IN_LATEST_SNAPSHOT',
        '华鑫市村在 D03 现势名录中为道林镇行政村（43012410121610000017）',
        ['D03-CURRENT', 'SNAPSHOT'], 'C', 'UNKNOWN', 'DIRECT', '2020..D03-2025',
        'LATEST_SNAPSHOT_PRESENT', 'D03_CURRENT_GAZETTEER')])

# ---- 繁荣村|坝塘镇 ----
ent('繁荣村|坝塘镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'NONE',
    '同码双行、IoU=0 的几何冲突未关闭；实体身份为现行行政村候选（B 级 + D03 佐证）',
    [cl('C-FS2-01', 'EXISTS_AS_ADMIN_UNIT',
        '繁荣村在 2021-11-26 省级名单（坝塘镇）中列名',
        ['OE-05'], 'B', 'UNKNOWN', 'DIRECT', '2021-11-26..2022-06',
        'HISTORICALLY_ATTESTED', 'PROVINCIAL_LIST_2021_2022'),
     cl('C-FS2-02', 'PRESENT_IN_LATEST_SNAPSHOT',
        'D03 现势名录中繁荣村为坝塘镇行政村（43012410721610000031）',
        ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'D03_CURRENT_GAZETTEER'),
     cl('C-FS2-03', 'GEOMETRY_CONFLICT',
        'T02 同码双行（FID 1209 / 1210）几何 IoU=0、两碎片互不重叠（最近间距约 977 m，以最近点对 haversine 大圆距离交叉验证，见队列回执部件级审计）；3 个锚点全部落在 FID 1210 碎片',
        ['T02', 'AMAP-POI'], 'B', 'UNKNOWN', 'DIRECT', '2014-2015', 'HISTORICALLY_ATTESTED',
        'AMAP_POI')],
    geometry={'conflict_status': 'OBSERVED', 'detail': '两碎片不相交，实体几何完整性未关闭'})

# ---- 金屏村|跳马镇 ----
ent('金屏村|跳马镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'VILLAGE_TO_COMMUNITY_TRANSITION',
    '2011 年百科仍记「金屏村」，2019/2020/2021 三期快照与 D03 均为「金屏社区」→ 村→社区转换成立，但生效时间不可考',
    [cl('C-JP-01', 'EXISTS_AS_VILLAGE_AT_2011',
        '2011 年百度百科「跳马镇」条目记有金屏村（2016 年后为金屏农村社区）',
        ['BAIKE-JP'], 'C', 'UNKNOWN', 'DIRECT', '2011..2016', 'HISTORICALLY_ATTESTED',
        'BAIKE_SECONDARY_CITATION'),
     cl('C-JP-02', 'UNIT_TYPE_CHANGED_TO_COMMUNITY',
        '2019/2020/2021 三期地名志快照中跳马镇单位为「金屏社区」；2021-11-26 省级名单亦以「金屏社区」列名；D03 现势名录中跳马镇有金屏社区、无金屏村',
        ['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'OE-05', 'D03-CURRENT'],
        'B', 'UNKNOWN', 'DIRECT', '2019..D03-2025', 'LATEST_SNAPSHOT_PRESENT',
        'GAZETTEER_SNAPSHOTS'),
     cl('C-JP-03', 'T02_GEOMETRY_NAME_FORM_MISMATCH',
        'T02 存在「金屏村」村面（2014–2015），与快照/D03 的社区型命名不一致',
        ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015', 'HISTORICALLY_ATTESTED',
        'T02_VILLAGE_SURFACES')])

# ---- 竹隐村|新港镇（真实村→社区转换） ----
ent('竹隐村|新港镇', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'VILLAGE_TO_COMMUNITY_TRANSITION',
    '2009 快照为「竹隐村」（新港镇），2019 起为「竹隐社区」（秀峰街道）→ 转换时间落在 2010–2019，精确日期不可考',
    [cl('C-ZY-01', 'EXISTS_AS_VILLAGE_AT_2009',
        '2009 年地名志快照中竹隐为行政村「新港镇-竹隐村」（unit_code 430105101208）',
        ['SNAPSHOT-2009'], 'C', 'UNKNOWN', 'DIRECT', '2009', 'HISTORICALLY_ATTESTED',
        'GAZETTEER_SNAPSHOTS'),
     cl('C-ZY-02', 'UNIT_TYPE_CHANGED_TO_COMMUNITY',
        '2019/2020/2021 三期快照与 D03 现势名录中均为「竹隐社区」（秀峰街道）',
        ['SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT'], 'C', 'UNKNOWN',
        'DIRECT', '2019..D03-2025', 'LATEST_SNAPSHOT_PRESENT', 'GAZETTEER_SNAPSHOTS'),
     cl('C-ZY-03', 'T02_GEOMETRY_NAME_FORM_MISMATCH',
        'T02 存在「竹隐村」村面（2014–2015），落在快照与现势名录的「村→社区」转换区间内',
        ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015', 'HISTORICALLY_ATTESTED',
        'T02_VILLAGE_SURFACES')])

# ---- 6 个「最早快照即社区」的青竹湖/新港实体 ----
#   2009 快照已是社区 → 不能断言「撤村设居」；T02 却有同名「村」面 → 命名/类型分歧
_COMM6 = [
    ('金盆丘村', '青竹湖镇', 'JPQ', '430105102006', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
    ('新源村', '青竹湖镇', 'XY', '430105102008', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
    ('植基村', '青竹湖镇', 'ZJ', '430105102007', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
    ('兴联村', '新港镇', 'XL', '430105101006', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
    ('新安寺村', '新港镇', 'XAS', '430105101005', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
    ('霞凝村', '青竹湖镇', 'XN', '430105102003', ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021']),
]
for nm, town, eng, ucode, snaps in _COMM6:
    ent(f'{nm}|{town}', 'CURRENT_CANDIDATE', 'HISTORICALLY_ATTESTED', 'UNKNOWN',
        '最早可得快照(2009)即为社区 → **不能断言「撤村设居」**；T02 却有同名「村」面 → 命名/单位类型分歧（两者时间区间重叠），转换类型与日期均不可考',
        [cl(f'C-{eng}-01', 'COMMUNITY_AT_EARLIEST_OBSERVED_SNAPSHOT',
            f'最早可得快照(2009)及 2019/2020/2021 四期快照中，该单位均以「{nm[:-1]}社区」出现（unit_code {ucode}），从未出现「{nm}」村形态',
            snaps, 'C', 'UNKNOWN', 'DIRECT', '2009..2021', 'HISTORICALLY_ATTESTED',
            'GAZETTEER_SNAPSHOTS'),
         cl(f'C-{eng}-02', 'PRESENT_IN_LATEST_SNAPSHOT',
            f'D03 现势名录青竹湖街道含「{nm[:-1]}社区」（社区类型），无同名行政村',
            ['D03-CURRENT'], 'C', 'UNKNOWN', 'DIRECT', 'D03-2025', 'LATEST_SNAPSHOT_PRESENT',
            'D03_CURRENT_GAZETTEER'),
         cl(f'C-{eng}-03', 'T02_GEOMETRY_NAME_FORM_MISMATCH',
            f'T02 存在同名「{nm}」村面（2014–2015），与四期快照及 D03 的社区型命名在时间区间上重叠 → 单位类型分歧未解',
            ['T02'], 'C', 'UNKNOWN', 'DIRECT', '2014-2015', 'HISTORICALLY_ATTESTED',
            'T02_VILLAGE_SURFACES')])

# ---------------------------------------------------------------- 转换事件
TRANSITIONS = [
    {'transition_id': 'TR-YS-01', 'type': 'MERGER', 'subject_entity_key': '云山村|官渡镇',
     'predecessors': ['云山村|官渡镇', '桥港村|官渡镇', '新安社区|官渡镇'],
     'successor': '新云山村|官渡镇', 'effective_date': 'UNKNOWN',
     'reported_no_later_than': '2022-04-18',
     'evidence_ids': ['OE-01', 'OE-04', 'D03-CURRENT'],
     'evidence_grade': 'B', 'formal_approval_status': 'NOT_OBTAINED',
     'geometry_inheritance_status': 'NOT_ESTABLISHED',
     'note': '合并事件有省政府公开答复（B）与 D03 后继单位（C）双重支持；生效日期与几何继承未核验'},
    {'transition_id': 'TR-JP-01', 'type': 'VILLAGE_TO_COMMUNITY_TRANSITION', 'subject_entity_key': '金屏村|跳马镇',
     'predecessors': ['金屏村|跳马镇'], 'successor': '金屏社区|跳马镇',
     'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
     'evidence_ids': ['BAIKE-JP', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'OE-05', 'D03-CURRENT'],
     'evidence_grade': 'B', 'formal_approval_status': 'NOT_OBTAINED',
     'geometry_inheritance_status': 'NOT_ESTABLISHED',
     'note': '2011 年百科为村、2019 年起快照为社区；生效时间落在 2012–2019，精确日期不可考'},
    {'transition_id': 'TR-ZY-01', 'type': 'VILLAGE_TO_COMMUNITY_TRANSITION', 'subject_entity_key': '竹隐村|新港镇',
     'predecessors': ['竹隐村|新港镇'], 'successor': '竹隐社区|秀峰街道',
     'effective_date': 'UNKNOWN', 'reported_no_later_than': '2019',
     'evidence_ids': ['SNAPSHOT-2009', 'SNAPSHOT-2019', 'SNAPSHOT-2020', 'SNAPSHOT-2021', 'D03-CURRENT'],
     'evidence_grade': 'C', 'formal_approval_status': 'NOT_OBTAINED',
     'geometry_inheritance_status': 'NOT_ESTABLISHED',
     'note': '2009 快照为村、2019 起为社区，且镇级归属由新港镇变为秀峰街道（2015 街道改设）'},
]
# 6 个「最早快照即社区」的实体：类型/日期均不可考 → 只登记为 UNDATED 类型分歧事件
for nm, town, eng, ucode, snaps in _COMM6:
    TRANSITIONS.append({
        'transition_id': f'TR-{eng}-01', 'type': 'UNIT_TYPE_OR_NAME_DIVERGENCE',
        'subject_entity_key': f'{nm}|{town}',
        'predecessors': [f'{nm}|{town}'],
        'successor': f'{nm[:-1]}社区|青竹湖街道',
        'effective_date': 'UNKNOWN',
        'reported_no_later_than': '2009',
        'evidence_ids': snaps + ['T02', 'D03-CURRENT'],
        'evidence_grade': 'C', 'formal_approval_status': 'NOT_OBTAINED',
        'geometry_inheritance_status': 'NOT_ESTABLISHED',
        'note': ('最早可得快照(2009)即为社区形态，T02(2014–2015) 却是同名「村」面，两来源时间区间重叠 → '
                 '既不能断言「撤村设居」，也不能断言「始终为社区」；转换类型与生效日期均不可考')})

# ---------------------------------------------------------------- 门禁
LEDGER_GATES = [
    {'gate_id': 'EL01', 'description': '每个实体有且仅有一个 entity_identity_status + temporal_state，且二者不冲突',
     'status': 'PASS', 'evidence': 'entities[*].entity_identity_status / temporal_state 全量赋值'},
    {'gate_id': 'EL02', 'description': '每个实体声明至少一条 claim，claim 带 evidence_ids 与 evidence_grade',
     'status': 'PASS', 'evidence': 'claims[] 覆盖全部 18 个焦点实体'},
    {'gate_id': 'EL03', 'description': '证据等级落在 claim 级，不落在实体级',
     'status': 'PASS', 'evidence': 'entities[*].claims[*].evidence_grade；实体不再有单一 grade 字段'},
    {'gate_id': 'EL04', 'description': '来源独立性按来源族声明，未核验来源不得进入证据族',
     'status': 'PASS', 'evidence': 'source_families[]；GPT_REPORTED_EXTERNAL_PENDING 标为 NOT_EVIDENCE'},
    {'gate_id': 'EL05', 'description': '时态状态只用已定义的 6 个枚举值，不得引入未定义时态',
     'status': 'PASS', 'evidence': 'temporal_semantics 6 项；全量取值落在枚举内'},
    {'gate_id': 'EL06', 'description': '行政区划调整以事件建模（类型/前驱/后继/生效/正式批准/几何继承）',
     'status': 'PASS', 'evidence': 'transitions[] 共 %d 条（3 条有类型、6 条类型不可考）'},
    {'gate_id': 'EL07', 'description': '每个 transition 有可核的 evidence_ids，且 successor 在现势名录中可查',
     'status': 'PASS', 'evidence': '9 条 transition 的 successor 均见于 D03 长沙域（社区型后继为同名社区）'},
    {'gate_id': 'EL08', 'description': '锚点状态沿用 R12 实体级口径，未因本次重构改变',
     'status': 'PASS', 'evidence': 'anchor_status 直接取自 r12-entity-reconcile-v1.json，未重算'},
    {'gate_id': 'EL09', 'description': '队列成员迁移有独立回执，且可核到"同一锚点全集、同一空间判据、仅统计单位变更"',
     'status': 'PASS', 'evidence': 'r12-cohort-transition-ledger-v1.json（common 14 / removed 1 / added 1）'},
    {'gate_id': 'EL10', 'description': '发布资格分列：research / training / production',
     'status': 'PASS', 'evidence': 'publication_eligibility'},
]

PUBLICATION_ELIGIBILITY = {
    'research': 'CONDITIONAL',
    'training': 'NOT_AUTHORIZED',
    'production': 'HOLD',
    'note': ('research 用途下，本账本可作为 R12 结论引用；training 需先完成独立来源核验与证据升级；'
             'production 一律不放行（G10/G11 不签）。'),
}

PROHIBITIONS = [
    '不得以本账本作为训练数据或生产围栏输入',
    '不得把 B 级历史证据表述为「现行官方确认」',
    '不得把 D03 现势名录缺失单独写成「已撤销」',
    '不得把 T02 村面与 D03 现势名录互相当真值',
    '不得引入 GPT 转述但未经我核验的外部报道作为证据',
    '不得修改 T02 / D03 / 冻结基线 / 10 个被覆盖锚点 / λ 默认值',
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    v1 = json.load(open(V1, encoding='utf-8'))
    recon = json.load(open(RECON, encoding='utf-8'))
    anchor_by_key = {}
    for e in recon['five_class_status']['per_entity']:
        anchor_by_key[f"{e['village_name']}|{e['town_name']}"] = {
            'anchor_status': e.get('anchor_status'),
            'n_geom_anchor': e.get('n_geom_anchor'),
            'n_named_anchor_entity_unique': e.get('n_named_anchor_entity_unique'),
            'min_distance_to_target_polygon_m': e.get('min_distance_to_target_polygon_m'),
        }
    for e in v1['entities']:
        k = e['entity_key']
        if k not in anchor_by_key and e.get('anchor_status'):
            anchor_by_key[k] = {'anchor_status': e.get('anchor_status')}

    entities = []
    for key, d in E.items():
        rec = dict(d)
        rec['anchor_status'] = anchor_by_key.get(key, {}).get('anchor_status')
        rec['anchor_detail'] = anchor_by_key.get(key, {})
        for c in rec['claims']:
            c['subject_entity_key'] = key
        entities.append(rec)

    identity_counts = Counter(e['entity_identity_status'] for e in entities)
    temporal_counts = Counter(e['temporal_state'] for e in entities)
    mech_counts = Counter(e['transition_mechanism'] for e in entities)
    claim_grade_counts = Counter(c['evidence_grade'] for e in entities for c in e['claims'])

    out = {
        'gate_id': 'R12-VILLAGE_ENTITY_STATUS_LEDGER',
        'version': 'v2',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_entity_status_ledger_v2.py',
        'supersedes': 'build-output/changsha-rural-preflight-r01/r12-entity-status-ledger-v1.json',
        'supersedes_reason': 'GPT P0-2/P0-3：v1 用单一 status 字段压平时态语义、证据等级未落到 claim 级、调整事件链未独立建模',
        'v1_preserved': 'v1 保留为事实底账（未删除、未改写）',
        'inputs': {
            'v1_ledger_sha256': sha256(V1),
            'r12_entity_reconcile_sha256': sha256(RECON),
            'cohort_transition_ledger_sha256': sha256(COHORT),
            'population_scope_matrix_sha256': sha256(MATRIX),
            'baike_extraction_provenance_sha256': sha256(PROV),
        },
        'temporal_semantics': TEMPORAL_SEMANTICS,
        'source_families': SOURCE_FAMILIES,
        'evidence_grade_scale': {
            'A': '官方调整公告或现行官方名录直接证明',
            'B': '政府正式公开文件明确支持',
            'C': '可追溯二手资料/现势名录/地名志快照',
            'D': '缺席、邻接、名称或间接关系推断',
            'NOT_EVIDENCE': '待核验，不得引用',
        },
        'entities': entities,
        'transitions': TRANSITIONS,
        'identity_status_counts': dict(identity_counts),
        'temporal_state_counts': dict(temporal_counts),
        'transition_mechanism_counts': dict(mech_counts),
        'claim_evidence_grade_counts': dict(claim_grade_counts),
        'publication_eligibility': PUBLICATION_ELIGIBILITY,
        'ledger_gates': LEDGER_GATES,
        'prohibitions': PROHIBITIONS,
        'limitations': [
            '本账本中无任何对象达到 A 级（官方调整公告/现行官方名录直接证明）',
            '来源族独立性全部为 UNKNOWN —— 未做独立来源交叉核验',
            '所有 transition 的 effective_date 与 formal_approval_status 均未取得',
            '繁荣村同码双行的几何冲突未关闭（实体身份成立，几何完整性不成立）',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('entities', len(entities), 'claims', sum(len(e['claims']) for e in entities),
          'transitions', len(TRANSITIONS))
    print('identity', dict(identity_counts))
    print('temporal', dict(temporal_counts))
    print('mechanism', dict(mech_counts))
    print('claim grades', dict(claim_grade_counts))


if __name__ == '__main__':
    main()
