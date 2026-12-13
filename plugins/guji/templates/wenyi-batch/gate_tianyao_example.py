import json,glob,collections
A="""0 天 m 0|1 夭 m 0|2 天 m 1|3 天 h 0|4 夭 h 0|5 夭 h 0|6 天 h 0|7 夭 h 0|8 夭 h 0|9 夭 h 0|10 天 m 1|11 天 h 0|12 天 m 0|13 天 m 0|14 天 h 0|15 夭 m 0|16 夭 h 0|17 夭 m 0|18 天 h 0|19 夭 h 0|20 夭 m 0|21 夭 h 0|22 夭 l 1|23 夭 h 0|24 天 h 0|25 夭 h 0|26 天 h 0|27 天 h 0|28 天 h 0|29 夭 h 0|30 天 h 0|31 夭 h 0|32 夭 h 0|33 夭 h 0|34 夭 h 0|35 夭 h 0|36 夭 h 0|37 夭 h 0|38 天 h 0|39 天 h 0|40 夭 m 0|41 天 m 0|42 天 h 0|43 夭 h 0|44 夭 h 0|45 夭 h 0|46 天 h 0|47 夭 h 0|48 夭 h 0|49 夭 h 0|50 夭 h 0|51 夭 h 0"""
B="""0 天 l 1|1 夭 l 1|2 天 m 1|3 天 m 1|4 夭 h 0|5 夭 h 0|6 天 h 0|7 夭 h 0|8 夭 m 0|9 夭 h 0|10 天 m 1|11 天 h 0|12 天 m 0|13 天 m 0|14 天 h 0|15 夭 h 0|16 夭 h 0|17 夭 m 0|18 天 h 0|19 夭 h 0|20 夭 h 0|21 夭 h 0|22 夭 l 1|23 夭 h 0|24 天 h 0|25 夭 m 0|26 天 h 0|27 天 m 0|28 天 h 0|29 夭 h 0|30 天 h 0|31 夭 h 0|32 夭 h 0|33 夭 h 0|34 夭 h 0|35 夭 h 0|36 夭 h 0|37 夭 h 0|38 天 m 1|39 天 h 0|40 夭 h 0|41 天 l 1|42 天 m 0|43 夭 m 0|44 夭 h 0|45 夭 h 0|46 天 m 0|47 夭 h 0|48 夭 h 0|49 夭 h 0|50 夭 h 0|51 夭 h 0"""
def P(s): return {int(x.split()[0]):x.split()[1:] for x in s.split('|')}
A=P(A);B=P(B)
ctx=json.load(open('ctx.json'));L=json.load(open('/home/user/ai-team/domain/GM/QTW/天夭-52格-1209.json'))['cells']
ref={}
for f in glob.glob('p[0-9]*.json'):
    for c in json.load(open(f))['cells']: ref[c['u']]=(c.get('refc'),c.get('pending_reason'))
rows=[]
for k,c in enumerate(L):
    a,b=A[k],B[k]
    same=a[0]==b[0] and a[1]=='h' and b[1]=='h' and a[2]=='0' and b[2]=='0'
    r=ref.get(c['u'],(None,None))
    ai=a[0]
    tier='B' if same and (ai==c['机器首选'] or ai==r[0]) else ('G' if same else '-')
    rows.append(dict(k=k,册=c['册'],u=c['u'],cell=c['页列格'],ai=ai if same else '',A=a,B=b,machine=c['机器首选'],ref=r[0],tier=tier,reason=r[1]))
print(collections.Counter(x['tier'] for x in rows))
for x in rows: print(x['k'],x['册'],x['u'],x['cell'],x['ai'],''.join(x['A']),''.join(x['B']),'机',x['machine'],'参',x['ref'],x['tier'],x['reason'])
json.dump(rows,open('gate.json','w'),ensure_ascii=False)
