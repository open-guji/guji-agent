#!/usr/bin/env python3
"""列线贴谷（保守版，比 vline_auto 的 DP 稳）：把现有每条列线在 ±0.22 pitch 内吸附到墨投影最低处，并统计「列墨质心偏移≥0.1 列宽」的列数前后对比。
用法：vline_snap.py <册> <pitch>（路径写死为 SGW 工作目录，换书先改常量）。SGW 001 实测：偏移列 536→472/1729，判别力弱（质心指标未校准），不能单独作为放行依据；等 CV2 的校准判据。"""
import sys,json,glob,os,numpy as np
sys.path.insert(0,'/home/user/open-guji/guji-agent/plugins/guji/templates/border-hints')
import vline_auto as V
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def prof(img,top,bot):
    im=np.array(Image.open(img).convert('L')); y0=int(top+0.12*(bot-top)); y1=int(bot-0.12*(bot-top))
    return np.convolve(((im[y0:y1,:]<128).mean(0))[::-1],np.ones(9)/9,'same')   # 下标=离右缘距离
def snap(xs,s,pitch,rad=0.22):
    out=[]
    for x in sorted(int(y) for y in xs):
        a=int(x-rad*pitch); b=int(x+rad*pitch); a=max(0,a); b=min(len(s)-1,b)
        out.append(a+int(np.argmin(s[a:b+1])))
    return out
def offsets(xs,s):
    """每列墨 x 质心相对列中心的偏移（占列宽）"""
    xs=sorted(int(x) for x in xs); r=[]
    for a,b in zip(xs,xs[1:]):
        seg=s[a:b]; 
        if seg.sum()<=0: continue
        c=(np.arange(a,b)*seg).sum()/seg.sum(); r.append(abs(c-(a+b)/2)/(b-a))
    return r
if __name__=='__main__':
    v=sys.argv[1]; pitch=float(sys.argv[2]); res={}; n0=n1=tot=0; pages=[]
    for f in sorted(glob.glob(f'/home/user/pk44h/{v}/border_detect/p*.json')):
        p=int(os.path.basename(f)[1:5])
        if p<44: continue
        try:
            xs,t,b,W=V.existing('/home/user/pk44h',v,p); s=prof(f'/home/user/98y4ks162q-quan-shang-gu-wen/data_full/{v}/{p}.png',t,b)
        except Exception: continue
        o0=offsets(xs,s); sx=snap(xs,s,pitch); o1=offsets(sx,s)
        bad0=sum(x>=0.1 for x in o0); bad1=sum(x>=0.1 for x in o1); n0+=bad0; n1+=bad1; tot+=len(o0)
        if bad0>bad1 and bad0>=2: res[p]=[int(x) for x in sx]; pages.append((p,bad0,bad1))
    print(v,'columns',tot,'offset>=0.1 before',n0,'after',n1,'pages to override',len(res)); print(pages[:15])
    json.dump(res,open(f'/tmp/vlsnap_{v}.json','w'))
