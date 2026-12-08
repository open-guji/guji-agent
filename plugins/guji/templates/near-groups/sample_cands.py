import csv,sys,os,shutil,yaml,collections
D='cells.tsv'
pend=list(csv.DictReader(open(D),delimiter='\t'))
n=sys.argv[1]; cap=int(sys.argv[2]) if len(sys.argv)>2 else 450
spec=yaml.safe_load(open(f'{n}.yaml')); F=set(spec['chars'])
w=f'work/{n}'; src=f'{w}/cands.full.tsv'
if not os.path.exists(src): shutil.copy(f'{w}/cands.tsv',src)
rows=open(src).read().splitlines(); hdr,rows=rows[0],[r.split('\t') for r in rows[1:]]
P=set(f"{r['vol']}:{r['cell']}" for r in pend if set(r['pair'])<=F)
keep={r[0]:r for r in rows if r[0] in P}
# 现判在族内少数字 / 未放行 优先
cnt=collections.Counter(r[1] for r in rows if r[1] in F)
mino=[r for r in rows if r[0] not in keep and (r[1]=='' or (r[1] in F and cnt[r[1]]<=min(cnt.values() or [0])*3+50) or r[3]=='False')]
rest=[r for r in rows if r[0] not in keep and r not in mino and (r[1] in F)]
def stride(L,k):
    if len(L)<=k: return L
    return [L[int(i*len(L)/k)] for i in range(k)]
for r in stride(mino,cap//2): keep.setdefault(r[0],r)
for r in stride(rest,cap-len(keep)): keep.setdefault(r[0],r)
out=sorted(keep.values())
open(f'{w}/cands.tsv','w').write(hdr+'\n'+'\n'.join('\t'.join(r) for r in out)+'\n')
print(n,len(rows),'->',len(out),'pending in',len(P&set(keep)),'/',len(P))
