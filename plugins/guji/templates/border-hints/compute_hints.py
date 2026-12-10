#!/usr/bin/env python3
"""粗上框条 → hline_hints.top 自动计算（SGW 全上古文 12 册验证：偏相页 0 回退）。
症状：版心上框是一条粗黑条（>=40px 厚）时，border_detect 把上线抓在条的上缘/中间，整列首格错相。
做法：在页面中段 20%-80% 宽度上取横向墨密度，找「厚度>=40px、墨密度>0.35、且盖住当前 top 线」的连续行带，
hint.top = 带下缘 + 18（"框内缘"约定：左上原点像素，页宽中点处的 y）。
用法：compute_hints.py --packs <包根,内含 <册>/**/border_detect> --img '<原页图模板,{vol}/{page}>' --vols 001,002 --out hints.json
配套：apply_hints.py 写进册配置 yaml。只对命中的页给 hint，其余不动。"""
import json,glob,os,argparse
import numpy as np
from multiprocessing import Pool
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
A=None
def work(a):
    v,f=a; p=int(os.path.basename(f)[1:5])
    try:
        d=json.load(open(f)); d=d.get('border_detect',d); b=d.get('borders',d)
        W=b['width']; t=b['top']; ytop=t['y_at_right']+t['slope']*W/2
        im=np.array(Image.open(A.img.format(vol=v,page=p)).convert('L'))
    except Exception: return v,p,None
    ink=(im[:,int(W*0.2):int(W*0.8)]<128).mean(1)
    y0=max(0,int(ytop)-160); y1=min(im.shape[0],int(ytop)+200); runs=[];s=None
    for y in range(y0,y1):
        if ink[y]>A.dens:
            if s is None: s=y
        elif s is not None: runs.append((s,y-1)); s=None
    for a_,e in runs:
        if e-a_+1>=A.minthick and a_-70<=ytop<=e+10: return v,p,int(e)+A.pad
    # 近处没找到：border_detect 上线可能落在默认位（如 516），而页因扫描位移上框条在很远处（SGW 006：条在 1500+，
    # 首格整体错位、每列少切 4 格、整页对位锚不上）。放宽到页上部整段（200–2600）找第一条够粗够黑的条
    s=None
    for y in range(200,min(im.shape[0],A.wide_to)):
        if ink[y]>A.dens:
            if s is None: s=y
        elif s is not None:
            if y-s>=A.minthick: return v,p,int(y-1)+A.pad
            s=None
    return v,p,None
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--packs',required=True); ap.add_argument('--img',required=True)
    ap.add_argument('--vols',required=True); ap.add_argument('--out',default='hints.json')
    ap.add_argument('--dens',type=float,default=0.35); ap.add_argument('--minthick',type=int,default=40); ap.add_argument('--pad',type=int,default=18); ap.add_argument('--wide-to',dest='wide_to',type=int,default=2600); ap.add_argument('--outlier',type=int,default=150)
    A=ap.parse_args(); jobs=[]
    for v in A.vols.split(','):
        base=glob.glob(f'{A.packs}/{v}/**/border_detect',recursive=True)[0]
        jobs+=[(v,f) for f in sorted(glob.glob(base+'/p*.json'))]
    out={}
    with Pool(8) as pool:
        for v,p,h in pool.imap_unordered(work,jobs,chunksize=8):
            out.setdefault(v,{})
            if h: out[v][p]=h
    # 自检：算出的条位置离册内中位数太远的页（缺省 >150px）列出来，人工核（封面、目录、真有抬头的页也会落在这里）
    import statistics
    check={}
    for v,x in out.items():
        if len(x)>=5:
            med=statistics.median(x.values()); check[v]={p:h for p,h in x.items() if abs(h-med)>A.outlier}
    json.dump(out,open(A.out,'w')); print({v:len(x) for v,x in sorted(out.items())})
    for v,c in sorted(check.items()):
        if c: print('须人工核（离册内中位数>%dpx）'%A.outlier,v,dict(sorted(c.items())))
