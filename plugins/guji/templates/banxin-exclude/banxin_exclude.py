#!/usr/bin/env python3
"""版心列自动排除（规则级，不看图、不靠 AI）。

判据：char_decide 里一列开头 6 个字至少 4 个与「欽定四庫全書」对位相同，视为版心列
（文渊阁四库卷首/叶首的版心题列，不是正文）。把该列所有格（含已放行的，整列排除）写进
<数据目录>/main/<书id>/config/crop_exclusions.jsonl（origin=pipeline（名单只认 human,gate,pipeline，写 rule 会被忽略），reason=not_text，
evidence 记判据与册页列）。只追加不删除，已在名单里的跳过。

2026-12-24 起加两条判据，防止把卷首叶题名列（右起第 1 列的大字题「欽定四庫全書」，6 格）当版心排掉
（三国志 12-14 误排 63 列 378 格，真版心 7 列 97 格）：
  ① --min-extra N（默认 3）：题名后至少还要有 N 格（魚尾、卷名等）才算版心；题名列只有题名 6 格。
  ② --odd-side left|right：版心必在版心侧外缘列。奇数页版心在哪一侧要先核本书（三国志奇页在左：右起列号最大的列；
     偶页在右：第 1 列），题名列在对侧；none（默认）不做位置判据，只剩 ① 一条。
  两条都开最稳；三国志用 --odd-side left。

用法（先 pack fetch 出产物，再跑）：
  python3 banxin_exclude.py --products <产物根> --books 01,02,... --out <crop_exclusions.jsonl> [--odd-side left] [--min-extra 3] [--apply]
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
ap.add_argument('--min-extra', type=int, default=3, help='题名之后至少还有几格才算版心（题名列只有 6 格题名，不排）；0=不限')
ap.add_argument('--odd-side', choices=['left', 'right', 'none'], default='none',
                help='奇数页版心在页的哪一侧：left=右起列号最大的外缘列，right=第 1 列（偶数页反过来）；给了就只排版心侧外缘列；none=不做位置判据')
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
        nums = [c['col'] for c in d['columns'] if c.get('chars')]
        pg = int(f.rsplit('/p', 1)[1][:4])
        if a.odd_side != 'none' and nums:
            left_page = (pg % 2 == 1) == (a.odd_side == 'left')       # 本页版心在左侧
            outer = max(nums) if left_page else min(nums)
        else:
            outer = None
        for col in d['columns']:
            if outer is not None and col['col'] != outer: continue    # 不在版心侧外缘：卷首叶题名列等，不排
            ch = col.get('chars', [])
            s = [(c.get('char') or '') for c in ch]
            if len(s) >= n + a.min_extra and sum(1 for i in range(n) if s[i] == a.head[i]) >= a.min_match:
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
