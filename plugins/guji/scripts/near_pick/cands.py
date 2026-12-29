"""第 8 步：给每组配候选写法，写回 d2/<tag>_rows.json 的 v。

    python cands.py --tag p6

同字异写：本组两字 → 登记表 `families`（同一个字的几种写法连成一家）和其他登记异体 → cv `config/variants/variants.json` 里同族写法，
按字形像不像（字体渲染的嵌入和本组字图均值的余弦）排，最多 8 个。不列兼容汉字（NFC 会变回通行字，用户 12-28 定）、不列简化字关系。
不同的字（异义、新字对）：就两个字本身，整理本字在前。已有 v（补看）的不动。
"""
import argparse, json, sys, unicodedata, collections as C
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from common import CV, D2
from classify import PAIR
sys.path.insert(0, str(CV))
from open_guji_cv.clustering import sim_cnn
from open_guji_cv.clustering.normalize import normalize_patch
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--model", default="glyph_sim_wyg"); a = ap.parse_args()
adj = C.defaultdict(dict)
for x, m in json.load(open(CV / "config/variants/variants.json"))["pairs"].items():
    for y, t in m.items():
        t = [z for z in t if "borrowed" not in z and "Spoofing" not in z]
        if t: adj[x][y] = adj[y][x] = t
for p, t in PAIR.items():
    if t == "异体": x, y = tuple(p); adj[x].setdefault(y, ["登记"]); adj[y].setdefault(x, ["登记"])
FAM = {}
for f in json.load(open(CV / "config/near_groups/v2.json")).get("families") or []:
    for c in f["chars"]: FAM[c] = set(f["chars"])
F = [(TTFont(CV / f"fonts/jigmo/{n}.ttf", lazy=True).getBestCmap(), ImageFont.truetype(str(CV / f"fonts/jigmo/{n}.ttf"), 110)) for n in ("Jigmo", "Jigmo2", "Jigmo3")]
def rend(c):
    for m, f in F:
        if ord(c) in m:
            I = Image.new("L", (140, 140), 255); ImageDraw.Draw(I).text((15, 12), c, font=f, fill=0); b = Image.eval(I, lambda v: 255 - v).getbbox()
            return I.crop((b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4)) if b else None
def fam(cs):
    s = set(cs)
    for c in cs: s |= FAM.get(c, set()) | {b for b, t in adj[c].items() if not any("implified" in x for x in t) or PAIR.get(frozenset((c, b))) == "异体"}
    for c in cs:
        for b in [b for b, t in adj[c].items() if len(t) > 1 or t == ["登记"]]: s |= {d for d, t in adj[b].items() if len(t) > 1 and not any("implified" in x for x in t)}
    return s
net = sim_cnn.load_net(str(CV / f"models/{a.model}/model.pt"))
D = json.load(open(D2 / f"{a.tag}_rows.json")); EC = {}
for x in D:
    if x.get("v"): continue
    base = list(dict.fromkeys(x["p"]))
    if x["t"] in ("异义", "新"):
        refs = C.Counter(s["to"] for s in x["s"]); x["v"] = sorted(base, key=lambda c: -refs[c]); continue
    if x["src"] not in EC: EC[x["src"]] = np.load(D2 / f"{x['src']}E.npy")
    E = EC[x["src"]]
    cand = [c for c in fam(base) if rend(c) and unicodedata.normalize("NFC", c) == c]
    V = sim_cnn.embed(net, [normalize_patch(np.asarray(rend(c))) for c in cand]); V /= np.linalg.norm(V, axis=1, keepdims=True)
    reg = set(base) | (FAM.get(base[0], set()) & set(cand))
    Q = E[[c for s in x["s"] for c in s["cells"]]].mean(0); sc = dict(zip(cand, (V @ (Q / np.linalg.norm(Q))).tolist()))
    r = [c for c in base if c in sc] + sorted(reg - set(base), key=lambda c: -sc.get(c, 0)); one = {b for c in base for b in adj[c]}
    r += [c for c in sorted(sc, key=lambda c: -sc[c]) if c not in r and sc[c] > max(sc.values()) - (.45 if c in one else .15)][:max(0, 8 - len(r))]
    x["v"] = r
json.dump(D, open(D2 / f"{a.tag}_rows.json", "w"), ensure_ascii=False); print(len(D), "组配好候选")
