import csv,re,sys,json,time
from ctx import ctx
from wiki import api
TAG=re.compile(r'<[^>]+>')
PUNCT=re.compile(r'[\s，。、；：？！「」『』《》（）()［］\[\]〔〕·．,.;:?!"“”‘’—…]')
def clean(s): return PUNCT.sub('',TAG.sub('',s).replace('&quot;','"').replace('&amp;','&'))
def look(vol,cell):
    c=ctx(vol,cell,8)
    if not c: return None
    pre,mid,post=c
    out=[]
    phrases=[('pre',pre[-6:]),('post',post[:6]),('pre',pre[-4:]),('post',post[:4]),('pre',pre[-3:]),('post',post[:3])]
    for side,ph in phrases:
        if len(ph)<3: continue
        r=api(action='query',list='search',srsearch='"%s"'%ph,srnamespace=0,srlimit=5,srwhat='text')
        hits=(r or {}).get('query',{}).get('search',[])
        for h in hits:
            t=clean(h['snippet'].replace('<span class="searchmatch">','').replace('</span>',''))
            i=t.find(ph)
            if i<0: continue
            if side=='pre':
                j=i+len(ph); wc=t[j:j+1]; nb=t[j+1:j+4]; exp=post[:3]
            else:
                j=i-1; wc=t[j:j+1] if j>=0 else ''; nb=t[max(0,j-3):j][::-1]; exp=pre[::-1][:3]
            if not wc: continue
            ok=sum(1 for p,q in zip(nb,exp) if p==q)
            out.append((h['title'],wc,ok,len(nb)))
        if any(o[3]>=2 and o[2]>=2 for o in out): break
    return pre,mid,post,out
if __name__=='__main__':
    rows=[x for x in csv.DictReader(open('/tmp/p01/stats/cells.tsv'),delimiter='\t') if x['pending_reason']=='ref_ocr_diff']
    import pickle
    lists=pickle.load(open('/tmp/p01/lists.pkl','rb'))
    uidx={(v,c['cell']):c.get('u') for v,d in lists.items() for c in d['cells']}
    w=csv.writer(open('witness.tsv','w'),delimiter='\t')
    w.writerow(['vol','cell','u','ref','machine','pre','post','wiki','wikiok','title','n_hits'])
    for x in rows:
        r=look(x['vol'],x['cell'])
        time.sleep(0.4)
        if not r: w.writerow([x['vol'],x['cell'],'',x['ref'],x['top'],'','','','','','nocontext']);continue
        pre,mid,post,out=r
        good=[o for o in out if o[3]>=2 and o[2]>=2] or out
        o=good[0] if good else ('','',0,0)
        w.writerow([x['vol'],x['cell'],uidx.get((x['vol'],x['cell'])),x['ref'],x['top'],pre,post,o[1],f'{o[2]}/{o[3]}',o[0],len(out)])
        sys.stdout.flush()
