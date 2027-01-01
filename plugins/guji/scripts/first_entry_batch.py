#!/usr/bin/env python3
"""2c 整批过关线：核「第一次进库新字（lib_missing/all_zero）残余 ≤ 本批待审 1%」，并列单册 >15、单字 >5 的。
单册闸（guji text launch prepare --gate-only，manager ≥0.8.238）只看单册，整批比例看不到，所以要跑这个。
读各册闸写的 <工作区>/reports/<册>/_v01/summary.json（待审格数 n）和同目录 cells.tsv（每格原因、去向）。
已转走的格（转 2d 形近字／转改字或 3a，收口单写了去处）用 --routed <文件> 排除，不算 2c 残余；格号每行一个或 TSV 首列。
用法：first_entry_batch.py <工作区> [--routed 文件] [--pct 1.0] [--max-vol 15] [--max-char 5]
退出码：0 过线，2 超线。只读。"""
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("ws")
ap.add_argument("--routed", default="", help="已转走的格号清单，不算 2c 残余")
ap.add_argument("--pct", type=float, default=1.0, help="整批残余占本批待审的百分比上限（缺省 1）")
ap.add_argument("--max-vol", type=int, default=15)
ap.add_argument("--max-char", type=int, default=5)
a = ap.parse_args()
routed = {l.split("\t")[0].strip() for l in Path(a.routed).read_text(encoding="utf-8").splitlines() if l.strip()} if a.routed else set()
N = F = R = 0
bad = False
vols = 0
for f in sorted(Path(a.ws, "reports").glob("*/_v01/summary.json")):
    v = f.parent.parent.name
    n = json.loads(f.read_text(encoding="utf-8")).get("n", 0)
    fe, rt = [], 0
    with (f.parent / "cells.tsv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            if r["pending_reason"] == "lib_missing" and r["detail"].startswith("all_zero"):
                if r["cell"] in routed or f"{v}:{r['cell']}" in routed:
                    rt += 1
                else:
                    fe.append(r["ref"])
    vols += 1; N += n; F += len(fe); R += rt
    over = {c: k for c, k in Counter(fe).items() if k > a.max_char}
    if len(fe) > a.max_vol or over:
        bad = True
        print(f"  册{v}：残余 {len(fe)} 格（线 {a.max_vol}）" + (f"；单字超 {a.max_char}：{over}" if over else ""))
if not vols:
    sys.exit("没找到任何 summary.json：先对各册跑 guji text launch prepare <册> --gate-only（没跑闸＝没数过）")
pct = 100 * F / N if N else 0
print(f"{vols} 册，待审 {N} 格；第一次进库新字残余 {F} 格＝{pct:.2f}%（线 {a.pct}%），已转走不计 {R} 格")
if pct > a.pct:
    bad = True
    print(f"  ✗ 整批 {pct:.2f}% > {a.pct}%")
print("✗ 超 2c 过关线" if bad else "✓ 在 2c 过关线内（每格去处写进收口单）")
sys.exit(2 if bad else 0)
