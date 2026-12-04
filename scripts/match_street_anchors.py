#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按街道检索的 POI 匹配到 D03 社区(normalized + street/district 约束)"""
import json, re, difflib
from collections import Counter

SUFFIXES = ['居民委员会','居委会','社区服务站','社区卫生服务中心','社区卫生服务站','党群服务中心','社区服务中心','社区中心','居民区','社区','街道','镇','乡','村','场','社区卫生服务站','社区服务中心','一站式','宴会','服务中心','公共服务中心','服务站','养老服务站']
DISTRICTS = ['长沙市','长沙县','岳麓区','雨花区','望城区','开福区','天心区','芙蓉区','宁乡市','浏阳市']

def norm(s):
    if not s: return ''
    s = re.sub(r'\s','',s)
    # 去掉区名前缀
    for d in DISTRICTS:
        if s.startswith(d): s = s[len(d):]
    # 去掉街道名
    s = re.sub(r'^[^\u4e00-\u9fff]*?(?=[\u4e00-\u9fff]{2,6}(?:社区|居委会|服务))','',s) if False else s
    # 去掉街道/镇/乡/村等
    for p in SUFFIXES:
        s = s.replace(p,'')
    return s

def strip_street(s, towns):
    # 去掉街道名前缀
    for t in towns:
        for suf in ['街道','镇','乡','村','场']:
            tt = t
            if s.startswith(tt): s = s[len(tt):]; break
    return s

def main():
    ents = [json.loads(l) for l in open('build-output/changsha-pilot-v1/entity_evidence.jsonl',encoding='utf-8')]
    coms = [e for e in ents if e['type']=='社区']
    street_pois = json.load(open('build-output/changsha-pilot-v1/amap-street.json',encoding='utf-8'))
    old_pois = json.load(open('build-output/changsha-pilot-v1/amap-committee-all.json',encoding='utf-8'))
    pois = {}
    for pid,p in old_pois.items(): pois[pid] = {'name':p.get('name'),'adname':p.get('adname'),'location':p.get('location'),'street':None,'src':'old'}
    for pid,p in street_pois.items():
        if pid not in pois: pois[pid] = {'name':p.get('name'),'adname':p.get('adname'),'location':p.get('location'),'street':p.get('street'),'src':'street'}

    towns = sorted(set(e['town_name'] for e in coms))
    # POI name → base (去掉区/街道/服务中心等)
    def poi_base(p):
        s = re.sub(r'\s','',p.get('name') or '')
        for d in DISTRICTS:
            if s.startswith(d): s = s[len(d):]
        # 去掉街道名前缀(如 湘龙街道)
        for t in towns:
            if s.startswith(t): s = s[len(t):]
        for t in towns:
            # 去掉街道名中段
            s = s.replace(t,'')
        # 去掉服务/中心/站等后缀词
        for q in ['居委会','居民委员会','社区服务站','社区卫生服务中心','社区卫生服务站','党群服务中心','社区服务中心','社区中心','社区','服务中心','公共服务中心','服务站','服务中心','居民区','居家养老服务站','社区卫生服务中心']:
            s = s.replace(q,'')
        return s

    def com_base(e):
        s = re.sub(r'\s','',e['name'])
        for q in ['居委会','居民委员会','社区','社区服务中心','居民区']:
            s = s.replace(q,'')
        return s

    # community index
    by_base = {}
    for e in coms: by_base.setdefault(com_base(e),[]).append(e)

    # POI street→base
    def street_base(s):
        if not s: return None
        s2 = re.sub(r'\s','',s)
        for q in ['街道','镇','乡','村','场']:
            s2 = s2.replace(q,'')
        return s2

    match = {}
    stats = Counter()
    for pid,p in pois.items():
        pb = poi_base(p)
        if not pb or len(pb)<2: stats['bad_poi_base']+=1; continue
        cands = by_base.get(pb,[])
        if not cands:
            # 同区内模糊
            dist_coms = [e for e in coms if e['district']==(p.get('adname') or '')]
            close = difflib.get_close_matches(pb, [com_base(e) for e in dist_coms], n=1, cutoff=0.85)
            if close:
                cands = [e for e in dist_coms if com_base(e)==close[0]]
        if not cands:
            stats['no_match']+=1; continue
        # street 约束
        sb = street_base(p.get('street'))
        if sb:
            sb_cands = [e for e in cands if street_base(e['town_name'])==sb]
            if sb_cands: cands = sb_cands
        # district 约束
        if p.get('adname'):
            ad_cands = [e for e in cands if e['district']==p['adname']]
            if ad_cands: cands = ad_cands
        if len(cands)==1:
            e = cands[0]
            cur = match.get(e['id'])
            if cur is None or (cur['src']!='street' and p['src']=='street'):
                match[e['id']] = {'poi_id':pid,'name':p['name'],'adname':p.get('adname'),'location':p['location'],'street':p.get('street'),'src':p['src']}
                stats['matched']+=1
            continue
        # 多候选:同街内取最优
        best = min(cands, key=lambda e: abs(len(com_base(e))-len(pb)))
        e = best
        cur = match.get(e['id'])
        if cur is None:
            match[e['id']] = {'poi_id':pid,'name':p['name'],'adname':p.get('adname'),'location':p['location'],'street':p.get('street'),'src':p['src']}
            stats['matched_fuzzy']+=1

    print('matched:',len(match),'of',len(coms))
    print('stats:',dict(stats))
    by_district = Counter(next(e for e in coms if e['id']==e_id)['district'] for e_id in match)
    print('by district:',dict(by_district))
    out = {'matched':len(match),'total':len(coms),'by_district':dict(by_district),
           'anchors':[{'community_id':e_id,'name':next(e for e in coms if e['id']==e_id)['name'],
                       'district':next(e for e in coms if e['id']==e_id)['district'],
                       'town_name':next(e for e in coms if e['id']==e_id)['town_name'],
                       'poi_id':v['poi_id'],'poi_name':v['name'],'location':v['location'],'street':v['street'],'src':v['src']}
                      for e_id,v in match.items()]}
    json.dump(out, open('build-output/changsha-pilot-v1/anchors-v2.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('wrote anchors-v2.json')

if __name__=='__main__': main()
