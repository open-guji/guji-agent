import json,sys,os,yaml,datetime
f=sys.argv[1]; w=f'work/{f}'; picks=json.load(open(f'picks/{f}.json')); outs=set(json.load(open(f'picks/{f}.outs.json')))
spec=yaml.safe_load(open(f'{f}.yaml')); cl=json.load(open(f'{w}/cl_map.json'))
r3=json.load(open(f'{w}/r3_members.json')) if os.path.exists(f'{w}/r3_members.json') else {}
g={}
b='cluster-'+datetime.date.today().strftime('%Y%m%d')
for c,mem in r3.items():
    p=picks.get(f'{f}/{c}')
    if p in spec['chars']:
        for k in mem:
            if k not in outs: g[k]={'char':p,'u':None,'batch':b,'cluster':f'{f}/{c}'}
for k,c in cl.items():
    if k in g: continue
    p=picks.get(f'{f}/{c}')
    if p in spec['chars'] and k not in outs: g[k]={'char':p,'u':None,'batch':b,'cluster':f'{f}/{c}'}
json.dump(g,open(f'{w}/gold_cluster.json','w'),ensure_ascii=False)
import collections; print(f,dict(collections.Counter(v['char'] for v in g.values())))
