"""第 4 步：取要出页的格（和每个字最多 30 个已有人裁格），查出每格的原图 sha 与框，写 d2/<tag>.json、d2/<tag>_PR.json。

    python collect.py --tag p6 --from-rank [--min-variant 20 --min-diff 12] [--skip 刺剌 祇祗]
    python collect.py --tag p6 --from-pairs 没登记字对排序.tsv --min 5

--from-rank：取 rank.json 里没覆盖（b1 假）、格数够的组；--from-pairs：取没登记字对清单里满 --min 格的对。
只取文渊阁五部（common.WYG）。框从 book-text（origin/dev）的 char／cord 文件查，NEAR_BOOK_TEXT 指向它的检出。
"""
import argparse, csv, json, pickle, random, subprocess, collections as C
from multiprocessing import Pool
from common import BOOK_TEXT, D2, WYG

ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True)
ap.add_argument("--from-rank", action="store_true"); ap.add_argument("--from-pairs")
ap.add_argument("--min-variant", type=int, default=20); ap.add_argument("--min-diff", type=int, default=12)
ap.add_argument("--min", type=int, default=5); ap.add_argument("--skip", nargs="*", default=["刺剌", "祇祗"])
ap.add_argument("--human", type=int, default=30)
a = ap.parse_args()
random.seed(1)
A = pickle.load(open(D2 / "A.pkl", "rb"))
want = {}; PR = []
if a.from_rank:
    for q in json.load(open(D2 / "rank.json")):
        if q["b1"] or q["N"] < (a.min_variant if q["t"] == "异体" else a.min_diff): continue
        p = max((x for x in q["pr"] if len(x) == 2), key=lambda x: q["pr"][x], default="")
        if p in a.skip: continue
        PR.append((q["g"], p or q["top"][0][0], q["N"], q["t"]))
        for w, i, c1, rf, why in q["ids"]:
            if w in WYG: want[i] = (q["g"], why)
    CH = set("".join(g.split(":")[1] if t == "异义" else p for g, p, n, t in PR))
    gs = {x[0] for x in PR}
    for q in json.load(open(D2 / "rank.json")):
        if q["g"] in gs:
            for p, _ in q["top"]: CH |= set(p)
if a.from_pairs:
    TP = [(r["首选"], r["整理本"]) for r in csv.DictReader(open(a.from_pairs), delimiter="\t") if int(r["格数"]) >= a.min]
    TS = set(TP)
    for w in WYG:
        for r in A.get(w, []):
            if r["k"] == "首选≠整理本" and r["cl"] == "未登记" and (r["cs"][0], r["refx"]) in TS:
                want[r["item_id"]] = ("new:" + r["cs"][0] + r["refx"], "首选≠整理本")
    PR += [("new:" + x + y, x + y, 0, "新") for x, y in TP]
    CH = set("".join(x + y for x, y in TP))
T = subprocess.run(["git", "-C", str(BOOK_TEXT), "ls-tree", "-r", "--name-only", "origin/dev"], capture_output=True, text=True).stdout.split("\n")
D = {w: next(p for p in T if f"/{w}/default/" in p).rsplit("/", 1)[0] for w in WYG}

def job(x):
    w, v2, rs = x
    rd = lambda k: json.loads(subprocess.run(["git", "-C", str(BOOK_TEXT), "show", f"origin/dev:{D[w]}/{v2}.{k}.json"], capture_output=True).stdout)
    cur = {c["u"]: c["a"] for pg in rd("char")["pages"] for co in pg.get("columns") or [] for c in co.get("cells") or [] if c.get("u") is not None}
    bx = {}
    def walk(o, s):
        if isinstance(o, dict):
            if "box" in o and "a" in o: bx[o["a"]] = (s, o["box"])
            for z in o.values(): walk(z, s)
        elif isinstance(o, list):
            for z in o: walk(z, s)
    for pg in rd("cord")["pages"]: walk(pg, (pg["image"]["sha256"], pg["image"]["width"], pg["image"]["height"]))
    return [dict(r, cell=cur[r["u"]], sha=bx[cur[r["u"]]][0], box=bx[cur[r["u"]]][1]) for r in rs if cur.get(r["u"]) in bx]

if __name__ == "__main__":
    m = C.defaultdict(list); vs = {}
    for w in WYG: vs[w] = {(x.lstrip("0") or "0"): x for x in (p.rsplit("/", 1)[1].split(".")[0] for p in T if p.startswith(D[w] + "/") and p.endswith(".cord.json"))}
    for w in WYG:
        for r in A.get(w, []):
            if r["item_id"] in want and r["u"] is not None:
                g, why = want[r["item_id"]]; v = vs[w].get(str(r["vol"]).lstrip("0") or "0")
                if v: m[w, v].append(dict(w=w, v=v, u=r["u"], id=r["item_id"], g=g, why=why, c=r["cs"][0], cs=r["cs"][:3], ref=r["refx"], h=0))
    H = C.defaultdict(dict)
    for w in WYG:
        for r in json.load(open(D2 / f"ev_{w}.json")):
            if r["level"] == "human" and r["kind"] == "confirm" and r["value"] in CH and r["u"] is not None:
                v = vs[w].get(str(r["book"]).lstrip("0") or "0")
                if v: H[r["value"]][w, v, r["u"]] = 1
    for c, d in H.items():
        ks = list(d); random.shuffle(ks)
        for w, v, u in ks[:a.human]: m[w, v].append(dict(w=w, v=v, u=u, id="", g="", why="", c=c, cs=[], ref=None, h=1))
    with Pool(4) as p: O = [x for l in p.imap_unordered(job, [(w, v, r) for (w, v), r in m.items()]) for x in l]
    O = [o for o in O if o.get("sha")]
    json.dump(O, open(D2 / f"{a.tag}.json", "w"), ensure_ascii=False); json.dump(PR, open(D2 / f"{a.tag}_PR.json", "w"), ensure_ascii=False)
    print(len(PR), "组", len(O), "格（人裁", sum(o["h"] for o in O), "）")
