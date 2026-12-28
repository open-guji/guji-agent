# 用外框中点法扫一册所有开：期望 b.x0=xL−60、a.x1=xR+57、缝=中点；与现 crop 比，|Δ缝|>60 或 b.x0/a.x1 差>70 报
import sys,json,re,collections
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from seam_propose import outer
# 用法: seamscan.py <册> <src.json(guji source show --json)> <tif目录> <out.tsv>
vol,srcj,T,outf=sys.argv[1:5]
S=json.load(open(srcj))
rows=collections.OrderedDict()
for p in S['pages']:
    m=re.match(r'(\d{4})([abcd])$',p['seq'])
    if not m or not p.get('ops') or 'crop' not in p['ops'][0]: continue
    rows.setdefault((p['src'].split(':')[1],m.group(1),'ab' if m.group(2) in 'ab' else 'cd'),{})[m.group(2)]=(p['page'],p['seq'],p['ops'][0]['crop'])
out=[]
for (t,leaf,half),d in rows.items():
    ks=sorted(d)
    if len(ks)!=2: continue
    (pa,sa,ca),(pb,sb,cb)=d[ks[0]],d[ks[1]]
    if ca[2]>2000: continue
    xl,xr=outer(f'{T}/{t}',ca[1],ca[1]+ca[3])
    if xl is None or xr is None or xr-xl<3000: out.append((vol,pa,pb,sa,sb,'无外框')+('',)*6); continue
    bx0=xl-60; ax1=xr+57; seam=(bx0+ax1)//2
    dseam=ca[0]-seam; db=cb[0]-bx0; da=ca[0]+ca[2]-ax1
    flag='错位' if abs(dseam)>60 or abs(db)>70 or abs(da)>70 else ''
    out.append((vol,pa,pb,sa,sb,flag,int(xl),int(xr),int(dseam),int(db),int(da),json.dumps([[int(seam),ca[1],int(ax1-seam),ca[3]],[int(bx0),cb[1],int(seam-bx0),cb[3]]])))
open(outf,'w').write('册\t页a\t页b\t序a\t序b\t判定\txL\txR\tΔ缝\tΔb.x0\tΔa.x1\t新crop[a,b]\n'+''.join('\t'.join(map(str,o))+'\n' for o in out))
n=sum(1 for o in out if o[5]=='错位'); z=sum(1 for o in out if o[5]=='无外框')
print(vol,len(out),'开 错位',n,'无外框',z)
