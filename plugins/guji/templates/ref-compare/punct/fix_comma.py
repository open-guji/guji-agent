import json,collections
from lib import *
tot=0;vols=[]
for v in range(1,43):
    cells,pm,p=load_ours(v)
    note={c['u']:c['note'] for c in cells}
    P=p['punctuations'];out=[];i=0;n=0
    while i<len(P):
        e=P[i]
        if e['pos']=='after' and e['mark']=='，' and note.get(e['u']):
            j=i+1;qs=[]
            while j<len(P) and P[j]['u']==e['u'] and P[j]['pos']=='after' and P[j]['mark'] in '」』': qs.append(P[j]);j+=1
            if qs:
                out+=qs+[e];n+=1;i=j;continue
        out.append(e);i+=1
    if n:
        p['punctuations']=out
        open(f'{BT}/{v:02d}.punct.json','w',encoding='utf8').write(dump_punct(p));vols.append(v);tot+=n
print(tot,len(vols))
