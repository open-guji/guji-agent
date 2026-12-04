import sys,json,bisect,difflib,collections,pickle
from lib import *
import wikiparse
K=8
# ours
O=[];  # (normchar, vol, idx)
OC=[];OV=[];OI=[]
OURS={}
for v in range(1,43):
    cells,pm,_=load_ours(v)
    OURS[v]=(cells,pm)
    for i,c in enumerate(cells):
        OC.append(norm(c['c']));OV.append(v);OI.append(i)
WC=[];WJ=[];WI=[];WORIG=[];WNOTE=[];WP={}  # WP global idx -> punct before it
WSTART={}
for j in range(1,131):
    f=f'/home/user/work/wk/{j:03d}.txt'
    if not os.path.exists(f): continue
    ch,o,n,p=wikiparse.parse(open(f,encoding='utf8').read())
    base=len(WC); WSTART[j]=base
    for i,c in enumerate(ch):
        WC.append(c);WJ.append(j);WI.append(i);WORIG.append(o[i]);WNOTE.append(n[i])
    for k,s in p.items(): WP[base+k]=WP.get(base+k,'')+s
ours=''.join(OC);wiki=''.join(WC)
print('ours',len(ours),'wiki',len(wiki),file=sys.stderr)
# anchors
def grams(s):
    d={}
    for i in range(len(s)-K+1):
        g=s[i:i+K]
        d[g]=-1 if g in d else i
    return d
og=grams(ours);wg=grams(wiki)
pairs=[(og[g],wg[g]) for g in og if og[g]>=0 and g in wg and wg[g]>=0]
pairs.sort()
# LIS on wiki pos
tails=[];idx=[];prev=[-1]*len(pairs)
for k,(a,b) in enumerate(pairs):
    p=bisect.bisect_left(tails,b)
    if p==len(tails): tails.append(b);idx.append(k)
    else: tails[p]=b;idx[p]=k
    prev[k]=idx[p-1] if p>0 else -1
k=idx[-1];chain=[]
while k>=0: chain.append(pairs[k]);k=prev[k]
chain.reverse()
print('anchors',len(pairs),'chain',len(chain),file=sys.stderr)
# match map ours->wiki
M=[-1]*len(ours)
def fill(a0,a1,b0,b1):
    if a1-a0<=0 or b1-b0<=0: return
    if (a1-a0)*(b1-b0)>4e8: return
    sm=difflib.SequenceMatcher(None,wiki[b0:b1],ours[a0:a1],autojunk=False)
    for b,a,n in sm.get_matching_blocks():
        for x in range(n): M[a0+a+x]=b0+b+x
pa=pb=0
for a,b in chain:
    # extend anchor
    fill(pa,a,pb,b)
    for x in range(K):
        M[a+x]=b+x
    pa,pb=a+K,b+K
# handle overlapping chains: ensure monotonic
fill(pa,len(ours),pb,len(wiki))
# enforce monotonic
last=-1
for i in range(len(M)):
    if M[i]>=0:
        if M[i]<=last: M[i]=-1
        else: last=M[i]
cov=sum(1 for m in M if m>=0)/len(M)
print('coverage',cov,file=sys.stderr)
pickle.dump(dict(M=M,OV=OV,OI=OI,WJ=WJ,WI=WI,WORIG=WORIG,WNOTE=WNOTE,WP=WP,WSTART=WSTART),open('/home/user/work/out/align.pkl','wb'))
