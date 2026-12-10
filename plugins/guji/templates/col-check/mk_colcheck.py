#!/usr/bin/env python3
"""切分验收抽样（col_check 的 items.jsonl）：按层随机抽整列，叠切分格框所需的列图与格框。
用法：mk_colcheck.py --packs DIR --imgs DIR --vols 01,02,10,25 --seed 1210 --n 100 --jz 40 --out DIR [--exclude 旧样本.json ...]
  DIR/packs/<册>/row_segment/pNNNN.json   （guji products pack fetch <册> --label … --root DIR/packs 取回；注意落在 <root>/<册>/ 下）
  DIR/imgs/<册>/<页>.png                  原图
输出 out/items.jsonl、out/sample.json（种子、层、id，进书仓 经验/实验记录/）、out/cols/*.png。
坐标：cv 的 x 是离页面右缘的距离，叠框用 W−x；画切分格（row_segment.quad_page），不是缩框；跳过 blank 格。
出页：guji review-pages build col_check --items out/items.jsonl --book <书ID> --out page.html，再 regroup_screens.py 改每屏 12 列。
叠图先拿一页正常页自检再发人。"""
import json,glob,random,os,argparse
from PIL import Image
ap=argparse.ArgumentParser()
ap.add_argument('--packs',required=True);ap.add_argument('--imgs',required=True);ap.add_argument('--vols',required=True)
ap.add_argument('--seed',type=int,required=True);ap.add_argument('--n',type=int,default=100);ap.add_argument('--jz',type=int,default=40,help='夹注层列数')
ap.add_argument('--out',required=True);ap.add_argument('--exclude',nargs='*',default=[],help='旧 sample.json：已抽过的列不再抽')
a=ap.parse_args()
random.seed(a.seed)
ex=set()
for f in a.exclude: ex|=set(json.load(open(f))['ids'])
cols=[]
for v in a.vols.split(','):
    for f in sorted(glob.glob(f'{a.packs}/{v}/row_segment/p*.json')):
        pg=int(os.path.basename(f)[1:5])
        for c in json.load(open(f))['cells']['columns']:
            cells=[ce for ce in c['cells'] if ce['kind']!='blank' and ce.get('quad_page')]
            if len(cells)<3 or f"{v}:{pg}:{c['col']}" in ex: continue
            cols.append((v,pg,c['col'],any(str(ce['kind']).startswith('jiazhu') for ce in cells),c['cells']))
body=[c for c in cols if not c[3]]; jz=[c for c in cols if c[3]]
n_jz=min(a.jz,len(jz)); n_body=a.n-n_jz
pick=random.sample(body,n_body)+random.sample(jz,n_jz); random.shuffle(pick)
os.makedirs(a.out+'/cols',exist_ok=True); items=[]
for v,pg,col,hasjz,cells in pick:
    im=Image.open(f'{a.imgs}/{v}/{pg}.png').convert('L'); W=im.width
    nb=[ce for ce in cells if ce['kind']!='blank' and ce.get('quad_page')]
    bs=[[W-max(p[0] for p in ce['quad_page']),min(p[1] for p in ce['quad_page']),W-min(p[0] for p in ce['quad_page']),max(p[1] for p in ce['quad_page'])] for ce in nb]
    pad=10; x0=max(0,int(min(b[0] for b in bs))-pad); x1=min(W,int(max(b[2] for b in bs))+pad)
    y0=max(0,int(min(b[1] for b in bs))-pad); y1=min(im.height,int(max(b[3] for b in bs))+pad)
    fn=f'{a.out}/cols/{v}_{pg}_{col}.png'; im.crop((x0,y0,x1,y1)).save(fn)
    items.append({"id":f"{v}:{pg}:{col}","vol":v,"page":pg,"col":col,"img":fn,
      "cells":[{"key":f"{v}:{pg}:{col}:{ce['slot']}{ce['sub'] or ''}","kind":('jiazhu' if str(ce['kind']).startswith('jiazhu') else 'char'),"box":[b[0]-x0,b[1]-y0,b[2]-x0,b[3]-y0]} for ce,b in zip(nb,bs)],
      "note":"小注列" if hasjz else "正文列"})
open(a.out+'/items.jsonl','w').write(''.join(json.dumps(i,ensure_ascii=False)+'\n' for i in items))
json.dump({"seed":a.seed,"n":len(items),"strata":{"body":n_body,"jiazhu":n_jz},"ids":[i['id'] for i in items],"universe":{"body":len(body),"jiazhu":len(jz)},"excluded":len(ex)},open(a.out+'/sample.json','w'),ensure_ascii=False)
print(len(items),'列；总体 正文',len(body),'夹注',len(jz))
