import csv,re,collections,sys
sys.path.insert(0,'/tmp/w')
from norm import num,sm
f="/mnt/user-data/uploads/ming-collection/明别集总目录(in).csv"
rd=csv.reader(open(f,encoding='utf-8-sig'));next(rd)
out=[];flag=[]
last=None
for r in rd:
    r=[x.strip() for x in r]+['']*10
    series=r[0];s=sm[re.search(r'第(.)[辑輯]',series).group(1)]
    cells=r[1:]
    txt=''.join(cells)
    mv=re.search(r'第([〇○零一二三四五六七八九十百]+)册',''.join(cells[:2]+cells[7:9])) or re.search(r'第([〇○零一二三四五六七八九十百]+)册',txt)
    mp=re.search(r'第([〇○零一二三四五六七八九十百]+)頁',txt)
    id_,title,dyn,author,ed=cells[2],cells[3],cells[4],cells[5],cells[6]
    ok=r[1].endswith('册') and r[1].startswith('第')
    if ok:
        v=num(r[1]);p=num(r[2]) if r[2] else 0
        rec=dict(s=s,v=v,p=p,title=title,dyn=dyn,author=author,ed=ed,id=id_,flag='')
    else:
        v=num(mv.group(1)+'册') if mv else None
        p=num(mp.group(1)+'頁') if mp else 0
        rec=dict(s=s,v=v,p=p,title=title,dyn=dyn,author=author,ed=ed,id=id_,flag='csv错位:'+'|'.join(cells[:9]))
        if title.startswith('第') and '册' in title: rec['flag']+=''
    out.append(rec)
if __name__=='__main__':
    n=sum(1 for o in out if o['flag']);nov=sum(1 for o in out if o['v'] is None)
    print(len(out),n,nov)
