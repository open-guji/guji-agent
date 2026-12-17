import sys,re,json,glob
sys.path.insert(0,'/home/user/work')
from stageA import *
from rapidfuzz.distance import Levenshtein
NUMV={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'〇':0}
def cn2int(s):
    if '百' in s:
        a,b=s.split('百',1); h=NUMV.get(a,1) if a else 1; return h*100+cn2int(b) if b else h*100
    if '十' in s:
        a,b=s.split('十',1); t=NUMV[a] if a else 1; return t*10+(NUMV[b] if b else 0)
    n=0
    for ch in s: n=n*10+NUMV[ch]
    return n
CJK=re.compile(r'[\u3400-\u9fff\U00020000-\U0003134f\uf900-\ufaff〇]')
def clean_wiki(t):
    t=re.sub(r'<ref[^>]*?/>','',t); t=re.sub(r'<ref[^>]*>.*?</ref>','',t,flags=re.S)
    t=re.sub(r'<div[^>]*>.*?</div>','',t,flags=re.S)
    t=re.sub(r'<!--.*?-->','',t,flags=re.S)
    t=re.sub(r'\{\{header2.*?\n\}\}','',t,flags=re.S)
    for _ in range(6):
        t=re.sub(r'\{\{(?:注意|textquality|wikipedia|專名|Wikipedia)[^{}]*\}\}','',t)
        t=re.sub(r'\{\{[^{}|]*\|([^{}]*)\}\}',lambda m:m.group(1).split('|')[-1],t)
    t=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',t)
    t=re.sub(r'^=+[^=\n]+=+\s*$','',t,flags=re.M)
    t=t.split('==校勘記==')[0]
    return t
def wiki_paras(n):
    t=clean_wiki(open(f'/home/user/work/wiki/w{n:03d}.txt').read())
    paras=[''.join(CJK.findall(p)) for p in re.split(r'\n\s*\n',t)]
    return [p for p in paras if p]
def juan_ranges(v):
    """return list of (juan_no, [cells of 正文 in 卷 body])"""
    ch=json.load(open(f'{D}/{v}.char.json'))
    cols=[]
    for pg in ch['pages']:
        for col in pg['columns']: cols.append(col['cells'])
    res=[];cur=None
    for i,cells in enumerate(cols):
        if not cells: continue
        t=''.join(c['c'] for c in cells)
        small=any(c['a'][-1] in 'ab' for c in cells)
        if t=='欽定四庫全書' and i+1<len(cols):
            nt=''.join(c['c'] for c in cols[i+1])
            m=re.match(rf'^史記[卷巻]([{NUM}]+)$',nt)
            if cur: res.append(cur); cur=None
            if m: cur=[cn2int(m.group(1)),[],i+2]
            continue
        if cur is None: continue
        if i<cur[2]: continue
        if not small and re.match(rf'^史記[卷巻][{NUM}]+(考[證證])?$',t):
            res.append(cur); cur=None; continue
        if i<cur[2]+0: continue
        cur[1].append(cells)
    if cur: res.append(cur)
    return res
def paragraph_breaks(v):
    """return set of u of cells BEFORE which a new paragraph starts (i.e. break after the preceding cell), plus stats"""
    out={}; stats=[]
    for n,colsl,_ in juan_ranges(v):
        try: P=wiki_paras(n)
        except FileNotFoundError: stats.append((n,'nowiki'));continue
        # skip header lines in ours: cells until first column ending title (第N)
        cells=[c for col in colsl for c in col]
        # drop leading author/title columns (those fully big & short)
        k=0
        for kk in range(min(8,len(colsl))):
            tk=''.join(c['c'] for c in colsl[kk])
            if re.search(rf'[第苐卷][{NUM}]+.{{0,1}}$',tk) and len(tk)<=20: k=kk+1;break
        body=[c for col in colsl[k:] for c in col]
        big=[c for c in body if c['a'][-1] not in 'ab']
        ours=''.join(c['c'] for c in big)
        wiki=''.join(P)
        starts=[];pos=0
        for p in P: starts.append(pos); pos+=len(p)
        ops=Levenshtein.opcodes(wiki,ours)
        # map wiki index -> ours index
        import bisect
        OP=[(o.tag,o.src_start,o.src_end,o.dest_start,o.dest_end) if hasattr(o,'tag') else tuple(o) for o in ops]
        A0=[o[1] for o in OP]
        def mapidx(i):
            k=bisect.bisect_right(A0,i)-1
            while k>=0:
                tag,a0,a1,b0,b1=OP[k]
                if a0<=i<a1 or (a0==a1==i and tag=='insert'):
                    if tag=='equal': return b0+(i-a0),True
                    if tag=='replace' and (a1-a0)<=8 and abs((b1-b0)-(a1-a0))<=3: return b0+min(i-a0,max(b1-b0-1,0)),False
                    return None,False
                if a1<=i and a0<a1: break
                k-=1
            return None,False
        ratio=1-Levenshtein.distance(wiki,ours)/max(len(wiki),len(ours),1)
        if ratio<0.75:
            stats.append((n,len(P),0,len(wiki),len(ours),round(ratio,3),'skipped-low'));continue
        got=0;cnt=0
        for s in starts[1:]:
            j,exact=mapidx(s)
            if j is None or j>=len(big) or j==0: continue
            # require local agreement: next 4 chars equal
            if exact and wiki[s:s+3]!=ours[j:j+3] and False: continue
            u=big[j]['u']; out[u]=n; got+=1
        stats.append((n,len(P),got,len(wiki),len(ours),round(1-Levenshtein.distance(wiki,ours)/max(len(wiki),len(ours),1),3)))
    return out,stats
if __name__=='__main__':
    v=sys.argv[1]
    out,st=paragraph_breaks(v)
    for s in st:print(s)
