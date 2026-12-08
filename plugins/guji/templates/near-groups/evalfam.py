import json,sys,numpy as np,collections,yaml
from sklearn.linear_model import LogisticRegression
f=sys.argv[1]; N=int(sys.argv[2]); picks=json.load(open(f'picks/{f}.json')); outs=set(json.load(open(f'picks/{f}.outs.json')))
w=f'work/{f}'; spec=yaml.safe_load(open(f'{f}.yaml')); cl=json.load(open(f'{w}/cl_map.json'))
zc=np.load(f'{w}/emb_cands.npz'); ids=[str(i) for i in zc['ids']]; E=zc['E']; ix={i:n for n,i in enumerate(ids)}
import os
zo=np.load(f'{w}/emb_out.npz') if os.path.exists(f'{w}/emb_out.npz') else None
import os
r3=json.load(open(f'{w}/r3_members.json')) if os.path.exists(f'{w}/r3_members.json') else {}
lab={}
for c,mem in r3.items():
    p=picks.get(f'{f}/{c}')
    if p is None or p in('混杂（要拆）','看不清'): continue
    for k in mem:
        if k not in outs: lab[k]=p if p in spec['chars'] else '他'
for k,c in cl.items():
    if k in lab: continue
    p=picks.get(f"{f}/{c}")
    if p is None or k in outs or p in('混杂（要拆）','看不清'): continue
    lab[k]=p if p in spec['chars'] else '他'
cnt=collections.Counter(lab.values()); print(f,dict(cnt))
classes=[c for c in spec['chars'] if cnt.get(c,0)>=max(N+3,5)]
names=classes+['他']
if len(classes)<2: print(' 正式类<2，不训练'); sys.exit()
lab={k:(v if v in classes else '他') for k,v in lab.items()}
def kcenter(idx,n):
    X=E[idx]; s=[0]; d=np.linalg.norm(X-X[0],axis=1)
    while len(s)<min(n,len(idx)):
        j=int(d.argmax()); s.append(j); d=np.minimum(d,np.linalg.norm(X-X[j],axis=1))
    return [idx[j] for j in s]
tr=[]
for c in names:
    idx=[ix[k] for k,v in lab.items() if v==c]
    if idx: tr+=kcenter(idx,N)
trk={ids[i] for i in tr}
X=[E[i] for i in tr]; y=[names.index(lab[ids[i]]) for i in tr]
if zo is not None:
    for e in zo['E']: X.append(e); y.append(len(classes))
m=LogisticRegression(C=16,max_iter=3000,class_weight='balanced').fit(np.array(X),np.array(y))
te=[k for k in lab if k not in trk]
if not te: print(' 无测试'); sys.exit()
P=m.predict_proba(E[[ix[k] for k in te]]); pred=P.argmax(1); conf=P.max(1); yt=np.array([names.index(lab[k]) for k in te])
print(' 训练',len(tr),'测试',len(te),dict(collections.Counter(lab[k] for k in te)),'类',names)
for p in (0.9,0.98):
    g=(conf>=p)&(pred<len(classes)); print('  p>=',p,'给字',int(g.sum()),'错',int((g&(pred!=yt)).sum()))
for i,c in enumerate(names): print('  ',c,'召回',round(float(((pred==yt)&(yt==i)).sum()/max(1,(yt==i).sum())),3),'n',int((yt==i).sum()))
# 分类器给不同于标签的格（审标签）
bad=[(te[i],names[yt[i]],names[pred[i]],round(float(conf[i]),3)) for i in range(len(te)) if pred[i]!=yt[i] and pred[i]<len(classes) and yt[i]<len(classes)]
print('  硬错',bad)
