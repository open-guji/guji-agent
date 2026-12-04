import pickle,json,collections,sys
from lib import *
A=pickle.load(open('/home/user/work/out/align.pkl','rb'))
M=A['M'];OV=A['OV'];OI=A['OI'];WP=A['WP'];WJ=A['WJ'];WNOTE=A['WNOTE']
OURS={v:load_ours(v)[:2] for v in range(1,43)}
def tq(s):
    return ''.join(c for c in s if c in TERM), ''.join(c for c in s if c in QUOTE)
recs=[];st=collections.Counter()
N=len(M)
for g in range(N-1):
    m=M[g]
    if m<0 or M[g+1]!=m+1: continue
    v=OV[g]
    if OV[g+1]!=v: continue
    cells,pm=OURS[v]
    i=OI[g];c=cells[i];c2=cells[i+1]
    o=pm.get(c['u'],['',''])[1]+pm.get(c2['u'],['',''])[0]
    w=WP.get(m+1,'')
    ot,oq=tq(o);wt,wq=tq(w)
    # wiki: 'ot' ours term: in ours pos-after + before; terminals only come after
    st['n']+=1
    if ot or wt: st['punct_pos']+=1
    rec=dict(g=g,m=m,v=v,i=i,u=c['u'],note=c['note'],wnote=WNOTE[m],j=WJ[m],ot=ot,wt=wt,oq=oq,wq=wq)
    if ot!=wt or oq!=wq: recs.append(rec)
print(st,len(recs))
pickle.dump(recs,open('/home/user/work/out/diffs.pkl','wb'))
kc=collections.Counter((r['ot'],r['wt']) for r in recs if r['ot']!=r['wt'])
print(kc.most_common(25))
qc=collections.Counter((r['oq'],r['wq']) for r in recs if r['oq']!=r['wq'])
print(qc.most_common(15))
