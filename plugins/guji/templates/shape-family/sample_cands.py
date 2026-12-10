#!/usr/bin/env python3
"""候选压缩：待审格全留＋未放行／少数字优先＋其余等距抽样，≤cap。用法 sample_cands.py <族> <pending cells.tsv> [cap]"""
import csv,sys,os,shutil,yaml,collections
n=sys.argv[1]; D=sys.argv[2]; cap=int(sys.argv[3]) if len(sys.argv)>3 else 450
spec=yaml.safe_load(open(f'families/{n}.yaml')); F=set(spec['chars'])
w=f'experiments/family-{n}'; src=f'{w}/cands.full.tsv'
if not os.path.exists(src): shutil.copy(f'{w}/cands.tsv',src)
rows=open(src).read().splitlines(); hdr,rows=rows[0],[r.split('\t') for r in rows[1:]]
pend=list(csv.DictReader(open(D),delimiter='\t'))
P=set(f"{r['vol']}:{r['cell']}" for r in pend if r['ref'] in F or r['top'] in F)
keep={r[0]:r for r in rows if r[0] in P and r[4]==''}
cnt=collections.Counter(r[1] for r in rows if r[1] in F)
lo=min(cnt.values() or [0])
mino=[r for r in rows if r[4]=='' and r[0] not in keep and (r[1]=='' or r[3]=='False' or (r[1] in F and cnt[r[1]]<=lo*3+50))]
rest=[r for r in rows if r[4]=='' and r[0] not in keep and r not in mino and r[1] in F]
def stride(L,k):
    if k<=0: return []
    if len(L)<=k: return L
    return [L[int(i*len(L)/k)] for i in range(k)]
for r in stride(mino,max(cap//2-len(keep),0)): keep.setdefault(r[0],r)
for r in stride(rest,cap-len(keep)): keep.setdefault(r[0],r)
# gold 行保留（供 cluster 比对）
gold=[r for r in rows if r[4]!='']
out=sorted(list(keep.values())+gold)
open(f'{w}/cands.tsv','w').write(hdr+'\n'+'\n'.join('\t'.join(r) for r in out)+'\n')
print(n,len(rows),'->',len(keep),'无金标; pending in',len(P&set(keep)),'/',len(P), '现判分布',dict(collections.Counter(r[1] for r in keep.values()).most_common(6)))
