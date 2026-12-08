import json,numpy as np,yaml,collections
from sklearn.cluster import KMeans
want={'bei':'北','dizhi':'柢','tianyao':'夭','xi':'柝','zhouhua':'晝','rm':'日'}
allp=json.load(open('picks/all.json')); items=[]
for f,m in want.items():
    w=f'work/{f}'; spec=yaml.safe_load(open(f'{f}.yaml')); cl=json.load(open(f'{w}/cl_map.json'))
    z=np.load(f'{w}/emb_cands.npz'); ids=[str(i) for i in z['ids']]; E=z['E']; ix={i:n for n,i in enumerate(ids)}
    picks={k:v for k,v in allp.items() if k.startswith(f+'/')}
    outs=set(json.load(open(f'picks/{f}.outs.json')))
    lab={k:picks.get(f"{f}/{c}") for k,c in cl.items()}
    cur={l.split('\t')[0]:l.split('\t')[1] for l in open(f'{w}/cands.tsv').read().splitlines()[1:]}
    unl=[k for k in ids if lab.get(k) is None]
    pos=[ix[k] for k in ids if lab.get(k)==m and k not in outs]
    if pos:
        c=E[pos].mean(0); c/=np.linalg.norm(c)+1e-9
        sc=np.array([float(E[ix[k]]@c)/(np.linalg.norm(E[ix[k]])+1e-9) for k in unl]); order=np.argsort(-sc); sel=[unl[i] for i in order[:120]]
    else:
        sel=[k for k in unl if cur.get(k)==m][:200:2][:100]
    k=max(2,round(len(sel)/25)); X=E[[ix[s] for s in sel]]; km=KMeans(k,n_init=10,random_state=0).fit(X)
    for ci in range(k):
        mem=[sel[j] for j in range(len(sel)) if km.labels_[j]==ci]
        if not mem: continue
        d=np.linalg.norm(X[[j for j in range(len(sel)) if km.labels_[j]==ci]]-km.cluster_centers_[ci],axis=1); o=np.argsort(d); pick=[mem[j] for j in o]
        pick=pick[:8]+pick[-4:] if len(pick)>12 else pick
        dist=collections.Counter(cur.get(x) or '空' for x in mem)
        items.append({'key':f'{f}/R3类{ci+1:02d}','label':f"【{''.join(spec['chars'])}】找 {m}：R3类{ci+1:02d}（{len(mem)} 格）",'n':len(mem),'pre':None,'hint':'现判分布：'+' '.join(f'{c}{n}' for c,n in dist.most_common(6))+f'。这簇由「最像已标{m}」挑出，请看是哪个字；混入别字点红剔除；都不是选「都不是本族字」，可在注释写是哪个字',
          'options':list(spec['chars'])+['混杂（要拆）','都不是本族字','看不清'],'tiles':[[x,f'{w}/png/{x.replace(":","_")}.png',x] for x in pick],'fam':f})
    json.dump({f'R3类{ci+1:02d}':[s for j,s in enumerate(sel) if km.labels_[j]==ci] for ci in range(k)},open(f'{w}/r3_members.json','w'),ensure_ascii=False)
print(len(items),[i['key'] for i in items])
json.dump(items,open('batch3_items.json','w'),ensure_ascii=False)
