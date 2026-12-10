#!/usr/bin/env python3
"""非 agree 列的裁决入口（硬闸：放大复核必须 ≥1 倍原图，不许缩小叠图目视裁；Book 12-10 定）。
做法：对每个待裁列，量每条内部界线 ±6px 内「列中段 60% 宽度」的最大墨占比；>0.25 的线＝可能压笔画（flagged），
对每条 flagged 线出 1 倍原图裁块（上下各 170px，红线＝产物线），拼成 5 块一张给裁决员；未 flagged 的线落在空白间隙，不需目视。
裁决写进 verdict.json：{"册:页:列": {"verdict":"product_ok|product_bad","scale":1,"flagged_checked":[线号…],"note":""}}；
verdict_check() 拒收 scale<1 或漏看 flagged 线的裁决——验收脚本调用它强制。
用法：flag_lines_1x.py --pack <包根/册> --vol 010 --keys 95:8,48:2 --img '<原页图模板>' --out /tmp/x1/ [--exclude 95:8]
局限：只能发现线压笔画，发现不了「线都在空隙但少/多切一格」——字数不一致靠盲标 n 与产物 n 比对（blind_compare 的 count_diff）。"""
import json,sys,argparse,os
sys.path.insert(0,os.path.dirname(__file__))
import geom
import numpy as np
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None
def flagged(g,im):
    W=im.shape[1]; xa=int(W-1-g['x1']); xb=int(W-1-g['x0']); m=int(0.2*(xb-xa)); core=im[:,xa+m:xb-m]<128; fl=[]
    for i,y in enumerate(g['bounds'][1:-1],1):
        y=int(y)
        if y-6>=0 and core[y-6:y+7].mean(1).max()>0.25: fl.append(i)
    return fl
def verdict_check(verdicts,flags):
    bad=[]
    for k,v in verdicts.items():
        if v.get('scale',0)<1: bad.append((k,'scale<1'))
        miss=set(flags.get(k,[]))-set(v.get('flagged_checked',[]))
        if miss: bad.append((k,'漏看 flagged 线 %s'%sorted(miss)))
    return bad
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--pack',required=True); ap.add_argument('--vol',required=True); ap.add_argument('--keys',required=True)
    ap.add_argument('--img',required=True); ap.add_argument('--out',default='x1'); A=ap.parse_args(); os.makedirs(A.out,exist_ok=True)
    items=[]; flags={}
    for k in A.keys.split(','):
        p,c=map(int,k.split(':')); g=geom.load('pack:'+A.pack,A.vol,p)[c]
        pil=Image.open(A.img.format(vol=A.vol,page=p)).convert('RGB'); im=np.array(pil.convert('L')); W=pil.size[0]
        fl=flagged(g,im); flags[f'{A.vol}:{k}']=fl
        for i in fl:
            y=int(g['bounds'][i]); y0=y-170; cr=pil.crop((int(W-1-g['x1']-20),y0,int(W-1-g['x0']+20),y0+340)); d=ImageDraw.Draw(cr)
            for yy in g['bounds']:
                if y0<=yy<=y0+340: d.line([(0,yy-y0),(cr.width,yy-y0)],fill=(255,0,0),width=2)
            items.append((f'{A.vol}:{k}#{i}',cr))
    for n in range(0,len(items),5):
        grp=items[n:n+5]; w=sum(c.width+8 for _,c in grp); sh=Image.new('RGB',(w,354),'white'); x=0; d=ImageDraw.Draw(sh)
        for t,c in grp: sh.paste(c,(x,14)); d.text((x,1),t,fill=(0,0,200)); x+=c.width+8
        sh.save(f'{A.out}/s{n//5+1}.png')
    json.dump(flags,open(f'{A.out}/flags.json','w')); print(len(items),'flagged lines in',len(flags),'columns')
