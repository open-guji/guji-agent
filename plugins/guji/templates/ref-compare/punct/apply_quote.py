import pickle,json,collections
from lib import *
recs=pickle.load(open('out/diffs.pkl','rb'))
sel=[r for r in recs if r['note'] and r['oq']=='' and r['wq']]
byv=collections.defaultdict(list)
for r in sel: byv[r['v']].append(r)
tot=kept=0
for v,rs in sorted(byv.items()):
    cells,pm,p=load_ours(v); uidx={c['u']:k for k,c in enumerate(cells)}
    P=p['punctuations']
    adds={}  # (cellidx,'a'|'b',order)->entry
    for r in rs:
        i=r['i'];c=cells[i];c2=cells[i+1]
        for ch in r['wq']:
            if ch in '」』': adds[(i,1,len(adds))]=dict(mark=ch,kind='point',pos='after',pre_char=c['c'],anchor=c['a'],u=c['u'])
            else: adds[(i+1,0,len(adds))]=dict(mark=ch,kind='point',pos='before',pre_char=c2['c'],anchor=c2['a'],u=c2['u'])
    # sequence of all quote marks in reading order: existing + added; validate by stack, drop unmatched added
    items=[]  # (cellidx, phase, order, entry, added)
    for e in P:
        if e['mark'] in QUOTE: items.append((uidx.get(e['u'],-1),0 if e['pos']=='before' else 1,0,e,False))
    for (ci,ph,o),e in adds.items(): items.append((ci,ph,o,e,True))
    items.sort(key=lambda x:(x[0],x[1],x[2]))
    # closes after opens within same cell? phase 0=before char, 1=after char: ok
    pair={'」':'「','』':'『'}
    stack=[];drop=set()
    for k,(ci,ph,o,e,ad) in enumerate(items):
        m=e['mark']
        if m in '「『': stack.append(k)
        else:
            if stack and items[stack[-1]][3]['mark']==pair[m]: stack.pop()
            else: 
                if ad: drop.add(k)
                # unmatched existing close: ignore
    for k in stack:
        if items[k][4]: drop.add(k)
    # drop partner of dropped added? only unmatched dropped; leftover opens handled above
    newE=[items[k][3] for k in range(len(items)) if items[k][4] and k not in drop]
    tot+=len(adds);kept+=len(newE)
    for e in newE:
        ki=uidx[e['u']];pos=len(P)
        for k,x in enumerate(P):
            kk=uidx.get(x['u'],-1)
            if kk>ki or (kk==ki and e['pos']=='after' and x['pos']=='after' and x['mark'] in '」』' and False): pos=k;break
            if kk==ki and e['pos']=='before' and x['pos']=='after': pos=k;break
        P.insert(pos,e)
    open(f'{BT}/{v:02d}.punct.json','w',encoding='utf8').write(dump_punct(p))
print(tot,kept)
