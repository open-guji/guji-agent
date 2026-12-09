#!/usr/bin/env python3
"""盲读闸：从选入清单抽 ~150 格（高频/中频/低频各 50），拼成 30 格一张的编号图，标准答案另存 key.json。
读图的人（AI/人）只看图写出每格的字，再用 compare.py 与 key 比。放行线：≥100 格、确认错 ≤1%（目标 0）。
读不准的格先放大复核再判：异体（囘回、爲為）不算规则错，但要补进排除表。
用法：gate.py --sel sel.json --packs <包根> --img '<原页图模板>' --out gate/ [--seed N]
cell_shrink 的 bbox_page 是右上原点，裁图 x 要翻转（W-1-x）。"""
import json,glob,os,random,argparse,collections
from PIL import Image,ImageDraw,ImageFont
ap=argparse.ArgumentParser(); ap.add_argument('--sel',required=True); ap.add_argument('--packs',required=True); ap.add_argument('--img',required=True)
ap.add_argument('--out',default='gate'); ap.add_argument('--seed',type=int,default=1); ap.add_argument('--n',type=int,default=50)
A=ap.parse_args(); sel=json.load(open(A.sel)); random.seed(A.seed)
fr=collections.Counter(s['ch'] for s in sel)
hi=[s for s in sel if fr[s['ch']]>=12]; mid=[s for s in sel if 4<=fr[s['ch']]<12]; lo=[s for s in sel if fr[s['ch']]<4]
S=random.sample(hi,min(A.n,len(hi)))+random.sample(mid,min(A.n,len(mid)))+random.sample(lo,min(A.n,len(lo))); random.shuffle(S)
os.makedirs(A.out,exist_ok=True); json.dump([dict(n=i+1,**s) for i,s in enumerate(S)],open(f'{A.out}/key.json','w'),ensure_ascii=False)
T=100; font=ImageFont.load_default()
for sh in range(0,len(S),30):
    ims=[]
    for k,s in enumerate(S[sh:sh+30]):
        base=glob.glob(f"{A.packs}/{s['vol']}/**/cell_shrink",recursive=True)[0]
        d=json.load(open(f"{base}/p{s['page']:04d}.json"))['char_index']
        b=[c for col in d['columns'] for c in col['chars'] if c['id']==s['id']][0]['bbox_page']
        im=Image.open(A.img.format(vol=s['vol'],page=s['page'])).convert('L'); W=im.size[0]
        t=im.crop((int(W-1-b[2])-6,int(b[1])-6,int(W-1-b[0])+6,int(b[3])+6)); t.thumbnail((T,T))
        c=Image.new('RGB',(T+8,T+22),'white'); c.paste(t.convert('RGB'),(4,18)); ImageDraw.Draw(c).text((4,3),str(sh+k+1),fill=(200,0,0),font=font); ims.append(c)
    P=Image.new('RGB',(6*(T+8),5*(T+22)),'white')
    for k,c in enumerate(ims): P.paste(c,((k%6)*(T+8),(k//6)*(T+22)))
    P.save(f'{A.out}/sheet{sh//30+1}.png')
print(len(S),'cells,',(len(S)+29)//30,'sheets')
