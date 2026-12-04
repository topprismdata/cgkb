#!/usr/bin/env python3
"""实体对账：把 T02 的「多部件同一村」合并为行政实体。

背景（R02 已查清，见 r02-entity-reconciliation.json）：
  长沙 651 条几何记录对应 646 个 19 位村级行政编码。
  其中 5 个村被拆成两个面（不相交，质心相距 2–4 m，属数字化接缝），
  同一 CJDCQDM（村级代码）→ 同一行政实体。
  证据：duplicate_key_groups 5 组，same_village_code=true。

后果（必须修正）：
  记录级口径把同村算成两村 → 分母虚高、锚点分布被拆散
  （例：沿溪桥村两条记录，一条 3 锚点、一条 0 锚点；合并后该村有 3 锚点）。
  因此所有「有多少个村」的口径一律用实体级（646），几何记录数（651）单独报。
"""
import collections


def build_entities(codes):
    """codes: 每个几何记录的村级行政代码列表。
    返回 (entity_of_idx, entity_meta)：
      entity_of_idx[i] = 第 i 条几何记录所属实体编号
      entity_meta = [{'entity_id','village_code','n_parts','part_idx':[...]}}]
    """
    order = []
    groups = collections.OrderedDict()
    for i, c in enumerate(codes):
        if c not in groups:
            groups[c] = []
            order.append(c)
        groups[c].append(i)
    entity_of_idx = [0] * len(codes)
    meta = []
    for eid, c in enumerate(order):
        idxs = groups[c]
        for i in idxs:
            entity_of_idx[i] = eid
        meta.append({'entity_id': eid, 'village_code': c,
                     'n_parts': len(idxs), 'part_idx': idxs})
    return entity_of_idx, meta


def aggregate_counts(records, entity_of_idx, n_entities, count_fields, set_fields=()):
    """records: [{'field': v, ...}] 每条几何记录一行
    count_fields: 数值字段，求和
    set_fields:  ID 集合字段，跨部件取并集
    返回实体级记录列表。
    """
    out = [collections.defaultdict(set) if False else {} for _ in range(n_entities)]
    sets = {f: [set() for _ in range(n_entities)] for f in set_fields}
    for r_i, rec in enumerate(records):
        e = entity_of_idx[r_i]
        for f in count_fields:
            out[e][f] = out[e].get(f, 0) + (rec.get(f) or 0)
        for f in set_fields:
            for v in rec.get(f) or []:
                sets[f][e].add(v)
    for e in range(n_entities):
        for f in set_fields:
            out[e][f] = sorted(sets[f][e])
    return out
