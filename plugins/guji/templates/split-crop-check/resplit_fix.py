#!/usr/bin/env python3
"""按 resplit_check 的 flag 重算被裁短半叶的 crop，从源件 tif 做出新页图（不上传、不改页表）。
规则：上开下边 y1_new = 中缝第一簇粗线起点×4 + 70；下开上边 y0_new = 中缝第二簇粗线起点×4 − 48（正常页的中位偏移）。
只处理 flag：上开下边<−30、下开上边>60（上开上边/下开下边另看）。
用法：resplit_fix.py <djvu> <leaves.zip> <册:djvu页:开,...|all> <src册.json,...> <outdir>
输出 outdir/<册>/<seq>.png（RGB，PNG level 6，同页表编码）与 fix.tsv（旧 crop→新 crop）。"""
import sys, io, json, os, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import resplit_check as R

SUB = 4; M = 48
djvu, zpath, want, srcs, outdir = sys.argv[1:6]
z = zipfile.ZipFile(zpath)
want = None if want == "all" else {tuple(x.split(":")) for x in want.split(",")}
rows = []
for sj in srcs.split(","):
    S = json.load(open(sj)); vol = S["vol"]
    by = {}
    for p in S["pages"]:
        pg = int(p["src"].split("_")[1].split(".")[0]); by.setdefault(pg, []).append(p)
    for pg, ps in sorted(by.items()):
        d = R.dec(djvu, pg); H, W = d.shape
        for pair, names in (("top", "ab"), ("bot", "cd")):
            lv = [p for p in ps if p["seq"][-1] in names]
            if not lv: continue
            if want is not None and (vol, str(pg), pair) not in want: continue
            cr = [p["ops"][0]["crop"] for p in lv]
            x0 = min(c[0] for c in cr); x1 = max(c[0] + c[2] for c in cr)
            y0 = min(c[1] for c in cr); y1 = max(c[1] + c[3] for c in cr)
            xa, xb = (x0 + M) // SUB, (x1 - M) // SUB
            cl = R.clusters(R.rules(d, xa, xb, int(H * 0.40), int(H * 0.62)))
            ny0, ny1 = y0, y1
            if pair == "top" and cl:
                o = y1 - cl[0][0] * SUB
                if want is not None or o < -30: ny1 = cl[0][0] * SUB + 70
            if pair == "bot" and len(cl) > 1:
                o = y0 - cl[1][0] * SUB
                if want is not None or o > 60: ny0 = cl[1][0] * SUB - 48
            if (ny0, ny1) == (y0, y1): continue
            im = Image.open(io.BytesIO(z.read(f"{os.path.basename(djvu).split('.')[0]}_{pg:04d}.tif")))
            for p in lv:
                x, y, w, h = p["ops"][0]["crop"]
                ya, yb = max(ny0, 0) if y == y0 else y, (ny1 if y + h == y1 else y + h)
                # 各半叶的 y0/y1 与开的上下边一致
                ya = ny0; yb = ny1
                c = im.crop((x, ya, x + w, yb)).convert("RGB")
                os.makedirs(f"{outdir}/{vol}", exist_ok=True)
                c.save(f"{outdir}/{vol}/{p['seq']}.png", "PNG")
                rows.append((vol, pg, pair, p["seq"], p["page"], [x, y, w, h], [x, int(ya), w, int(yb - ya)]))
with open(f"{outdir}/fix.tsv", "w", encoding="utf-8") as f:
    f.write("vol\tdjvu页\t开\t页序\t页号\t旧crop\t新crop\n")
    for r in rows: f.write("\t".join(map(str, r)) + "\n")
print(len(rows), "页要换")
