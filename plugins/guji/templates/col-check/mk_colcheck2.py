#!/usr/bin/env python3
"""两阶段（机检旗＋抽查）切分验收抽样（CV2 12-11 口径；WYG 后汉书第三批用）。
先用 cut_recheck.py 对各册跑出旗格 tsv（<rc>/<册>.tsv；列旗＝列内有 cellq/pin 旗格，或 h≥0.7），
再：从无夹注正文列总体随机抽 N 列（种子固定）→ 其中旗列全放页、未旗列再随机抽 spot 列；夹注层另抽 jz 列（沿用旧口径，不看旗）。
用法：mk_colcheck2.py --packs 产物根 --imgs 原图根 --rc rc目录 --vols 01,02,10,25 --seed 1212 --N 600 --spot 140 --jz 40 --out DIR [--exclude 旧sample.json ...]
输出 out/items.jsonl（note 写 旗列/抽查/夹注）、out/sample.json（含 flagged/spot/jz 各 id，供 report_strat 与读结果用）、out/cols/*.png。
列图叠框同 mk_colcheck（x 是离右缘距离，画图用 W−x）。"""
import json,glob,random,os,argparse,csv
from PIL import Image
ap=argparse.ArgumentParser()
for k in('--packs','--imgs','--rc','--vols','--out'): ap.add_argument(k,required=True)
ap.add_argument('--seed',type=int,required=True);ap.add_argument('--N',type=int,default=600);ap.add_argument('--spot',type=int,default=140);ap.add_argument('--jz',type=int,default=40)
ap.add_argument('--hmin',type=float,default=0.7);ap.add_argument('--exclude',nargs='*',default=[])
a=ap.parse_args(); random.seed(a.seed)
ex=set()
for f in a.exclude: ex|=set(json.load(open(f))['ids'])
flag=set()
for v in a.vols.split(','):
    for r in csv.DictReader(open(f'{a.rc}/{v}.tsv'),delimiter='\t'):
        rs=set(r['reasons'].split(','))
        if 'cellq' in rs or 'pin' in rs or float(r['h'] or 0)>=a.hmin: flag.add(f"{v}:{r['page']}:{r['col']}")
plain=[];jzs=[]
for v in a.vols.split(','):
    for f in sorted(glob.glob(f'{a.packs}/{v}/row_segment/p*.json')):
        pg=int(os.path.basename(f)[1:5])
        for c in json.load(open(f))['cells']['columns']:
            cells=[ce for ce in c['cells'] if ce['kind']!='blank' and ce.get('quad_page')]
            k=f"{v}:{pg}:{c['col']}"
            if len(cells)<3 or k in ex: continue
            (jzs if any(str(ce['kind']).startswith('jiazhu') for ce in cells) else plain).append((v,pg,c['col'],cells,k))
sam=random.sample(plain,a.N)
F=[x for x in sam if x[4] in flag]; U=[x for x in sam if x[4] not in flag]
S=random.sample(U,a.spot); J=random.sample(jzs,a.jz)
tag={}
for x in F: tag[x[4]]='旗列（机检旗，全看）'
for x in S: tag[x[4]]='抽查列（未旗，随机）'
for x in J: tag[x[4]]='夹注列（随机）'
pick=F+S+J; random.shuffle(pick)
os.makedirs(a.out+'/cols',exist_ok=True); items=[]
for v,pg,col,cells,k in pick:
    im=Image.open(f'{a.imgs}/{v}/{pg}.png').convert('L'); W=im.width
    bs=[[W-max(p[0] for p in ce['quad_page']),min(p[1] for p in ce['quad_page']),W-min(p[0] for p in ce['quad_page']),max(p[1] for p in ce['quad_page'])] for ce in cells]
    pad=10; x0=max(0,int(min(b[0] for b in bs))-pad); x1=min(W,int(max(b[2] for b in bs))+pad)
    y0=max(0,int(min(b[1] for b in bs))-pad); y1=min(im.height,int(max(b[3] for b in bs))+pad)
    fn=f'{a.out}/cols/{v}_{pg}_{col}.png'; im.crop((x0,y0,x1,y1)).save(fn)
    items.append({"id":k,"vol":v,"page":pg,"col":col,"img":fn,
      "cells":[{"key":f"{k}:{ce['slot']}{ce['sub'] or ''}","kind":('jiazhu' if str(ce['kind']).startswith('jiazhu') else 'char'),"box":[b[0]-x0,b[1]-y0,b[2]-x0,b[3]-y0]} for ce,b in zip(cells,bs)],
      "note":tag[k]})
open(a.out+'/items.jsonl','w').write(''.join(json.dumps(i,ensure_ascii=False)+'\n' for i in items))
json.dump({"seed":a.seed,"N":a.N,"flagged":[x[4] for x in F],"spot":[x[4] for x in S],"unflagged_total":len(U),"jz":[x[4] for x in J],"ids":[i['id'] for i in items],
  "universe_plain":len(plain),"universe_jz":len(jzs),"flag_cols_in_universe":sum(1 for x in plain if x[4] in flag),"excluded":len(ex)},open(a.out+'/sample.json','w'),ensure_ascii=False)
print(f"旗列 {len(F)}；未旗 {len(U)} → 抽查 {len(S)}；夹注 {len(J)}；总 {len(items)} 列")
