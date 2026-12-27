#!/usr/bin/env python3
"""读 resplit_check 的 tsv，列出版框上/下边被裁进字行的半叶对。
判据（按书自标定）：上开下边 top_bottom 比全书中位数低 100 以上；下开上边 bot_top 比中位数高 100 以上。
（宋书中位数 70、−48；汉书与之不同，所以不用绝对阈值。）
用法：resplit_report.py <tsv,tsv,...> [偏差阈值=100]"""
import csv, sys, statistics as st
def f(x):
    try: return int(x)
    except: return None
rows = []
for p in sys.argv[1].split(","):
    rows += list(csv.DictReader(open(p), delimiter="\t"))
thr = int(sys.argv[2]) if len(sys.argv) > 2 else 100
tb = [f(r["top_bottom"]) for r in rows if r["开"] == "top" and f(r["top_bottom"]) is not None]
bt = [f(r["bot_top"]) for r in rows if r["开"] == "bot" and f(r["bot_top"]) is not None]
gtb, gbt = st.median(tb), st.median(bt)
import collections
bv = collections.defaultdict(lambda: ([], []))
for r in rows:
    if f(r["top_bottom"]) is not None and r["开"] == "top" and r["页号"].split(",")[0] != "1": bv[r["vol"]][0].append(f(r["top_bottom"]))
    if f(r["bot_top"]) is not None and r["开"] == "bot": bv[r["vol"]][1].append(f(r["bot_top"]))
med = {v: (st.median(a) if len(a) >= 10 else gtb, st.median(b) if len(b) >= 10 else gbt) for v, (a, b) in bv.items()}
print(f"全书中位数：上开下边 {gtb}，下开上边 {gbt}（{len(rows)} 开）；按册中位数判（册内多数偏移一致＝版式本来如此，不算）")
bad = []
for r in rows:
    a, b = f(r["top_bottom"]), f(r["bot_top"])
    mtb, mbt = med.get(r["vol"], (gtb, gbt))
    why = []
    if r["页号"].split(",")[0] == "1": continue          # 每册首页是封面/卷首，不按框判
    if r["开"] == "top" and a is not None and a < mtb - thr: why.append(f"上开下边{a}")
    if r["开"] == "bot" and b is not None and b > mbt + thr: why.append(f"下开上边{b}")
    if why: bad.append((r["vol"], r["djvu页"], r["开"], r["页号"], ";".join(why)))
print("被裁短", len(bad))
for x in bad: print("\t".join(x))
