#!/usr/bin/env python3
"""偏列页：按墨投影谷自动算 border_detect.vline_overrides（右上原点 x，升序＝右→左；整串 ncol+1 条）。
原理：版心内取中 76% 高度的纵向墨密度，平滑后在「首线位置 × 等间距(±15% pitch) 链」里 DP 选总谷值最小的 ncol+1 条线。
只对「坏页」给覆盖：--pages 指定，或 --auto 时现有列线与谷解的平均偏差 > --thr×pitch 才算坏页。
注意：有整列钉的页不要改列线（列号会移位，见 pitfalls「改列线要重钉」）；改完必须云端重跑 + 同种子盲样复测，无回退才铺开。
用法：vline_auto.py --packs <包根> --img '<原页图模板>' --vol 001 --pitch 236 --ncol 13 (--pages 76,84 | --auto) --out vl_001.json
      vline_auto.py --apply vl_001.json --vol 001 --books <册配置目录>     # 写进册 yaml（合并已有）
pitch/ncol 取自本书版式（SGW：236px、13 列）；无法给出时先量，不要照搬。"""
import json,glob,os,re,sys,argparse
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def existing(packs,v,p):
    f=glob.glob(f'{packs}/{v}/**/border_detect/p{p:04d}.json',recursive=True)[0]
    b=json.load(open(f)); b=b.get('border_detect',b); b=b.get('borders',b)
    xs=[x if not isinstance(x,dict) else x.get('x_at_top',x.get('x')) for x in b['verticals']]
    return xs,b['top']['y_at_right'],b['bottom']['y_at_right'],b['width']
def solve(imgp,top,bot,W,pitch,ncol,start_max=0.35):
    im=np.array(Image.open(imgp).convert('L')); y0=int(top+0.12*(bot-top)); y1=int(bot-0.12*(bot-top))
    s=np.convolve(((im[y0:y1,:]<128).mean(0))[::-1],np.ones(9)/9,'same')   # 下标＝离右缘距离
    lo,hi=int(0.85*pitch),int(1.15*pitch); best=None
    cs=np.concatenate([[0],np.cumsum(s)]); med=float(np.median(s[s>0.02])) if (s>0.02).any() else 0.1
    def span_pen(a,b):          # 两线之间应是有字的列：平均墨密度太低＝落在空白边缘，重罚
        m=(cs[b]-cs[a])/max(1,b-a); return 0 if m>=0.5*med else 5.0
    for x0 in range(100,int(W*start_max)):
        tot=s[x0]; x=x0; xs=[x0]; ok=True
        for _ in range(ncol):
            seg=s[x+lo:x+hi+1]
            if seg.size==0: ok=False;break
            j=int(np.argmin([s[x+lo+k]+span_pen(x,x+lo+k) for k in range(seg.size)])); nx=x+lo+j
            tot+=s[nx]+span_pen(x,nx); x=nx; xs.append(x)
        if ok and (best is None or tot<best[0]): best=(tot,xs)
    return best[1] if best else None
def apply(vl,v,books):
    import yaml
    f=f'{books}/{v}.yaml'; s=open(f,encoding='utf-8').read(); ex={}
    cur=yaml.safe_load(s)['params']['border_detect'].get('vline_overrides') or {}
    if cur:
        s=re.sub(r'vline_overrides: \{(?:[^{}]|\{[^{}]*\}|\[[^\]]*\])*\}, ?','',s,count=1)
    new={**{int(k):x for k,x in cur.items()},**{int(k):x for k,x in vl.items()}}
    body=', '.join(f'{p}: [{", ".join(str(x) for x in xs)}]' for p,xs in sorted(new.items()))
    n=re.subn(r'^(  border_detect: \{.*?)\}(\s*)$',lambda m:m.group(1)+', vline_overrides: {'+body+'}}'+m.group(2),s,count=1,flags=re.M)
    assert n[1]==1; y=yaml.safe_load(n[0])['params']['border_detect']['vline_overrides']; assert len(y)==len(new)
    open(f,'w',encoding='utf-8').write(n[0]); print(v,len(new),'pages written')
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--vol',required=True)
    ap.add_argument('--packs'); ap.add_argument('--img'); ap.add_argument('--pitch',type=float); ap.add_argument('--ncol',type=int)
    ap.add_argument('--pages'); ap.add_argument('--auto',action='store_true'); ap.add_argument('--thr',type=float,default=0.15)
    ap.add_argument('--out'); ap.add_argument('--apply'); ap.add_argument('--books')
    A=ap.parse_args()
    if A.apply: apply(json.load(open(A.apply)),A.vol,A.books); sys.exit()
    v=A.vol; res={}; pages=[int(x) for x in A.pages.split(',')] if A.pages else sorted(int(os.path.basename(f)[1:5]) for f in glob.glob(f'{A.packs}/{v}/**/border_detect/p*.json',recursive=True))
    for p in pages:
        try: xs,top,bot,W=existing(A.packs,v,p); sol=solve(A.img.format(vol=v,page=p),top,bot,W,A.pitch,A.ncol)
        except Exception as e: continue
        if not sol or len(sol)!=len(xs): continue
        d=float(np.mean([abs(a-b) for a,b in zip(sorted(xs),sol)]))/A.pitch
        if A.pages or d>A.thr: res[p]=[int(x) for x in sol]; print(v,p,'mean dev %.2f pitch'%d)
    json.dump(res,open(A.out or f'vl_{v}.json','w')); print(len(res),'pages')
