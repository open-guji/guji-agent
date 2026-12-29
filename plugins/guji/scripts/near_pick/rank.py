"""第 3 步：按字组归并剩下的待审，排出下一批；另出「没登记字对」清单。

    python rank.py [--done 逐格结果.tsv ...] [--covered covered.txt] [--out 目录]

--done：以前选字页读回的 逐格结果.tsv（用「单号」列；结果是 看过／点出不对 的格算已定，扣掉）。
--covered：一行一组字（如 `處䖏`），已在训、已出过页或已写入的组，排序时标 b1、不再出页。
产出：d2/rank.json（每组 g、t、N、各书数、ids）；<out>/下一批字组排序.tsv；<out>/没登记字对排序.tsv。
不出页的：切分坏、无候选、整理本私用码、没整理本、混用字（走文意）。
"""
import argparse, csv, json, pickle, collections as C
from pathlib import Path
from common import BOOKS, D2, pua
from classify import PAIR

ap = argparse.ArgumentParser(); ap.add_argument("--done", nargs="*", default=[]); ap.add_argument("--covered")
ap.add_argument("--out", default="."); a = ap.parse_args()
A = pickle.load(open(D2 / "A.pkl", "rb"))
rel = set()
for f in a.done:
    for r in csv.DictReader(open(f), delimiter="\t"):
        if (r.get("结果") or r.get("类别")) in ("看过", "点出不对", "用户看过", "用户点过"): rel.add(r["单号"])
B1 = [set(l.strip()) for l in open(a.covered) if l.strip()] if a.covered else []
par = {}
def f(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for p, t in PAIR.items():
    if t == "异体": x, y = tuple(p); par[f(x)] = f(y)
U = C.defaultdict(lambda: dict(n=C.Counter(), k=C.Counter(), pr=C.Counter(), ids=[])); st = C.Counter()
NR = C.Counter(); NB = C.defaultdict(C.Counter); NT = C.Counter()
for w, P in A.items():
    for r in P:
        if r["item_id"] in rel: st["已定，等写入"] += 1; continue
        if r["k"] in ("切分或非字", "没有候选") or not r["cs"]: st["切分、符号、无候选"] += 1; continue
        c1 = r["cs"][0]; rf = r["refx"]
        if pua(rf) or pua(c1): st["私用码"] += 1; continue
        if not rf: st["没有整理本"] += 1; continue
        if rf != c1:
            t = PAIR.get(frozenset((c1, rf)))
            if t == "混用": st["混用，走文意"] += 1; continue
            if not t:
                st["首选≠整理本，没登记"] += 1
                if c1 not in "○〇〓": NR[c1, rf] += 1; NB[c1, rf][BOOKS[w]] += 1; NT[c1, rf] += rf in r["cs"][:3]
                continue
            g = ("异体:" + f(c1)) if t == "异体" else t + ":" + "".join(sorted((c1, rf))); why = "不同"; pp = "".join(sorted((c1, rf)))
        else:
            o = [(c, PAIR.get(frozenset((c1, c)))) for c in r["cs"][1:3] if c != c1]
            if any(t == "混用" for _, t in o): st["混用，走文意"] += 1; continue
            va = [c for c, t in o if t == "异体"]; ne = [c for c, t in o if t == "异义"]
            if va: g = "异体:" + f(c1); why = "同·另一写法在前三"; pp = "".join(sorted((c1, va[0])))
            elif c1 in par: g = "异体:" + f(c1); why = "同·另一写法不在前三"; pp = ""
            elif ne: pp = "".join(sorted((c1, ne[0]))); g = "异义:" + pp; why = "同·形近在前三"
            else: st["首选同整理本，不涉字组"] += 1; continue
        q = U[g]; q["n"][BOOKS[w]] += 1; q["k"][why] += 1; q["pr"][pp or c1] += 1; q["ids"].append((w, r["item_id"], c1, rf, why))
        st["字组内"] += 1
out = []
for g, q in U.items():
    ch = set("".join(p for p, _ in q["pr"].most_common(6)))
    q.update(g=g, t=g[:2], N=sum(q["n"].values()), b1=any(len(b & ch) >= 2 for b in B1), top=q["pr"].most_common(4))
    out.append(q)
out.sort(key=lambda q: -q["N"]); json.dump(out, open(D2 / "rank.json", "w"), ensure_ascii=False)
o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
with open(o / "下一批字组排序.tsv", "w") as fh:
    w = csv.writer(fh, delimiter="\t"); w.writerow(["组", "类别", "格数", "已覆盖", "主要字对", "分书"])
    for q in out: w.writerow([q["g"], q["t"], q["N"], int(q["b1"]), " ".join(f"{p}{n}" for p, n in q["top"]), "、".join(f"{b} {n}" for b, n in q["n"].most_common())])
with open(o / "没登记字对排序.tsv", "w") as fh:
    w = csv.writer(fh, delimiter="\t"); w.writerow(["格数", "首选", "整理本", "整理本在前三", "分书"])
    for (x, y), n in NR.most_common(): w.writerow([n, x, y, NT[x, y], "、".join(f"{b} {m}" for b, m in NB[x, y].most_common())])
print(dict(st)); print("没覆盖：", sum(q["N"] for q in out if not q["b1"]), "格，", sum(1 for q in out if not q["b1"]), "组")
