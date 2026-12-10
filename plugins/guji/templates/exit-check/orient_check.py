#!/usr/bin/env python3
"""整页横置自检：读各册原页图宽高（只读文件头），与册内多数页方向不一致的页列出来（疑整页横置、需 `guji source replace` 转正）。
竖排古籍页应为竖幅（高>宽）；宽>高的页多半是横置（SGW 006 p34、p48：页图顺时针转了 90°，切分后每列字数不对、整页放不出）。
也可能是跨页双开图或封面，列出后须看图定（转正前先看缩略图，试两个方向）。
用法：orient_check.py <图目录模板，含{vol}> --vols 001,002 [--out orient.json]"""
import sys,glob,os,json,argparse,collections
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
ap=argparse.ArgumentParser(); ap.add_argument('img'); ap.add_argument('--vols',required=True); ap.add_argument('--out',default='orient.json')
A=ap.parse_args(); out={}
for v in A.vols.split(','):
    d=A.img.format(vol=v); sz={}
    for f in glob.glob(d+'/*.png')+glob.glob(d+'/*.jpg'):
        try:
            with Image.open(f) as im: sz[int(os.path.splitext(os.path.basename(f))[0])]=im.size
        except Exception: pass
    if not sz: continue
    vert=sum(1 for w,h in sz.values() if h>w); maj_vert=vert>=len(sz)/2
    odd=sorted(p for p,(w,h) in sz.items() if (h>w)!=maj_vert)
    out[v]=dict(pages=len(sz),majority='竖' if maj_vert else '横',odd=odd,sizes={p:sz[p] for p in odd[:20]})
    print(v,'共',len(sz),'页，多数',out[v]['majority'],'幅；方向不同的页:',odd)
json.dump(out,open(A.out,'w'),ensure_ascii=False)
