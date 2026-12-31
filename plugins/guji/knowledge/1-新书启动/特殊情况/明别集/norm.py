import csv,re,collections
f="/mnt/user-data/uploads/ming-collection/明别集总目录(in).csv"
rd=csv.reader(open(f,encoding='utf-8-sig'));next(rd)
d={'〇':0,'○':0,'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
def num(s):
    s=re.sub(r'[第册頁页\s]','',s)
    if not s: return None
    if all(ch in d for ch in s): return int(''.join(str(d[c]) for c in s))
    try:
        if '百' in s:
            a,b=s.split('百');n=(d[a] if a else 1)*100
            if b:
                if '十' in b:
                    x,y=b.split('十');n+=(d[x] if x else 1)*10+(d[y] if y else 0)
                else:n+=d[b]
            return n
        if '十' in s:
            x,y=s.split('十');return (d[x] if x else 1)*10+(d[y] if y else 0)
    except KeyError:return None
sm={'一':1,'二':2,'三':3,'四':4,'五':5}
out=[];bad=[]
for r in rd:
    r=[x.strip() for x in r]+['']*10
    series,vol,page,id_,title,dyn,author,ed=r[:8]
    if not vol.endswith('册') and page.endswith('册'):
        # shifted: fields vol=edition tail, page=vol...
        bad.append(r[:9]);continue
    s=sm[re.search(r'第(.)[辑輯]',series).group(1)]
    v=num(vol);p=num(page) if page else None
    if v is None:bad.append(r[:9]);continue
    out.append((s,v,p or 0,title,dyn,author,ed,id_))
out.sort(key=lambda x:(x[0],x[1],x[2]))
if __name__=='__main__':
    print(len(out),len(bad))
    for b in bad:print(b)
