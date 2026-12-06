#!/usr/bin/env python3
"""成片页逐格拼图：python3 page_sheet.py <册>.cord.json <待审接口json> <页图> <页号> <输出.png>；每格标库首选（或现文本）/参校字，配合分诊文档第四节逐格看图记对错。"""
import json,sys
from PIL import Image,ImageDraw,ImageFont
cord,pendf,img,page,out=sys.argv[1:6]
d=json.load(open(cord)); p=[x for x in d['pages'] if x['page']==int(page)][0]
B={c['a']:c['box'] for c in p['cells']}
P=[c for c in json.load(open(pendf))['cells'] if c['cell'].split(':')[0]==page and c['cell'] in B]
im=Image.open(img).convert('RGB'); k=im.width/p['image']['width']
F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',22)
T=110; cols=10; rows=(len(P)+cols-1)//cols
sheet=Image.new('RGB',(cols*T,rows*(T+30)),'white'); dr=ImageDraw.Draw(sheet)
L=[]
for i,c in enumerate(P):
    x,y,w,h=B[c['cell']]; cr=im.crop((int(x*k)-4,int(y*k)-4,int((x+w)*k)+4,int((y+h)*k)+4)); cr.thumbnail((T-6,T-6))
    X,Y=(i%cols)*T,(i//cols)*(T+30); sheet.paste(cr,(X+3,Y+3))
    l0=(c.get('lib_top') or [{}])[0].get('c','');ref=c.get('refc') or ''
    dr.text((X+3,Y+T),f"{i+1}{l0}{'/'+ref if ref else ''}",fill='red',font=F)
    L.append((i+1,c['cell'],l0,(c.get('lib_top') or [{}])[0].get('s',''),ref,c.get('pending_reason')))
sheet.save(out); json.dump(L,open(out+'.json','w'),ensure_ascii=False); print(sheet.size,len(P))
