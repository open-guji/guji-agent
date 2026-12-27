#!/usr/bin/env python3
"""宋书拆页复核（版框上下边是否被拆页裁短）。
每个 djvu 页分上开（a、b 两半叶）与下开（c、d）。用整页 1/4 缩小图找版框横粗线，量四条边相对粗线的偏移：
  top_top    上开上边  crop.y0 − 首条粗线起点
  top_bottom 上开下边  crop.y1 − 中缝第一簇粗线起点        （正常 20～80；负＝字行被裁）
  bot_top    下开上边  crop.y0 − 中缝第二簇粗线起点        （正常 −100～0；正＝字行被裁）
  bot_bottom 下开下边  crop.y1 − 末簇粗线终点
输出 tsv；超出正常带的边写 flag。
用法：resplit_check.py <djvu> <src册.json,...> <out.tsv>"""
import sys, io, json, subprocess, os
import numpy as np
from PIL import Image

SUB = 4
M = 48


def dec(djvu, p):
    cache = f"/home/user/djvu/cache/{os.path.basename(djvu)}_{p}.npy"
    if os.path.exists(cache):
        return np.load(cache)
    out = subprocess.run(["ddjvu", "-format=pnm", f"-subsample={SUB}", f"-page={p}", djvu, "-"],
                         capture_output=True, check=True).stdout
    a = np.asarray(Image.open(io.BytesIO(out)).convert("L")) < 128
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.save(cache, a)
    return a


def rules(d, x0, x1, y0, y1):
    y0 = max(0, y0); y1 = min(d.shape[0], y1)
    seg = d[y0:y1, x0:x1]
    if seg.size == 0:
        return []
    f = seg.mean(1)
    return [y0 + i for i in np.where(f > 0.55)[0]]


def clusters(rs):
    out = []
    for r in rs:
        if out and r - out[-1][1] <= 1:
            out[-1][1] = r
        else:
            out.append([r, r])
    return [tuple(c) for c in out]


BANDS = {"top_top": (-100, 80), "top_bottom": (0, 100), "bot_top": (-130, 20), "bot_bottom": (-120, 120)}


def main():
    djvu, srcs, out = sys.argv[1], sys.argv[2].split(","), sys.argv[3]
    rows = []
    for sj in srcs:
        S = json.load(open(sj))
        vol = S["vol"]
        by = {}
        for p in S["pages"]:
            pg = int(p["src"].split("_")[1].split(".")[0])
            by.setdefault(pg, []).append(p)
        for pg, ps in sorted(by.items()):
            d = dec(djvu, pg)
            H, W = d.shape
            for pair, names in (("top", "ab"), ("bot", "cd")):
                lv = [p for p in ps if p["seq"][-1] in names]
                if not lv:
                    continue
                cr = [p["ops"][0]["crop"] for p in lv]
                x0 = min(c[0] for c in cr); x1 = max(c[0] + c[2] for c in cr)
                y0 = min(c[1] for c in cr); y1 = max(c[1] + c[3] for c in cr)
                xa, xb = (x0 + M) // SUB, (x1 - M) // SUB
                cl = clusters(rules(d, xa, xb, int(H * 0.40), int(H * 0.62)))
                if pair == "top":
                    tr = clusters(rules(d, xa, xb, (y0 - 300) // SUB, (y0 + 400) // SUB))
                    o = {"top_top": (y0 - tr[0][0] * SUB) if tr else None,
                         "top_bottom": (y1 - cl[0][0] * SUB) if cl else None}
                else:
                    br = clusters(rules(d, xa, xb, (y1 - 400) // SUB, (y1 + 300) // SUB))
                    o = {"bot_top": (y0 - cl[1][0] * SUB) if len(cl) > 1 else None,
                         "bot_bottom": (y1 - br[-1][1] * SUB) if br else None}
                flags = []
                for k, v in o.items():
                    if v is None:
                        flags.append(k + ":无线")
                    elif not (BANDS[k][0] <= v <= BANDS[k][1]):
                        flags.append(f"{k}:{v}")
                rows.append((vol, pg, pair, [p["page"] for p in lv], o, flags))
    with open(out, "w", encoding="utf-8") as f:
        f.write("vol\tdjvu页\t开\t页号\ttop_top\ttop_bottom\tbot_top\tbot_bottom\tflag\n")
        for vol, pg, pair, pages, o, flags in rows:
            f.write("\t".join([vol, str(pg), pair, ",".join(map(str, pages))] +
                              [str(o.get(k, "")) for k in ("top_top", "top_bottom", "bot_top", "bot_bottom")] +
                              [";".join(flags)]) + "\n")
    print(len(rows), "开；有 flag", sum(1 for r in rows if r[5]))


if __name__ == "__main__":
    main()
