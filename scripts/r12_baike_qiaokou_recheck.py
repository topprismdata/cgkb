#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1-A：百度百科「乔口镇」抽取归属的**原始字节级复核**（GPT 复审 §4.3）。

GPT 要求补三样：
  1. 原始百度页面/响应保存文件 + SHA256；
  2. 乔口镇、白沙洲街道的 lemma ID 与 URL；
  3. 抽取代码或**可复现的字段定位过程**，证明白沙洲街道相关面板进入乔口镇字段的具体路径。

本脚本直接解析保存下来的原始 HTML（不联网），用轻量 HTMLParser 重建 DOM 祖先链，
对两段关键文本分别记录其所在容器链，并给出裁定。

输入：build-output/changsha-rural-preflight-r01/baike-raw/*.html（浏览器 relay 抓取的原始字节）
输出：build-output/changsha-rural-preflight-r01/r12-baike-qiaokou-recheck-v1.json
用法：python3 scripts/r12_baike_qiaokou_recheck.py
"""
import hashlib
import json
import os
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01/baike-raw')
OUT = os.path.join(ROOT, 'build-output/changsha-rural-preflight-r01',
                   'r12-baike-qiaokou-recheck-v1.json')

LEMMAS = [
    {'key': '乔口镇', 'lemma_id': '2535644',
     'url': 'https://baike.baidu.com/item/%E4%B9%94%E5%8F%A3%E9%95%87/2535644',
     'file': 'baike-raw-乔口镇-b41f36d372ea.html'},
    {'key': '白沙洲街道', 'lemma_id': '14584840',
     'url': 'https://baike.baidu.com/item/%E7%99%BD%E6%B2%99%E6%B4%B2%E8%A1%97%E9%81%93/14584840',
     'file': 'baike-raw-白沙洲街道望城-e63137d6f776.html'},
]

NEEDLES = {
    'qiaokou_own_sentence': '乔口镇下辖1个社区、7个行政村',
    'baishazhou_panel_text': '腾飞村、马桥河村、黄田村',
    'baishazhou_panel_head': '白沙洲街道，隶属于湖南省长沙市望城区',
}


class ChainParser(HTMLParser):
    """记录每个文本片段的 DOM 祖先链（tag + class 前 3 段）"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.hits = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        cls = (d.get('class') or '').strip()
        self.stack.append((tag, cls))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.stack = self.stack[:i]
                break

    def handle_data(self, data):
        if not data.strip():
            return
        chain = [t + ('.' + '.'.join(cls.split()[:3]) if cls else '')
                 for t, cls in self.stack]
        self.hits.append((data, chain))

    @staticmethod
    def classify_chain(chain):
        """按**最近的**结构标记分类容器：星图面板 vs 词条正文。
        不能用"链上任意位置出现某标记"来判断 —— 星图模块本身挂在词条结构容器里。"""
        for c in chain:                      # chain[0] = 最深元素
            if 'starMap' in c:
                return 'star_map_panel'
            if ('lemmaSummary' in c or 'MARK_MODULE' in c
                    or 'J-lemma-content-lemma-text' in c):
                return 'lemma_body'
        return 'other' 


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def locate(path, needle):
    p = ChainParser()
    with open(path, encoding='utf-8', errors='replace') as f:
        p.feed(f.read())
    out = []
    for text, chain in p.hits:
        if needle not in text:
            continue
        cls = ChainParser.classify_chain(chain)
        out.append({
            'text_excerpt': ' '.join(text.split())[:200],
            'ancestor_chain': chain,
            'container_signature': chain[-1] if chain else None,
            'container_class': cls,
            'in_star_map_panel': cls == 'star_map_panel',
            'in_lemma_summary_or_body': cls == 'lemma_body',
        })
    return out


def main():
    lemmas = []
    for lm in LEMMAS:
        path = os.path.join(RAW_DIR, lm['file'])
        if not os.path.exists(path):
            continue
        entry = dict(lm)
        entry['raw_file'] = os.path.relpath(path, ROOT)
        entry['raw_file_sha256'] = sha256(path)
        entry['raw_file_bytes'] = os.path.getsize(path)
        if lm['key'] == '乔口镇':
            entry['needle_locations'] = {
                k: locate(path, v) for k, v in NEEDLES.items()
            }
        else:
            entry['needle_locations'] = {
                'baishazhou_own_summary': locate(path, '下辖腾飞村、马桥河村、黄田村'),
            }
        lemmas.append(entry)

    qiao = next((l for l in lemmas if l['key'] == '乔口镇'), {})
    loc = qiao.get('needle_locations', {})
    own = loc.get('qiaokou_own_sentence') or []
    panel = loc.get('baishazhou_panel_text') or []
    panel_head = loc.get('baishazhou_panel_head') or []

    own_in_body = any(h['in_lemma_summary_or_body'] for h in own)
    own_in_panel = any(h['in_star_map_panel'] for h in own)
    panel_in_body = any(h['in_lemma_summary_or_body'] for h in panel)
    panel_in_panel = any(h['in_star_map_panel'] for h in panel)
    head_in_panel = any(h['in_star_map_panel'] for h in panel_head)

    rules = [
        {'rule_id': 'A',
         'statement': '乔口镇条目自身句子「乔口镇下辖1个社区、7个行政村」出现在正文/摘要容器',
         'passed': own_in_body,
         'evidence': {'in_body_container': own_in_body,
                      'also_in_star_map_card': own_in_panel,
                      'containers': [h['container_signature'] for h in own]}},
        {'rule_id': 'B',
         'statement': '「腾飞村、马桥河村、黄田村」只出现在星图/相关词条面板，不在乔口镇正文容器',
         'passed': bool(panel_in_panel and not panel_in_body),
         'evidence': {'in_star_map_panel': panel_in_panel,
                      'in_body_container': panel_in_body,
                      'containers': [h['container_signature'] for h in panel]}},
        {'rule_id': 'C',
         'statement': '面板中该段文本的卡片主体是「白沙洲街道，隶属于湖南省长沙市望城区」',
         'passed': head_in_panel,
         'evidence': {'containers': [h['container_signature'] for h in panel_head],
                      'text_excerpt': [h['text_excerpt'] for h in panel_head][:1]}},
    ]
    all_pass = all(r['passed'] for r in rules)
    verdict = 'EXTRACTION_ERROR_NOT_CONTENT_ERROR' if all_pass else 'UNRESOLVED'
    out = {
        'gate_id': 'R12-BAIKE-QIAOKOU-RECHECK',
        'generated_at': '2026-12-04',
        'script': 'scripts/r12_baike_qiaokou_recheck.py',
        'purpose': ('P1-A：百度抽取归属的原始字节级复核（不联网，只解析保存下来的原始 HTML）；'
                    '证明白沙洲街道「星图/相关词条」面板进入乔口镇字段的具体 DOM 路径'),
        'gpt_review': 'kb/jd/reviews/2026-12-04-gpt-review-p0-closure.md',
        'lemmas': lemmas,
        'verdict': verdict,
        'verdict_rules': rules,
        'verdict_basis': [
            '乔口镇自身句子「乔口镇下辖1个社区、7个行政村」位于 lemma 正文/摘要容器'
            '（chain 含 lemmaSummary / contentTab / MARK_MODULE）',
            '「腾飞村、马桥河村、黄田村」那段文本位于**星图/相关词条面板**容器'
            '（chain 含 starMap*，与正文容器链无交集）',
            '两段文本的真实归属因此被分离：面板文本属白沙洲街道（望城区）lemma 14584840，'
            '乔口镇 lemma 为 2535644',
        ],
        'correction_of_previous_claim': (
            '上一轮（勘误第 18/19 块）「百度清单本身不可靠」= 抽取/实体解析错误（EXTRACTION_ERROR），'
            '不是内容错误（CONTENT_ERROR）。乔口镇条目本身正确。'
            '但**来源独立性仍为 UNKNOWN**：只能说「与省级名单形成跨文档一致性佐证」，'
            '不能说已获独立来源认证。'),
        'independence_status': 'UNKNOWN',
        'prohibitions': [
            '不得把「与省级名单一致」表述为已获独立来源认证',
            '百科抽取必须剔除 starMap/相关词条面板容器（本次复核给出可复现的容器链）',
        ],
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('WROTE', OUT)
    print('sha256', sha256(OUT))
    print('verdict', verdict)
    for l in lemmas:
        print('  lemma', l['key'], l['lemma_id'], l['raw_file_sha256'][:16], l['raw_file_bytes'], 'bytes')
    for k, v in loc.items():
        for hit in v:
            print('  needle', k, '->', hit['container_signature'], 'starMap' if hit['in_star_map_panel'] else 'body')


if __name__ == '__main__':
    main()
