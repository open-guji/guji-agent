import json,functools,re
BT='/home/user/open-guji/book-text/Book/v/k/0/995ejelvk0/default/'
@functools.lru_cache(None)
def load(vol):
    d=json.load(open(f'{BT}{int(vol):03d}.char.json'))
    seq=[];idx={}
    for p in d['pages']:
        for col in p['columns']:
            for c in col['cells']:
                idx[c['a']]=len(seq); seq.append((c['a'],c['c'],c.get('u')))
    return seq,idx
def ctx(vol,a,k=8):
    seq,idx=load(vol)
    a=re.sub(r'[ab]$','',a) if a not in idx else a
    i=idx.get(a)
    if i is None: return None
    pre=''.join(x[1] for x in seq[max(0,i-k):i]); post=''.join(x[1] for x in seq[i+1:i+1+k])
    return pre,seq[i][1],post
