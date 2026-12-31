"""第 7 步：把每组的格分成「行」，每行出一张拼图（每行最多 10 张），写 d2/<tag>_rows.json 和 page_<tag>/s/<组>.jpg。

    python rows.py --tag p6                       # 字组：按整理本字分行，按数量 KMeans 拆 1–4 行，每行挑最可疑的 10 张
    python rows.py --tag p6 --all                 # 新字对：每组按整理本字分，格全部摆出来（每 10 张一行）
    python rows.py --tag p7 --revisit p5 --groups 暴𭧂 冐冒 …   # 补看：上一页某几组当时没展示的格全部摆出来，预选＝用户上次定的写法
    python rows.py --tag p6 --prior               # 先跑 auto.py prior：按模型预标分行（不按整理本），预选＝预标，
                                                  # 每行只摆把握最低的 3 张＋簇代表；预标全是一种写法且有把握的组只摆一行 6 张让人认
    python rows.py --tag p7 --audit p6            # 抽检：auto.py propagate 自动给的格每组抽几张，预选＝模型判的写法

行的预选写法 to：默认整理本字；--revisit 时取读回的写法（d2/<旧tag>_answers.json，由 readback.py 写）。
只有「展示过」的格（行里 t 列表）读回后才能当训练样本。
"""
import argparse, json, os, collections as C
import numpy as np
from PIL import Image, ImageOps
from common import D2, WORK
N = 10; T = 92
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--all", action="store_true")
ap.add_argument("--revisit"); ap.add_argument("--groups", nargs="*", default=[]); ap.add_argument("--prior", action="store_true")
ap.add_argument("--audit"); a = ap.parse_args()

def chunks(l):
    k = (len(l) + N - 1) // N; return [l[j * len(l) // k:(j + 1) * len(l) // k] for j in range(k)]
def show(q, F):
    from sklearn.cluster import KMeans
    Y = F[q]; d = ((Y - Y.mean(0)) ** 2).sum(1); o = q[np.argsort(-d)]
    if len(o) <= N: return list(o)
    R = o[3:]; z = min(7, len(R)); km = KMeans(z, n_init=2, random_state=0).fit(F[R])
    return list(o[:3]) + [R[km.labels_ == x][0] for x in range(z) if (km.labels_ == x).any()]

out = []
if a.audit:
    old = {x["p"]: x for x in json.load(open(D2 / f"{a.audit}_rows.json"))}; au = json.load(open(D2 / f"{a.audit}_audit.json"))
    for p, l in au.items():
        by = C.defaultdict(list)
        for c, to in l: by[to].append(int(c))
        S = [dict(t=ch, cells=ch, to=to, n=len(ch)) for to, cs in by.items() for ch in chunks(cs)]
        if S: x = old.get(p, {}); out.append(dict(p=p, t="抽检", v=x.get("v"), src=a.audit, n=sum(s["n"] for s in S), s=S))
elif a.revisit:
    old = json.load(open(D2 / f"{a.revisit}_rows.json")); ans = json.load(open(D2 / f"{a.revisit}_answers.json"))
    src = old[0].get("src", a.revisit) if old else a.revisit
    for x in old:
        if x["p"] not in a.groups: continue
        S = []
        for s in x["s"]:
            to = ans.get(s["id"], {}).get("to", s["to"]); to = s["to"] if to in ("", "混着") else to
            un = [c for c in s["cells"] if c not in s["t"]]
            for ch in (chunks(un) if un else []): S.append(dict(t=ch, cells=ch, to=to, n=len(ch)))
        if S: out.append(dict(p=x["p"], t="补看", v=x.get("v"), src=x.get("src", a.revisit), n=sum(s["n"] for s in S), s=S))
else:
    O = json.load(open(D2 / f"{a.tag}.json")); E = np.load(D2 / f"{a.tag}E.npy"); PR = json.load(open(D2 / f"{a.tag}_PR.json"))
    PRI = json.load(open(D2 / f"{a.tag}_prior.json")) if a.prior else None
    G = C.defaultdict(list)
    for i, o in enumerate(O):
        if not o["h"]: G[o["g"]].append(i)
    for g, p, n, t in PR:
        ix = G[g]
        if len(ix) < (1 if a.all else 8): continue
        by = C.defaultdict(list)
        pc = (lambda i: PRI["cells"].get(str(i), {})) if PRI else (lambda i: {})
        for i in ix: by[pc(i).get("pred") or O[i]["ref"] or ""].append(i)
        S = []
        if PRI and PRI["groups"].get(p, {}).get("route") == "单一" and len(by) == 1:
            (c, l), = by.items(); rs = np.random.default_rng(0).permutation(l)[:6]
            S.append(dict(n=len(l), t=[int(z) for z in rs], cells=[int(z) for z in l], to=c))
            out.append(dict(p=p, t=t, g=g, src=a.tag, n=len(l), s=S, prior="单一")); continue
        for c, l in sorted(by.items(), key=lambda z: -len(z[1])):
            l = np.array(l); F = E[l]
            if a.all:
                d = ((F - F.mean(0)) ** 2).sum(1); q = [int(i) for i in l[np.argsort(-d)]]
                for ch in chunks(q): S.append(dict(t=ch, cells=ch, to=c, n=len(ch)))
                continue
            if len(l) < 3: continue
            from sklearn.cluster import KMeans
            k = 1 if len(l) < 30 else 2 if len(l) < 90 else 3 if len(l) < 220 else 4
            lab = KMeans(k, n_init=4, random_state=0).fit_predict(F) if k > 1 else np.zeros(len(l), int)
            for j in range(k):
                q = np.where(lab == j)[0]
                if not len(q): continue
                if PRI:   # 把握最低的 3 张＋簇代表
                    pp = np.array([pc(int(l[z])).get("p", 0) for z in q]); low = list(q[np.argsort(pp)][:3])
                    rest = [z for z in show(q, F) if z not in low]; t_ = low + rest[:N - len(low)]
                else: t_ = show(q, F)
                S.append(dict(n=len(q), t=[int(l[z]) for z in t_], cells=[int(l[z]) for z in q], to=c))
        if S: out.append(dict(p=p, t=t, g=g, src=a.tag, n=sum(s["n"] for s in S), s=S))
out.sort(key=lambda x: -x["n"])
pg = WORK / f"page_{a.tag}/s"; pg.mkdir(parents=True, exist_ok=True)
for f in pg.glob("*.jpg"): os.remove(f)
for pi, x in enumerate(out):
    x["i"] = pi; S = x["s"]; I = Image.new("L", (N * T, len(S) * T), 255); O = json.load(open(D2 / f"{x['src']}.json"))
    for y, s in enumerate(S):
        s["id"] = f"{a.tag}_{pi}_{y}"; s["bk"] = dict(C.Counter(O[c]["w"][-2:] for c in s["cells"]))
        for z0, i in enumerate(s["t"]):
            m = ImageOps.autocontrast(Image.open(WORK / f"crops_{x['src']}/{i}.png"), cutoff=1); z = min((T - 6) / m.width, (T - 6) / m.height)
            m = m.resize((max(1, int(m.width * z)), max(1, int(m.height * z))), Image.LANCZOS); I.paste(m, (z0 * T + (T - m.width) // 2, y * T + (T - m.height) // 2))
    I.save(pg / f"{pi}.jpg", quality=82)
json.dump(out, open(D2 / f"{a.tag}_rows.json", "w"), ensure_ascii=False)
print(len(out), "组", sum(len(x["s"]) for x in out), "行", sum(x["n"] for x in out), "格", C.Counter(x["t"] for x in out))
