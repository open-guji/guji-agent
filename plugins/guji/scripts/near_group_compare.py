#!/usr/bin/env python3
"""形近字组跨书对比：把 near_group_status.py 各书的 <书>-组看板.tsv 合成一张表。

    python near_group_compare.py --dir /tmp/status --books 995ejelvk0:全唐文 988g89tszv:前漢書 ... --out /tmp/status/跨书对比.md

看什么：每组在各书的待审格数／出现总格数；待审率（待审÷出现总格）；全唐文已完成而别的书待审多的组＝优先借方法或补模型的候选。
"""
import argparse, csv, collections

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True); ap.add_argument("--books", nargs="+", required=True)
ap.add_argument("--ref", default="", help="参照书 id（缺省第一本）"); ap.add_argument("--out", required=True)
ap.add_argument("--top", type=int, default=40)
a = ap.parse_args()
books = [b.split(":") for b in a.books]
ref = a.ref or books[0][0]
data = {}; meta = {}
for bid, name in books:
    for r in csv.DictReader(open(f"{a.dir}/{bid}-组看板.tsv", encoding="utf-8"), delimiter="\t"):
        data[(bid, r["组"])] = (int(r["待审"]), int(r["出现总格"]), r["状态"])
        meta[r["组"]] = (r["名"], r["类型"])
groups = sorted({g for _, g in data})
tot_open = {g: sum(data.get((b, g), (0, 0, ""))[0] for b, _ in books) for g in groups}
lines = ["# 形近字组跨书对比", "",
         "格子写「待审/出现总格」。参照书＝" + dict(books)[ref] + "。「借」＝参照书已完成而他书待审≥5，优先借方法／补模型。", "",
         "| 组 | 名 | 类型 | " + " | ".join(n for _, n in books) + " | 待审合计 | 建议 |",
         "|---|---|---|" + "---|" * (len(books) + 2)]
for g in sorted(groups, key=lambda g: -tot_open[g])[:a.top]:
    if not tot_open[g]:
        continue
    cells = []
    for b, _ in books:
        o, t, s = data.get((b, g), (0, 0, ""))
        cells.append(f"{o}/{t}" if t else "—")
    ro = data.get((ref, g), (0, 0, ""))
    others = sum(data.get((b, g), (0, 0, ""))[0] for b, _ in books if b != ref)
    adv = ""
    if meta[g][1] == "混用字（文意）":
        adv = "3a 文意"
    elif ro[2] == "完成" and others >= 5:
        adv = "借（参照书已完成）"
    elif ro[0] > 0 and others >= 5:
        adv = "各书都待审：先补参照书"
    lines.append(f"| {g} | {meta[g][0]} | {meta[g][1]} | " + " | ".join(cells) + f" | {tot_open[g]} | {adv} |")
tot = {b: sum(v[0] for (bb, _), v in data.items() if bb == b) for b, _ in books}
lines += ["", "各书形近字组待审格合计：" + "，".join(f"{n} {tot[b]}" for b, n in books)]
open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print(a.out)
