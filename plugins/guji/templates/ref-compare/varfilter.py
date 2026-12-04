import json,collections,unicodedata
from opencc import OpenCC
cc=OpenCC('t2s');cs=OpenCC('s2t')
CF='/home/user/open-guji/open-guji-cv/config/'
edges=collections.defaultdict(set)
def add(a,b):
    if a and b and a!=b: edges[a].add(b);edges[b].add(a)
for f in ['dicts/variants.tsv','dicts/variants.auto.tsv','charset/variants.tsv','dicts/variants.pairkind.tsv']:
    for l in open(CF+f,encoding='utf-8'):
        if l.startswith('#') or not l.strip():continue
        p=l.rstrip('\n').split('\t')
        if f.endswith('pairkind.tsv') and len(p)>2 and p[2]!='V':continue
        if len(p)>=2:add(p[0][:1],p[1][:1])
vj=json.load(open(CF+'variants/variants.json'))
for a,d in vj['pairs'].items():
    for b in d: add(a[:1],b[:1])
def norm_set(c):
    s={c,cc.convert(c)[:1],cs.convert(c)[:1],unicodedata.normalize('NFKC',c)[:1]}
    return s
def related(a,b):
    A=norm_set(a);Bs=norm_set(b)
    if A&Bs:return True
    for x in A:
        for y in Bs:
            if y in edges[x]:return True
            if edges[x]&edges[y]:return True
    return False
