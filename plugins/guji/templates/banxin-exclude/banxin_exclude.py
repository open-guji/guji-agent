#!/usr/bin/env python3
"""版心列自动排除（规则级，不看图、不靠 AI）。

判据：char_decide 里一列开头 6 个字至少 4 个与「欽定四庫全書」对位相同，视为版心列
（文渊阁四库卷首/叶首的版心题列，不是正文）。把该列所有格（含已放行的，整列排除）写进
<数据目录>/main/<书id>/config/crop_exclusions.jsonl（origin=pipeline（名单只认 human,gate,pipeline，写 rule 会被忽略），reason=not_text，
evidence 记判据与册页列）。只追加不删除，已在名单里的跳过。

用法（先 pack fetch 出产物，再跑）：
  python3 banxin_exclude.py --products <产物根> --books 01,02,... --out <crop_exclusions.jsonl> [--apply]
不加 --apply 只统计。写完 `guji db push -w <工作区>`，再从 char_decide 起重放（--from char_decide）。
页缘半列、其它书版心题不同时，改 --head（默认 欽定四庫全書）和 --min-match。
"""
import argparse, glob, json, time
ap = argparse.ArgumentParser()
ap.add_argument('--products', required=True)
ap.add_argument('--books', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--head', default='欽定四庫全書')
ap.add_argument('--min-match', type=int, default=4)
ap.add_argument('--min-cols', type=int, default=6, help='整页有字列数少于此值的页（卷首题名页、目录页等）不排：那几列是要录入的卷首题名')
ap.add_argument('--apply', action='store_true')
a = ap.parse_args()
known = set()
try:
    for l in open(a.out, encoding='utf-8'):
        
        if l.strip():
            r = json.loads(l)
            if r.get('origin') != 'rule':      # 旧版误写 origin=rule（不被认），要用 pipeline 重追加
                known.add(r['instance_id'])
except FileNotFoundError:
    pass
n = len(a.head)
rows = []; stat = {}
for v in a.books.split(','):
    cols = cells = 0
    for f in sorted(glob.glob(f'{a.products}/{v}/char_decide/p*.json')):
        d = json.load(open(f))['char_decide']
        ncol = len([c for c in d['columns'] if c.get('chars')])
        if ncol < a.min_cols: continue
        for col in d['columns']:
            ch = col.get('chars', [])
            s = [(c.get('char') or '') for c in ch]
            if len(s) >= n and sum(1 for i in range(n) if s[i] == a.head[i]) >= a.min_match:
                cols += 1
                for c in ch:
                    if c['id'] in known: continue      # 整列都排，含已放行的格（只排未放行的会让相邻格对位错位，13 册 p99 实测）
                    known.add(c['id']); cells += 1
                    rows.append({"date": time.strftime('%Y-%m-%d'), "evidence": ["not_text", f"banxin_col:{a.head}", f"match>={a.min_match}"],
                                 "instance_id": c['id'], "note": "规则级：版心列（列开头匹配版心题），非正文", "origin": "pipeline",
                                 "reason": "not_text", "round": "banxin2"})
    stat[v] = (cols, cells)
print(stat, 'total cells', len(rows))
if a.apply:
    with open(a.out, 'a', encoding='utf-8') as o:
        for r in rows: o.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('appended', len(rows), '->', a.out)
