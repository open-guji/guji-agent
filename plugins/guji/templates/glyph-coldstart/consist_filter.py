#!/usr/bin/env python3
"""一致性过滤（select_cells 之后、盲读闸之前）：同一标签字的候选格彼此形状应一致。
参校本/对位把某格错标成别字（綬↔綴、戍↔成…）时，那格的形状和同字其他格对不上，是离群点。
做法：每格裁出→灰度 32×32→去均值归一→两两余弦；格得分 = 与同字其他格的中位相似度；<--thr 的剔除；
字剩余 <--min-keep 格整字丢弃（样本太少没法互证，缺字更要走形近聚类页）。只靠一致性，不看 cov。
用法：consist_filter.py --sel sel.json --packs <包根> --img '<原页图模板>' --out sel_ok.json [--thr 0.55 --min-keep 4]"""
import json,glob,argparse,collections
import numpy as np
from multiprocessing import Pool
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
ap=argparse.ArgumentParser(); ap.add_argument('--sel',required=True); ap.add_argument('--packs',required=True); ap.add_argument('--img',required=True)
ap.add_argument('--out',default='sel_ok.json'); ap.add_argument('--thr',type=float,default=0.55); ap.add_argument('--min-keep',type=int,default=4)
A=ap.parse_args()
def feat(a):
    (v,p),L=a
    try:
        base=glob.glob(f'{A.packs}/{v}/**/cell_shrink',recursive=True)[0]
        d=json.load(open(f'{base}/p{p:04d}.json'))['char_index']; bx={c['id']:c['bbox_page'] for col in d['columns'] for c in col['chars']}
        im=Image.open(A.img.format(vol=v,page=p)).convert('L'); W=im.size[0]
    except Exception: return []
    out=[]
    for i in L:
        b=bx.get(i)
        if not b: continue
        t=im.crop((int(W-1-b[2]),int(b[1]),int(W-1-b[0]),int(b[3]))).resize((32,32),Image.BILINEAR)
        x=255-np.asarray(t,dtype='float32'); x=x-x.mean(); n=np.linalg.norm(x); out.append((i,(x/n).ravel() if n>0 else None))
    return out
if __name__=='__main__':
    sel=json.load(open(A.sel)); by=collections.defaultdict(list)
    for s in sel: by[(s['vol'],s['page'])].append(s['id'])
    F={}
    with Pool(8) as pool:
        for r in pool.imap_unordered(feat,list(by.items()),chunksize=4):
            for i,x in r:
                if x is not None: F[i]=x
    byc=collections.defaultdict(list)
    for s in sel:
        if s['id'] in F: byc[s['ch']].append(s)
    ok=[]; st=collections.Counter()
    for ch,L in byc.items():
        if len(L)<A.min_keep: st['字样本少']+=1; continue
        keep=L
        for _ in range(3):                       # 迭代剔除离群
            M=np.stack([F[s['id']] for s in keep]); S=M@M.T; np.fill_diagonal(S,np.nan)
            sc=np.nanmedian(S,axis=1); k2=[s for s,c in zip(keep,sc) if c>=A.thr]
            if len(k2)==len(keep): break
            keep=k2
            if len(keep)<A.min_keep: break
        if len(keep)<A.min_keep: st['整字丢弃']+=1; continue
        st['剔格']+=len(L)-len(keep); ok+=keep; st['字保留']+=1
    json.dump(ok,open(A.out,'w'),ensure_ascii=False); print(dict(st),len(ok),'cells kept of',len(sel))
