import json,re,sys,glob,collections
D='/home/user/book-text/Book/w/s/u/988g3f0wsu/default'
SRC='claude:GM3-structure'
NUM='一二三四五六七八九十百〇'
juan_re=re.compile(rf'^史記[卷巻][{NUM}]+$')
juan_kz=re.compile(rf'^史記[卷巻][{NUM}]+考[證證]$')
auth_re=re.compile(r'(撰|集解|索.?隠|索.?隐|正.?義)$')
title_re=re.compile(rf'(第[{NUM}]+)$')
def analyse(v):
    ch=json.load(open(f'{D}/{v}.char.json'))
    cols=[]  # (page,ci,cells)
    for pg in ch['pages']:
        for ci,col in enumerate(pg['columns']):
            cols.append((pg['page'],ci,col['cells']))
    def lead(cells):  # leading non-small cells
        out=[]
        for c in cells:
            if c['a'][-1] in 'ab': break
            out.append(c)
        return out
    H=[];B=set();notes=[]
    sect=None  # 'body' or 'kz'
    for i,(pg,ci,cells) in enumerate(cols):
        if not cells: continue
        L=lead(cells); t=''.join(c['c'] for c in L)
        full=''.join(c['c'] for c in cells)
        allbig=len(L)==len(cells)
        if t in('欽定四庫全書','欽定四庫全書史部一') and allbig:
            # 卷首
            nxt=cols[i+1][2] if i+1<len(cols) else []
            nt=''.join(c['c'] for c in lead(nxt))
            if juan_re.match(nt):
                H.append((nxt[0]['u'],'#',nt))
                B.add(cells[-1]['u'] if False else None)
                B.discard(None)
                B.add(('after_col',i)); B.add(('after_col',i+1)); B.add(('strip_col',i)); B.add(('strip_col',i+1))
                j=i+2
                tj=None
                for k in range(i+2,min(i+9,len(cols))):
                    Lk=lead(cols[k][2]); tk=''.join(c['c'] for c in Lk)
                    if re.search(rf'[第苐卷][{NUM}]+.{{0,1}}$',tk) and len(Lk)<=20: tj=k;break
                if tj is None:
                    notes.append((v,pg,'no title found',nt)); tj=i+2
                for k in range(i+2,tj): B.add(('after_col',k)); B.add(('strip_col',k))
                j=tj
                if j<len(cols) and cols[j][2]:
                    Lc=lead(cols[j][2]); lt=''.join(c['c'] for c in Lc)
                    H.append((Lc[0]['u'],'##',lt)); B.add(('after_cell',Lc[-1]['u']))
                sect='body'
            else:
                # preface / appendix title: heading '#', following author-ish lines get a break
                H.append((nxt[0]['u'],'#',nt)); B.add(('after_col',i)); B.add(('after_cell',lead(nxt)[-1]['u']))
                k=i+2
                while k<len(cols) and cols[k][2] and len(lead(cols[k][2]))==len(cols[k][2]) and len(cols[k][2])<=16 and re.search(r'撰|司馬貞|上$|補撰|并注',''.join(c['c'] for c in cols[k][2])):
                    B.add(('after_col',k)); k+=1
        elif juan_kz.match(t) and allbig and ci==0:
            H.append((cells[0]['u'],'##',t)); B.add(('after_col',i)); sect='kz'
        elif juan_re.match(t) and allbig and i>0 and cols[i-1][2] and sect=='body':
            B.add(('after_col',i-1) if False else ('after_col',i)); B.add(('before_col',i)) ; sect='foot'
        elif juan_kz.match(t) and allbig:
            B.add(('after_col',i)); B.add(('before_col',i)); sect='kzfoot'
        elif sect=='kz' and i+1<len(cols):
            # 考證 entry end: short column followed by a column starting a new entry
            n=len(cells)
            if n<len(cols[i-1][2])-3 and allbig is not None and not juan_kz.match(t):
                # last col of an entry: shorter than previous full col
                if cols[i-1][2] and len(cols[i-1][2])>=18: B.add(('after_col',i))

    SUB={'論史例','論注例','論字例','論音例','音字例','發字例','諡法解','列國分野'}
    lastH=None
    hu={u for u,_,_ in H}
    for i,(pg,ci,cells) in enumerate(cols):
        if not cells: continue
        L=lead(cells); t=''.join(c['c'] for c in L); allbig=len(L)==len(cells)
        if not allbig: continue
        if cells[0]['u'] in hu:
            lastH=t; continue
        if t in SUB and v=='42':
            H.append((cells[0]['u'],'##',t)); B.add(('after_col',i)); hu.add(cells[0]['u']); lastH=t
        elif v=='01' and t.startswith('御製') and len(t)<=12 and pg>2:
            H.append((cells[0]['u'],'##',t)); B.add(('after_col',i)); hu.add(cells[0]['u'])
        elif v=='01' and pg==42 and ci==1:
            H.append((cells[0]['u'],'##',t)); B.add(('after_col',i)); hu.add(cells[0]['u'])
        elif v=='01' and 42<=pg<=52: B.add(('after_col',i))
        elif v=='01' and 82<=pg<=137: B.add(('after_col',i))
        elif v=='01' and pg==139 and re.search(r'^總纂官|^總校官|校上$',t): B.add(('after_col',i))
        elif lastH and t==lastH and len(t)>=4 and ci==7: B.add(('after_col',i))
        elif v=='01' and re.search(r'考證$',t) and ci==0 and pg in(76,140):
            H.append((cells[0]['u'],'##',t)); B.add(('after_col',i)); hu.add(cells[0]['u']); lastH=t
        elif v=='42' and t=='補史記' and ci==7: B.add(('after_col',i))
    return ch,cols,H,B,notes
