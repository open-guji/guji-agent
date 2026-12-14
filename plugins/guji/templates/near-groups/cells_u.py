#!/usr/bin/env python3
"""给 pending-stats 的 cells.tsv 补 u 列（读 db pull --only feedback/lists/pending/<书>/ 拉下的条目表，每格取最后一行）。
用法: cells_u.py cells.tsv <pending目录> out.tsv   输出表头含 册、u，可直接喂 guji text crops
"""
import csv, glob, json, sys
cells, pdir, out = sys.argv[1:4]
last = {}
for f in sorted(glob.glob(pdir.rstrip('/') + '/*.items.jsonl')):
    vol = f.split('/')[-1].split('.')[0]
    for l in open(f):
        d = json.loads(l)
        last[(vol, d.get('cell'))] = d
rows = list(csv.DictReader(open(cells), delimiter='\t'))
miss = 0
with open(out, 'w') as fo:
    cols = ['册', 'u'] + [k for k in rows[0] if k != 'vol']
    fo.write('\t'.join(cols) + '\n')
    for r in rows:
        d = last.get((r['vol'].zfill(3), r['cell']))
        if not d or d.get('u') is None:
            miss += 1; continue
        fo.write('\t'.join([r['vol'].lstrip('0') and r['vol'].zfill(3), str(d['u'])] + [r[k] for k in rows[0] if k != 'vol']) + '\n')
print(f'{len(rows)-miss} 格带 u，{miss} 格没找到 u', file=sys.stderr)
