import json,sys
D='/home/user/open-guji/book-text/Book/v/k/0/995ejelvk0/default/'
L=json.load(open('/home/user/ai-team/domain/GM/QTW/天夭-52格-1209.json'))['cells']
out=[]
cache={}
for c in L:
    v=c['册'];u=c['u']
    if v not in cache:
        d=json.load(open(D+v+'.char.json'));seq=[]
        for p in d['pages']:
            for col in p['columns']:
                for ce in col['cells']: seq.append(ce)
        cache[v]=seq
    seq=cache[v]
    i=[k for k,x in enumerate(seq) if x['u']==u]
    if not i: print('MISSING',v,u);continue
    i=i[0]
    left=''.join(x['c'] for x in seq[max(0,i-25):i]);right=''.join(x['c'] for x in seq[i+1:i+26])
    out.append(dict(册=v,u=u,页列格=c['页列格'],成员=c['成员'],机器首选=c['机器首选'],现字=seq[i]['c'],左=left,右=right))
json.dump(out,open('ctx.json','w'),ensure_ascii=False,indent=0)
for k,o in enumerate(out): print(k,o['册'],o['u'],o['左']+'【？】'+o['右'])
