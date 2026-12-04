import pickle,json,collections,sys
from lib import *
T=pickle.load(open('out/T1.pkl','rb'))
sel=[r for r in T if r['run'][0]+r['run'][1]+1>=16 and r['wt'] in ('，','。')]
byv=collections.defaultdict(list)
for r in sel: byv[r['v']].append(r)
log=[]
for v,rs in sorted(byv.items()):
    cells,pm,p=load_ours(v)
    path=f'{BT}/{v:02d}.punct.json'
    uidx={c['u']:k for k,c in enumerate(cells)}
    P=p['punctuations']
    # index of each entry by cell idx
    for r in sorted(rs,key=lambda r:r['i']):
        c=cells[r['i']]
        ent=dict(mark=r['wt'],kind='point',pos='after',pre_char=c['c'],anchor=c['a'],u=c['u'])
        # insertion position
        pos=None
        for k,e in enumerate(P):
            ki=uidx.get(e['u'],-1)
            if ki>r['i'] or (ki==r['i'] and e['pos']=='after' and e['mark'] in QUOTE and e['mark'] in '」』'):
                pos=k;break
        if pos is None: pos=len(P)
        P.insert(pos,ent)
        log.append((v,c['u'],r['wt']))
    open(path,'w',encoding='utf8').write(dump_punct(p))
    pickle.dump(p,open(f'/tmp/p{v}.pkl','wb'))
print(len(log))
