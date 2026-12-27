#!/usr/bin/env python3
"""resplit_fix 的 v2：用 resplit_check2 的阈值阶梯找中缝簇（微倾页也找得到）；只处理 sel（册,djvu页,开）清单里的半叶对。
上开下边 ny1=第一簇起点+70；下开上边 ny0=第二簇起点−48。用法：resplit_fix2.py <djvu> <leaves.zip> <sel.json> <srcNN.json,...> <outdir> [fix.tsv,...]"""
import sys, io, json, os, zipfile
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import resplit_check as R
from resplit_check2 import clusters_thr, THR, SUB, M
djvu, zpath, sel, srcs, outdir = sys.argv[1:6]
fixes = {}
for fx in (sys.argv[6].split(",") if len(sys.argv) > 6 else []):
    for ln in open(fx, encoding="utf-8").read().splitlines()[1:]:
        p = ln.split("\t")
        if len(p) >= 7: fixes[(p[0], p[3])] = json.loads(p[6])
z = zipfile.ZipFile(zpath)
want = {(v, int(pg), pair) for v, pg, pair in json.load(open(sel))}
rows = []
for sj in srcs.split(","):
    S = json.load(open(sj)); vol = S["vol"]
    by = {}
    for p in S["pages"]:
        pg = int(p["src"].split("_")[1].split(".")[0]); by.setdefault(pg, []).append(p)
    for pg, ps in sorted(by.items()):
        d = R.dec(djvu, pg); H, W = d.shape
        for pair, names in (("top", "ab"), ("bot", "cd")):
            if (vol, pg, pair) not in want: continue
            lv = [p for p in ps if p["seq"][-1] in names]
            cr = [fixes.get((vol, p["seq"]), p["ops"][0]["crop"]) for p in lv]
            x0 = min(c[0] for c in cr); x1 = max(c[0] + c[2] for c in cr)
            y0 = min(c[1] for c in cr); y1 = max(c[1] + c[3] for c in cr)
            xa, xb = (x0 + M) // SUB, (x1 - M) // SUB
            cl, t = clusters_thr(d, xa, xb, int(H * 0.40), int(H * 0.62), THR, need=2 if pair == "bot" else 1)
            ny0, ny1 = y0, y1
            if pair == "top" and cl: ny1 = cl[0][0] * SUB + 70
            if pair == "bot" and len(cl) > 1: ny0 = cl[1][0] * SUB - 48
            if (ny0, ny1) == (y0, y1): print("无变化", vol, pg, pair); continue
            im = Image.open(io.BytesIO(z.read(f"{os.path.basename(djvu).split('.')[0]}_{pg:04d}.tif")))
            for p in lv:
                x, y, w, h = fixes.get((vol, p["seq"]), p["ops"][0]["crop"])
                c = im.crop((x, ny0, x + w, ny1)).convert("RGB")
                os.makedirs(f"{outdir}/{vol}", exist_ok=True)
                c.save(f"{outdir}/{vol}/{p['seq']}.png", "PNG")
                rows.append((vol, pg, pair, p["seq"], p["page"], [x, y, w, h], [x, int(ny0), w, int(ny1 - ny0)]))
with open(f"{outdir}/fix.tsv", "w", encoding="utf-8") as f:
    f.write("vol\tdjvu页\t开\t页序\t页号\t旧crop\t新crop\n")
    for r in rows: f.write("\t".join(map(str, r)) + "\n")
print(len(rows), "页要换")
