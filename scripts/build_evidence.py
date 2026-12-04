# -*- coding: utf-8 -*-
"""E01′：逐实体证据矩阵（不依赖 AOI；AOI 作为未来输入接口）"""
import json, csv, gzip, re
from collections import defaultdict, Counter
import shapefile
from shapely.geometry import shape

CS={'芙蓉区':'430102','天心区':'430103','岳麓区':'430104','开福区':'430105','雨花区':'430111',
    '望城区':'430112','长沙县':'430121','浏阳市':'430181','宁乡市':'430182'}
CS_CODES=set(CS.values())
def base(n): return re.sub(r'(社区|行政村)$','',n.strip())

# D03
town_name={}
for r in csv.DictReader(open('data/t01/raw/D03/townships.csv',encoding='utf-8-sig')):
    c=str(r.get('township_code') or '')
    if len(c)>=9: town_name[c[:9]]=r.get('township_name')
vg=json.load(gzip.open('data/t01/raw/D03/villages_v1.json.gz','rt',encoding='utf-8'))
ents={}
for dn,dc in CS.items():
    for v in (vg.get(dc+'000000') or {}).get('villages') or []:
        t=v.get('type')
        if t not in ('社区','行政村'): continue
        eid=str(v['code'])
        ents[eid]={'id':eid,'name':v['name'],'type':t,'district':dn,'county':dc,
                   'town':str(v.get('town') or ''),'town_name':town_name.get(str(v.get('town') or ''),'UNKNOWN')}
print('D03:', len(ents))

# T02 polygons → 候选（精确/基名/跨镇），保留全部候选
r=shapefile.Reader('data/t02-raw/湖南村界/湖南省村庄面1.shp')
fields=[x[0] for x in r.fields[1:]]
t02=[]
for sr in r.iterShapeRecords():
    d=dict(zip(fields,sr.record)); cc=str(d.get('XJXZQDM') or '')
    if cc not in CS_CODES: continue
    t02.append({'name':str(d.get('CJDCQMC') or '').strip(),'county':cc,
                'town':str(d.get('XZXZQDM') or ''),'town_name':str(d.get('XZXZQMC') or '')})
print('T02:', len(t02))
# 建索引
by_exact=defaultdict(list); by_base=defaultdict(list)
for e in ents.values():
    by_exact[(e['county'],e['town_name'],e['name'])].append(e['id'])
    by_base[(e['county'],e['town_name'],base(e['name']))].append(e['id'])
    by_base[(e['county'],'*',base(e['name']))].append(e['id'])

t02_claims=defaultdict(list)  # t02 key -> [entity ids]
entity_t02=defaultdict(list)  # entity -> [t02 keys]
conflicts_t02=[]
for p in t02:
    key=(p['county'],p['town_name'],p['name'])
    cands=by_exact.get(key,[]) or by_base.get((p['county'],p['town_name'],base(p['name'])),[]) or by_base.get((p['county'],'*',base(p['name'])),[])
    cands=list(dict.fromkeys(cands))
    if len(cands)>1: conflicts_t02.append({'t02':p['name'],'town':p['town_name'],'cands':cands})
    for c in cands: t02_claims[str(key)].append(c); entity_t02[c].append(key)
print('T02 冲突（多实体认领）:', len(conflicts_t02))

# 四至
four={x['name']:x for x in json.load(open('/tmp/grounding_v2.json',encoding='utf-8'))}
by_name=defaultdict(list)
for e in ents.values(): by_name[e['name']].append(e['id'])
# 四至按实体名匹配（district 已知）
four_by_ent={}
for nm,x in four.items():
    pass
# 用 entity id 直接：four 里有 name/district，需要用 idx 映射
idx={e['entity_id']:e for e in json.load(open('build-output/changsha-l5-v2/changsha-l5-index.json',encoding='utf-8'))['entities']}
name2ids=defaultdict(list)
for e in idx.values(): name2ids[(e['name'],e['district'])].append(e['entity_id'])
for x in four.values():
    ids=name2ids.get((x['name'],x['district']),[])
    for i in ids: four_by_ent[i]={'ok':x['ok'],'total':x['total'],'fails':x.get('fails',[])}

# 辖区对象
mem={x['id']:x for x in json.load(open('/tmp/baike_membership_strict.json',encoding='utf-8'))}

# 锚点
anch={}
with open('build-output/changsha-pilot-v1/supply-matrix-v5.csv',encoding='utf-8') as f:
    for row in csv.DictReader(f):
        n=int(row.get('total_candidates') or 0)
        if n>0: anch[row['d03_id']]=n

# 辖区名冲突
comp_claims=defaultdict(set)
for eid,x in mem.items():
    for n in x['names']: comp_claims[n].add(eid)
comp_conf=[(n,sorted(v)) for n,v in comp_claims.items() if len(v)>1]

# 输出
rows=[]
for eid,e in ents.items():
    t02k=entity_t02.get(eid,[])
    f=four_by_ent.get(eid)
    m=mem.get(eid)
    rows.append({
        'id':eid,'name':e['name'],'type':e['type'],'district':e['district'],'town_name':e['town_name'],
        't02_n':len(t02k),'t02_shared':any(len(t02_claims[str(k)])>1 for k in t02k),
        'anchor':anch.get(eid,0),
        'four_ok':f['ok'] if f else 0,'four_total':f['total'] if f else 0,
        'compounds':m['names'] if m else [],
        'compounds_n':len(m['names']) if m else 0,
    })
with open('build-output/changsha-pilot-v1/entity_evidence.jsonl','w',encoding='utf-8') as fo:
    for x in rows: fo.write(json.dumps(x,ensure_ascii=False)+'\n')

# 汇总
print('\n=== 覆盖 ===')
print('有 T02 候选:', sum(1 for x in rows if x['t02_n']>0))
print('有锚点:', sum(1 for x in rows if x['anchor']>0))
print('有四至(≥1向):', sum(1 for x in rows if x['four_ok']>0), '| 全落位:', sum(1 for x in rows if x['four_ok']==x['four_total'] and x['four_total']>=3))
print('有辖区小区名:', sum(1 for x in rows if x['compounds_n']>0))
print('多通道(≥2):', sum(1 for x in rows if sum([x['t02_n']>0,x['anchor']>0,x['four_ok']>0,x['compounds_n']>0])>=2))
print('四通道全有:', sum(1 for x in rows if all([x['t02_n']>0,x['anchor']>0,x['four_ok']>0,x['compounds_n']>0])))
print('\n冲突:')
print('T02 多实体认领:', len(conflicts_t02))
print('小区名被多个社区同时声称:', len(comp_conf))
print('  样例:', comp_conf[:5])
json.dump({'t02_conflicts':conflicts_t02,'compound_conflicts':comp_conf}, open('build-output/changsha-pilot-v1/conflicts.json','w'), ensure_ascii=False)
