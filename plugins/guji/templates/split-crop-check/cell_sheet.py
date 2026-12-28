import json,sys,os
WS=os.environ.get("GUJI_WORKSPACE",".")
from PIL import Image,ImageDraw
# 用法: cell_sheet.py <包根(含册号)> <out.png> 册:页 [册:页 ...]
root,out=sys.argv[1],sys.argv[2]
tiles=[]
for tp in sys.argv[3:]:
    v,p=tp.split(":"); p=int(p)
    im=Image.open(f"{WS}/data_full/{v}/{p}.png").convert("RGB"); W,H=im.size
    cd=json.load(open(f"{root}/{v}/{v}/char_decide/p{p:04d}.json"))["char_decide"]
    seg=json.load(open(f"{root}/{v}/{v}/row_segment/p{p:04d}.json"))["cells"]
    import csv
    gate={r["cell"]:r["detail"] for r in csv.DictReader(open(f"{WS}/reports/{v}/_v01/cells.tsv"),delimiter="\t") if r["pending_reason"]=="seg_defect"}
    dd={x["id"]:x for c in cd["columns"] for x in c["chars"] if x["id"] in gate}
    for k in dd: dd[k].setdefault("evidence",{}); dd[k]["evidence"]=dict(dd[k].get("evidence") or {}); dd[k]["evidence"]["seg_kind"]=gate[k] or dd[k]["evidence"].get("seg_kind") or ""
    for col in seg["columns"]:
        cells=col["cells"]
        for i,c in enumerate(cells):
            cid=f"{v}:{p}:{col['col']}:{c['slot']}{c.get('sub') or ''}"
            if cid not in dd: continue
            q=c["quad_page"]; xs=[a for a,b in q]; ys=[b for a,b in q]
            x0,x1,y0,y1=W-max(xs),W-min(xs),min(ys),max(ys)
            h=y1-y0; m=int(h*0.35)
            # 前后各带半格上下文
            crop=im.crop((max(0,int(x0-20)),max(0,int(y0-m)),min(W,int(x1+20)),min(H,int(y1+m))))
            d=ImageDraw.Draw(crop)
            d.rectangle([x0-max(0,int(x0-20)),y0-max(0,int(y0-m)),x1-max(0,int(x0-20)),y1-max(0,int(y0-m))],outline=(255,0,0),width=3)
            k=170/crop.size[1]
            crop=crop.resize((max(1,int(crop.size[0]*k)),170))
            t=Image.new("RGB",(max(crop.size[0],110),200),(255,255,255)); t.paste(crop,(0,0))
            ImageDraw.Draw(t).text((2,176),f"{v}:{p}:{col['col']}:{c['slot']}{c.get('sub') or ''} {dd[cid].get('char')} {(dd[cid].get('evidence') or {}).get('seg_kind','')[-6:]}",fill=(0,0,200))
            tiles.append(t)
# 排版
rows=[];cur=[];w=0
for t in tiles:
    if w+t.size[0]>1500: rows.append(cur);cur=[];w=0
    cur.append(t);w+=t.size[0]+4
rows.append(cur)
sheet=Image.new("RGB",(1520,len(rows)*204),(255,255,255))
for r,row in enumerate(rows):
    x=0
    for t in row: sheet.paste(t,(x,r*204)); x+=t.size[0]+4
sheet.save(out); print(len(tiles),sheet.size)
