"""汇总两路盲判：同字、都 high、都不是「两读皆通」「人名」才算过闸（字形闸另由 ctx-ruling write 与 release_gate 把关）。
用法：python3 gate.py <输出目录> [候选字，如 己已巳]  → 写 <输出目录>/gate.json（mkconfirm.py、mknotes.py 读它）
"""
import json, sys, collections
d = sys.argv[1].rstrip('/') + '/'; cand = sys.argv[2] if len(sys.argv) > 2 else None
L = json.load(open(d + 'ctx.json'))
A = {x['idx']: x for x in json.load(open(d + 'outA.json'))}; B = {x['idx']: x for x in json.load(open(d + 'outB.json'))}
rows = []
for k, c in enumerate(L):
    a, b = A[k], B[k]
    same = (a['char'] == b['char'] and a['conf'] == b['conf'] == 'high' and not (a['both'] or b['both'] or a['isname'] or b['isname'])
            and (cand is None or a['char'] in cand))
    rows.append(dict(k=k, vol=c['vol'], cell=c['cell'], u=c['u'], machine=c.get('machine'), ref=c.get('ref'), ai=a['char'], same=same,
                     a=a, b=b))
json.dump(rows, open(d + 'gate.json', 'w'), ensure_ascii=False)
print(collections.Counter(r['same'] for r in rows), '两路字不同', sum(r['a']['char'] != r['b']['char'] for r in rows))
