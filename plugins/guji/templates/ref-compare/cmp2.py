import json,re,glob,bisect,collections,difflib,sys,unicodedata
from opencc import OpenCC
cc=OpenCC('t2s')
BT='/home/user/open-guji/book-text/Book/w/s/u/988g3f0wsu/default/'
def fold(c):
    c=unicodedata.normalize('NFKC',c)
    return cc.convert(c)
# book stream
cells=[]  # (vol,a,u,c)
for f in sorted(glob.glob(BT+'*.char.json')):
    d=json.load(open(f)); v=f.split('/')[-1][:2]
    for p in d['pages']:
        for col in p['columns']:
            for c in col.get('cells',[]):
                cells.append((v,c['a'],c['u'],c['c'] or '□'))
btxt=[fold(c[3])[:1] if fold(c[3]) else c[3] for c in cells]
B=''.join(btxt)
W=open('/home/user/ai-team/domain/史記/ref2/shiji_wikisource_sjzj.txt',encoding='utf-8').read().replace('\n','')
Wf=''.join(fold(c)[:1] if fold(c) else c for c in W)
print(len(cells),len(B),len(W),len(Wf))
K=8
widx=collections.defaultdict(list)
for i in range(len(Wf)-K+1): widx[Wf[i:i+K]].append(i)
bcnt=collections.Counter(B[i:i+K] for i in range(len(B)-K+1))
anchors=[]
i=0
while i<len(B)-K:
    g=B[i:i+K];p=widx.get(g)
    if p and len(p)==1 and bcnt[g]==1: anchors.append((i,p[0]));i+=1
    else:i+=1
# LIS on wiki pos
tails=[];tidx=[];prev=[-1]*len(anchors)
for k,(a,b) in enumerate(anchors):
    j=bisect.bisect_left(tails,b)
    if j==len(tails):tails.append(b);tidx.append(k)
    else:tails[j]=b;tidx[j]=k
    prev[k]=tidx[j-1] if j>0 else -1
chain=[];k=tidx[-1]
while k>=0:chain.append(anchors[k]);k=prev[k]
chain.reverse()
print('anchors',len(anchors),'chain',len(chain))
# coverage: positions of B covered by chain windows
cov=bytearray(len(B))
for a,b in chain:
    for x in range(a,a+K):cov[x]=1
print('B covered by anchor windows %.3f'%(sum(cov)/len(B)))
# gaps
diffs=[];gaps=[]
pts=[(0,0)]+[(a,b) for a,b in chain]+[(len(B),len(Wf))]
# merge overlapping anchors: process sequentially with end positions
segs=[];pa=pb=0
for a,b in chain:
    if a>=pa and b>=pb:
        if a>pa or b>pb: segs.append((pa,a,pb,b))
        pa,pb=a+K,b+K
    else:
        # overlap: extend
        if a+K>pa and b+K>pb:
            pa=max(pa,a+K);pb=max(pb,b+K)
segs.append((pa,len(B),pb,len(Wf)))
json.dump(segs,open('/home/user/work/segs.json','w'))
tot=0;same=0
out=[]
for sa,ea,sb,eb in segs:
    x=B[sa:ea];y=Wf[sb:eb]
    if x==y:continue
    sm=difflib.SequenceMatcher(None,x,y,autojunk=False)
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag=='equal':continue
        out.append((tag,sa+i1,sa+i2,sb+j1,sb+j2))
print('diff ops',len(out))
cnt=collections.Counter(t for t,*_ in out);print(cnt)
json.dump({'ops':out,'cells':cells},open('/home/user/work/ops.json','w'),ensure_ascii=False)
