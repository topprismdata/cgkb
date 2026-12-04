#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单元→社区 归属指派（AOI-agnostic）

输入 units.jsonl：{"unit_id","name","geometry"}
规则（按顺序，裁决不了就留 CONFLICT，不自动猜）：
  R1 唯一候选 → CANDIDATE_MEMBERSHIP
  R2 多候选：父级面包含（单元代表点落在唯一候选的父级乡镇内）→ CONTAINMENT_RESOLVED
  R3 多候选：文本上下文强度（30 字内 辖区/下辖/包括/共有/分为/内有/由 的出现次数）唯一最大 → CONTEXT_RESOLVED
  R4 仍多候选 → CANDIDATE_MEMBERSHIP_CONFLICT
  R5 零候选 → UNASSIGNED
"""
import json, re, sys, os
from collections import defaultdict
from shapely.geometry import shape, Point

def norm(n):
    return re.sub(r'(小区|花园|苑|家园|公寓|大厦|新村|宿舍)$','',n.strip())

def load_entities(evidence_path):
    return [json.loads(l) for l in open(evidence_path,encoding='utf-8')]

def load_texts():
    t={}
    for i in (1,2,3,4):
        for line in open(f'data/baike/full-text-{i}.jsonl',encoding='utf-8'):
            r=json.loads(line); t[r['id']]=r.get('txt') or ''
    return t

def load_towns():
    towns={}
    for f in json.load(open('build-output/changsha-pilot-v1/osm-al8-towns.json',encoding='utf-8')):
        g=shape(f['geometry'])
        if 112.75<g.centroid.x<114.25 and 27.45<g.centroid.y<28.75:
            towns.setdefault(f['name'],g)
    return towns

CTX=re.compile(r'(辖区|下辖|包括|共有|分为|内有|由)')

def context_score(text, name):
    if not text: return 0
    s=0
    for m in re.finditer(re.escape(name), text):
        seg=text[max(0,m.start()-30):m.end()+30]
        s+=len(CTX.findall(seg))
    return s

def main(units_path, evidence_path, out_dir):
    ents={e['id']:e for e in load_entities(evidence_path)}
    texts=load_texts(); towns=load_towns()
    claims=defaultdict(list)
    for e in ents.values():
        for n in e.get('compounds',[]):
            claims[norm(n)].append(e['id'])
    stats=defaultdict(int); out=[]
    for line in open(units_path,encoding='utf-8'):
        u=json.loads(line); n=norm(u['name'])
        cands=list(dict.fromkeys(claims.get(n,[])))
        status=None; chosen=None
        if len(cands)==1:
            status='CANDIDATE_MEMBERSHIP'; chosen=cands[0]
        elif len(cands)>1:
            # R2 父级包含
            try:
                pt=shape(u['geometry']).representative_point()
            except Exception:
                pt=None
            if pt is not None:
                inside=[c for c in cands if towns.get(ents[c]['town_name']) and towns[ents[c]['town_name']].contains(pt)]
                if len(inside)==1:
                    status='CONTAINMENT_RESOLVED'; chosen=inside[0]
            # R3 上下文强度
            if status is None:
                scores={c:context_score(texts.get(c,''),u['name']) for c in cands}
                mx=max(scores.values())
                best=[c for c,s in scores.items() if s==mx]
                if mx>0 and len(best)==1:
                    status='CONTEXT_RESOLVED'; chosen=best[0]
            if status is None:
                status='CANDIDATE_MEMBERSHIP_CONFLICT'
        else:
            status='UNASSIGNED'
        stats[status]+=1
        out.append({'unit_id':u['unit_id'],'name':u['name'],'norm':n,'candidates':cands,
                    'chosen':chosen,'status':status,'geometry':u.get('geometry')})
    os.makedirs(out_dir,exist_ok=True)
    with open(os.path.join(out_dir,'assignments.jsonl'),'w',encoding='utf-8') as f:
        for a in out: f.write(json.dumps(a,ensure_ascii=False)+'\n')
    json.dump({'units':len(out),'stats':dict(stats)}, open(os.path.join(out_dir,'summary.json'),'w'), ensure_ascii=False, indent=1)
    print('units',len(out),dict(stats))

if __name__=='__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv)>3 else 'build-output/changsha-pilot-v1/assignment')