def build(v):
    ch,cols,H,B,notes=analyse(v)
    pu=json.load(open(f'{D}/{v}.punct.json'))
    cellmap={}
    order=[]
    for pg,ci,cells in cols:
        for c in cells: cellmap[c['u']]=(pg,ci,c); order.append(c)
    pos={c['u']:k for k,c in enumerate(order)}
    ents=[]
    brk={}
    def addbreak(u):
        pg,ci,c=cellmap[u]; brk[u]=dict(mark='\n\n',kind='break',pos='after',pre_char=c['c'],anchor=c['a'],source=SRC,u=u)
    strip=set()
    for b in B:
        if b[0]=='strip_col':
            strip.update(c['u'] for c in cols[b[1]][2]); continue
        if b[0]=='after_col':
            cells=cols[b[1]][2]
            if cells: addbreak(cells[-1]['u'])
        elif b[0]=='after_cell': addbreak(b[1])
        elif b[0]=='before_col':
            k=b[1]-1
            while k>=0 and not cols[k][2]: k-=1
            if k>=0: addbreak(cols[k][2][-1]['u'])
    hd=[]
    for u,m,t in H:
        pg,ci,c=cellmap[u]; hd.append(dict(mark=m,kind='heading',pos='before',anchor=c['a'],source=SRC,u=u))
        k=pos[u]
        if k>0: addbreak(order[k-1]['u'])
    for u,m,t in H:
        k=pos[u]
        while True:
            strip.add(order[k]['u'])
            if order[k]['u'] in brk or k+1>=len(order): break
            k+=1
    # last cell must have a break
    addbreak(order[-1]['u'])
    old=[p for p in pu['punctuations'] if p['kind']=='point' and p['u'] not in strip]
    new=old+hd+list(brk.values())
    new.sort(key=lambda p:(pos[p['u']],0 if p['pos']=='before' else 1))
    return pu,new,H,notes,len(brk)
if __name__=='__main__':
    tot=collections.Counter()
    for f in sorted(glob.glob(D+'/[0-9][0-9].char.json')):
        v=f.split('/')[-1][:2]
        pu,new,H,notes,nb=build(v)
        print(v,'headings',len(H),'breaks',nb,[h[2] for h in H if h[1]=='##'][:6],notes[:3])
