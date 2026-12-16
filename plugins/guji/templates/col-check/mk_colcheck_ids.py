#!/usr/bin/env python3
"""按点名的列（或格）出 col_check 的 items.jsonl：不抽样，给哪几列就出哪几列。
用途：seg check／reconcile 点出的「需钉子」列、脉经环墨候选格等「就这几列请人看哪格切错」的人核；抽样验收用 mk_colcheck.py。
用法：mk_colcheck_ids.py --packs 产物根 --imgs 原图根 --ids ids.txt --out DIR [--notes notes.tsv]
  产物根/<册>/row_segment/pNNNN.json   （guji products pack fetch <册> 取回；cv 产物根下按册分目录）
  原图根/<册>/<页>.png                 （guji source pull <册> 取回，data_full/）
  ids.txt 每行一个：列 `册:页:列`，或格 `册:页:列:格号`（如 2:56:10:11、2:53:8:20a），同一列只出一次；
  --notes：可选 TSV（第一列 id，第二列要写在列标题的话），缺省按有夹注与否写「正文列／小注列」。
输出 DIR/items.jsonl、DIR/cols/*.png。坐标：cv 的 x 是离页面右缘的距离，叠框用 W−x；画切分格（row_segment quad_page），
不是缩框；跳过 blank 格。给到格号的，那一格的 key 写进 note「请看第 N 格」，其余格照常叠框，让人看上下文。
出页：guji review-pages build col_check --items DIR/items.jsonl --book <书ID> --out page.html；
再 regroup_screens.py page.html page12.html 12 100 压成每屏 12 列。叠图先拿一页正常页自检再发人（见 切分验收抽查页col_check-用法.md）。"""
import argparse
import json
import os

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--packs", required=True)
ap.add_argument("--imgs", required=True)
ap.add_argument("--ids", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--notes")
a = ap.parse_args()

notes = {}
if a.notes:
    for ln in open(a.notes, encoding="utf-8"):
        p = ln.rstrip("\n").split("\t")
        if len(p) >= 2:
            notes[p[0]] = p[1]

want: dict[str, list[str]] = {}
for ln in open(a.ids, encoding="utf-8"):
    s = ln.strip()
    if not s or s.startswith("#"):
        continue
    f = s.split(":")
    cid = ":".join(f[:3])
    want.setdefault(cid, [])
    if len(f) >= 4:
        want[cid].append(f[3])

os.makedirs(a.out + "/cols", exist_ok=True)
items = []
for cid, focus in want.items():
    v, pg, col = cid.split(":")
    rj = json.load(open(f"{a.packs}/{v}/row_segment/p{int(pg):04d}.json"))["cells"]
    c = next(x for x in rj["columns"] if str(x["col"]) == col)
    cells = [ce for ce in c["cells"] if ce["kind"] != "blank" and ce.get("quad_page")]
    if not cells:
        print("跳过（整列无格）", cid)
        continue
    im = Image.open(f"{a.imgs}/{v}/{pg}.png").convert("L")
    W = im.width
    bs = [[W - max(p[0] for p in ce["quad_page"]), min(p[1] for p in ce["quad_page"]),
           W - min(p[0] for p in ce["quad_page"]), max(p[1] for p in ce["quad_page"])] for ce in cells]
    pad = 10
    x0 = max(0, int(min(b[0] for b in bs)) - pad)
    x1 = min(W, int(max(b[2] for b in bs)) + pad)
    y0 = max(0, int(min(b[1] for b in bs)) - pad)
    y1 = min(im.height, int(max(b[3] for b in bs)) + pad)
    fn = f"{a.out}/cols/{v}_{pg}_{col}.png"
    im.crop((x0, y0, x1, y1)).save(fn)
    hasjz = any(str(ce["kind"]).startswith("jiazhu") for ce in cells)
    note = notes.get(cid) or ("小注列" if hasjz else "正文列")
    if focus:
        note += "；请看第 " + "、".join(focus) + " 格"
    items.append({"id": cid, "vol": v, "page": int(pg), "col": int(col), "img": fn, "note": note,
                  "cells": [{"key": f"{cid}:{ce['slot']}{ce['sub'] or ''}",
                             "kind": "jiazhu" if str(ce["kind"]).startswith("jiazhu") else "char",
                             "box": [b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0]} for ce, b in zip(cells, bs)]})
open(a.out + "/items.jsonl", "w", encoding="utf-8").write("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items))
print(len(items), "列 →", a.out + "/items.jsonl")
