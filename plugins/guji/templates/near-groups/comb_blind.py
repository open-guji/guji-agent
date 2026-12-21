#!/usr/bin/env python3
"""3a 多数票：把各组的 blindA/B/C 合成大文件（按块），子会话判完再拆回各组 outA/B/C.json。
用法: p3a_comb.py pack <dir> <块大小>   → <dir>/comb/{A,B,C}_<k>.txt、comb/map.json
     p3a_comb.py unpack <dir>          → 读 comb/outA_<k>.json 等，拆回 run/<组>/outA|B|C.json（局部 idx）"""
import json,sys,random,collections,glob,os
from pathlib import Path
cmd,d=sys.argv[1],Path(sys.argv[2])
cand=json.load(open(d/'cand.json',encoding='utf-8'))
if cmd=='pack':
    size=int(sys.argv[3]); out=d/'comb'; out.mkdir(exist_ok=True)
    mp={}
    head=None
    for p in 'ABC':
        rows=[]
        for g in cand:
            sub=d/'run'/g.replace(':','_')
            L=(sub/f'blind{p}.txt').read_text(encoding='utf-8').split('\n')
            if head is None: head=[x for x in L if not x[:1].isdigit()]
            for x in L:
                if x[:1].isdigit():
                    i,rest=x.split('\t',1); rows.append((g,int(i),rest))
        random.Random({'A':1,'B':2,'C':3}[p]).shuffle(rows)
        mp[p]=[(g,i) for g,i,_ in rows]
        for k in range(0,len(rows),size):
            ch=rows[k:k+size]
            body='\n'.join(f'{n}\t{r[2]}' for n,r in enumerate(ch))
            (out/f'{p}_{k//size}.txt').write_text('\n'.join(head).rstrip('\n')+'\n\n'+body+'\n',encoding='utf-8')
        print(p,len(rows),'行',-(-len(rows)//size),'块')
    json.dump({'size':size,'map':mp},open(out/'map.json','w'))
else:
    out=d/'comb'; m=json.load(open(out/'map.json')); size=m['size']
    per=collections.defaultdict(lambda: collections.defaultdict(dict))   # p->g->local idx->item
    miss=collections.Counter()
    for p in 'ABC':
        mp=m['map'][p]
        for f in sorted(glob.glob(str(out/f'out{p}_*.json'))):
            k=int(os.path.basename(f)[5:-5]); items=json.load(open(f,encoding='utf-8'))
            for it in items:
                gi=k*size+it['idx']
                if gi>=len(mp): continue
                g,li=mp[gi]; it=dict(it); it['idx']=li; per[p][g][li]=it
    for g in cand:
        sub=d/'run'/g.replace(':','_')
        n=len(json.load(open(sub/'ctx.json',encoding='utf-8')))
        for p in 'ABC':
            arr=[]
            for i in range(n):
                it=per[p][g].get(i)
                if it is None: miss[p]+=1; it={'idx':i,'char':'無字','conf':'low','both':1,'isname':0,'why':'子会话漏判'}
                arr.append(it)
            # C 路 agg 里 mapC 把 idx 映回：C 路写入 outC.json 的 idx 应是 blindC 的编号（mapC 的位置）
            (sub/f'out{p}.json').write_text(json.dumps(arr,ensure_ascii=False),encoding='utf-8')
    print('漏判',dict(miss))
