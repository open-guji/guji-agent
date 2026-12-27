#!/usr/bin/env python3
"""拆页复核 v2（宋书线 12-27）：在 resplit_check 上补两类漏检——
 ①「无线」：整页微倾/弯曲时横粗线在一行里占比达不到 0.55，改按阈值阶梯 0.55→0.4→0.3 找（中缝要找到两簇才算）；
 ②外边（top_top 上开上边、bot_bottom 下开下边）：偏移不在 [-80,-20]／[20,90]（常见 −48／+48~56）也报。
用法：resplit_check2.py <djvu> <srcNN.json,...> <out.tsv> [fix.tsv,...]（fix.tsv 的新 crop 盖住旧 crop，给已换图页用）"""
import sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import resplit_check as R
SUB, M = 4, 48
THR = (0.55, 0.4, 0.3)
NORMAL = {"top_top": (-80, -20), "top_bottom": (30, 110), "bot_top": (-130, 0), "bot_bottom": (20, 90)}


def clusters_thr(d, xa, xb, y0, y1, thr, need=1):
    for t in thr:
        y0_, y1_ = max(0, y0), min(d.shape[0], y1)
        seg = d[y0_:y1_, xa:xb]
        if seg.size == 0:
            return [], None
        f = seg.mean(1)
        rows = [y0_ + i for i in np.where(f > t)[0]]
        cl = R.clusters(rows)
        if len(cl) >= need:
            return cl, t
    return cl, None


def main():
    djvu, srcs, out = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
    fixes = {}
    for fx in (sys.argv[4].split(",") if len(sys.argv) > 4 else []):
        for ln in open(fx, encoding="utf-8").read().splitlines()[1:]:
            p = ln.split("\t")
            if len(p) >= 7:
                fixes[(p[0], p[3])] = json.loads(p[6])   # (册,页序)→新crop
    rows = []
    for sj in srcs:
        S = json.load(open(sj)); vol = S["vol"]
        by = {}
        for p in S["pages"]:
            pg = int(p["src"].split("_")[1].split(".")[0]); by.setdefault(pg, []).append(p)
        for pg, ps in sorted(by.items()):
            d = R.dec(djvu, pg); H, W = d.shape
            for pair, names in (("top", "ab"), ("bot", "cd")):
                lv = [p for p in ps if p["seq"][-1] in names]
                if not lv:
                    continue
                cr = [fixes.get((vol, p["seq"]), p["ops"][0]["crop"]) for p in lv]
                x0 = min(c[0] for c in cr); x1 = max(c[0] + c[2] for c in cr)
                y0 = min(c[1] for c in cr); y1 = max(c[1] + c[3] for c in cr)
                xa, xb = (x0 + M) // SUB, (x1 - M) // SUB
                cl, t = clusters_thr(d, xa, xb, int(H * 0.40), int(H * 0.62), THR, need=2 if pair == "bot" else 1)
                o = {}; note = f"mid@{t}"
                if pair == "top":
                    tr, _ = clusters_thr(d, xa, xb, (y0 - 300) // SUB, (y0 + 400) // SUB, THR)
                    o["top_top"] = (y0 - tr[0][0] * SUB) if tr else None
                    o["top_bottom"] = (y1 - cl[0][0] * SUB) if cl else None
                else:
                    br, _ = clusters_thr(d, xa, xb, (y1 - 400) // SUB, (y1 + 300) // SUB, THR)
                    o["bot_top"] = (y0 - cl[1][0] * SUB) if len(cl) > 1 else None
                    o["bot_bottom"] = (y1 - br[-1][1] * SUB) if br else None
                    if len(cl) > 1: o["_seam"] = (cl[0][0] * SUB, cl[1][0] * SUB)
                flags = []
                for k in NORMAL:
                    if k in o:
                        v = o[k]
                        if v is None: flags.append(k + ":无线")
                        elif not (NORMAL[k][0] <= v <= NORMAL[k][1]): flags.append(f"{k}:{v}")
                rows.append((vol, pg, pair, [p["page"] for p in lv], o, flags, note, (y0, y1)))
    with open(out, "w", encoding="utf-8") as f:
        f.write("vol\tdjvu页\t开\t页号\ttop_top\ttop_bottom\tbot_top\tbot_bottom\tflag\tnote\ty0y1\n")
        for vol, pg, pair, pages, o, flags, note, yy in rows:
            f.write("\t".join([vol, str(pg), pair, ",".join(map(str, pages))] +
                              [str(o.get(k, "")) for k in ("top_top", "top_bottom", "bot_top", "bot_bottom")] +
                              [";".join(flags), note, f"{yy[0]},{yy[1]}"]) + "\n")
    print(len(rows), "开；有 flag", sum(1 for r in rows if r[5]))


if __name__ == "__main__":
    main()
