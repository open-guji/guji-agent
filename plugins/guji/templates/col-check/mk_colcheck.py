"""切分验收抽样页（col_check）：按层随机抽列，叠切分格框（row_segment 的 quad_page，x 是离右缘距离，画图用 W−x）。
12-09 首版误把 x 当左起坐标、又画了缩框，整页镜像，用户点的 8 列作废；此版修正。"""
import json,glob,random,os
from PIL import Image
SEED=1209
random.seed(SEED)
cols=[]
for v in ('01','02','10','25'):
    for f in sorted(glob.glob(f'/home/user/pd/{v}/row_segment/p*.json')):
        pg=int(os.path.basename(f)[1:5])
        for c in json.load(open(f))['cells']['columns']:
            cells=[ce for ce in c['cells'] if ce['kind']!='blank' and ce.get('quad_page')]
            if len(cells)<3: continue
            jz=any(str(ce['kind']).startswith('jiazhu') for ce in cells)
            cols.append((v,pg,c['col'],jz,c['cells']))
body=[c for c in cols if not c[3]]; jz=[c for c in cols if c[3]]
print(len(cols),len(body),len(jz))
n_jz=min(50,len(jz)); n_body=150-n_jz
pick=random.sample(body,n_body)+random.sample(jz,n_jz)
random.shuffle(pick)
os.makedirs('/home/user/c2c/cols2',exist_ok=True)
items=[]
for v,pg,col,hasjz,cells in pick:
    im=Image.open(f'/home/user/img{v}/{pg}.png').convert('L'); W=im.width
    box=lambda ce:[W-max(p[0] for p in ce['quad_page']),min(p[1] for p in ce['quad_page']),W-min(p[0] for p in ce['quad_page']),max(p[1] for p in ce['quad_page'])]
    nb=[ce for ce in cells if ce['kind']!='blank' and ce.get('quad_page')]
    bs=[box(ce) for ce in nb]
    pad=10
    x0=max(0,int(min(b[0] for b in bs))-pad);x1=min(W,int(max(b[2] for b in bs))+pad)
    y0=max(0,int(min(b[1] for b in bs))-pad);y1=min(im.height,int(max(b[3] for b in bs))+pad)
    fn=f'/home/user/c2c/cols2/{v}_{pg}_{col}.png'; im.crop((x0,y0,x1,y1)).save(fn)
    items.append({"id":f"{v}:{pg}:{col}","vol":v,"page":pg,"col":col,"img":fn,
      "cells":[{"key":f"{v}:{pg}:{col}:{ce['slot']}{ce['sub'] or ''}","kind":('jiazhu' if str(ce['kind']).startswith('jiazhu') else 'char'),"box":[b[0]-x0,b[1]-y0,b[2]-x0,b[3]-y0]} for ce,b in zip(nb,bs)],
      "note":"小注列" if hasjz else "正文列"})
with open('/home/user/c2c/colcheck2_items.jsonl','w') as f:
    for i in items: f.write(json.dumps(i,ensure_ascii=False)+'\n')
json.dump({"seed":SEED,"n":len(items),"strata":{"body":n_body,"jiazhu":n_jz},"ids":[i['id'] for i in items],"universe":{"body":len(body),"jiazhu":len(jz)}},open('/home/user/c2c/colcheck2_sample.json','w'),ensure_ascii=False)
print(len(items))
