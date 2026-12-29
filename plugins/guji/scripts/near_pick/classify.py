"""第 2 步：给每个待审格归类，写 d2/A.pkl。

    python classify.py --cache <build_near_steps 的 --cache 目录>

现行包取自 guji-scada `scripts/build_near_steps.py --cache`（每格一行的 jsonl.gz，先跑它）。
每格：首选＝管线候选 m 的第一个；首选≠整理本时字对＝首选＋整理本；首选＝整理本时取前三候选里第一个登记了的对。
k：切分或非字／没有候选／首选≠整理本／首选=整理本／没有整理本；cl：字对在登记表里的类（异体／异义／混用／未登记）。
"""
import argparse, glob, gzip, json, pickle, re, collections as C
from multiprocessing import Pool
from common import BOOKS, D2, registry

G = registry()
PAIR = {}
for u, cs in G.chars.items():
    for a in cs:
        for b in cs:
            if a < b: PAIR.setdefault(frozenset((a, b)), G.cls_of((a, b)))
SEG = ("seg_", "symbol_cell", "occluded", "manual_cells", "garble", "stage_page")

def rd(a):
    f, want = a
    v = f.split("/")[-1].split("__")[0].lstrip("0") or "0"; o = {}
    for l in gzip.open(f, "rt"):
        k = l[2:l.index('"', 2)]
        if k in want: o[(v, k)] = json.loads(l)[1]
    return o

def load(w, cache, pool):
    P = json.load(open(D2 / f"pd_{w}.json")); N = json.load(open(D2 / f"nt_{w}.json")); S = {}
    W = C.defaultdict(set)
    for r in P: W[r["vol"].lstrip("0") or "0"].add(r["cell"])
    fs = [(f, W[f.split("/")[-1].split("__")[0].lstrip("0") or "0"]) for f in sorted(glob.glob(f"{cache}/{w}/*.gz"))]
    for d in pool.imap_unordered(rd, [x for x in fs if x[1]]): S.update(d)
    for r in P:
        n = N.get(r["item_id"], {}); o = S.get((r["vol"].lstrip("0") or "0", r["cell"])) or {}
        m = (o.get("m") or [[]])[0]; ref = o.get("r") or n.get("refc")
        if not ref and r["ref"]:
            try: ref = json.loads(r["ref"]).get("c")
            except Exception: ref = None
        cs = [c for c in (m or [r["c1"], r["c2"], r["c3"]]) if c] or [c for c in (r["c1"], r["c2"], r["c3"]) if c]
        r.update(refx=ref if ref and len(ref) == 1 and ref not in "□〇○" else None, cs=cs, inpk=bool(o),
                 note=n.get("note") or "", why2=r["why"] or r["reason"], d=o.get("d"))
        c1 = cs[0] if cs else None; rf = r["refx"]
        if r["why2"] and r["why2"].startswith(SEG): k = "切分或非字"; p = None
        elif not c1: k = "没有候选"; p = None
        elif rf and rf != c1: p = frozenset((c1, rf)); k = "首选≠整理本"
        else:
            p = None; k = "首选=整理本" if rf else "没有整理本"
            for c in cs[1:3]:
                if c != c1 and frozenset((c1, c)) in PAIR: p = frozenset((c1, c)); break
            if p is None and len(cs) > 1 and cs[1] != c1: p = frozenset(cs[:2])
        r["k"] = k; r["p"] = "".join(sorted(p)) if p else None; r["cl"] = PAIR.get(p, "未登记") if p else None
    return P

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    A = {}
    with Pool() as pool:
        for w in BOOKS:
            try: A[w] = load(w, a.cache, pool)
            except FileNotFoundError: continue
    pickle.dump(A, open(D2 / "A.pkl", "wb"))
    for w, P in A.items():
        c = C.Counter((r["k"], r["cl"]) for r in P)
        print(BOOKS[w], len(P), "包内", sum(r["inpk"] for r in P), dict((f"{k[0]}·{k[1]}", n) for k, n in c.most_common(8)))
