"""第 11 步：用选字页读回的样本试训，按册留出验证（草案，不发布）。

    python train.py --result 逐格结果.tsv [--result 更早的 …] --out 结果.json

样本：逐格结果里「看过」的格，标签＝用户定的写法；同一来源+序号以最后一份为准。每组每类至少 4 格。
做法：嵌入（和出页同一个）＋逻辑回归（默认 C=8.0，对齐 cv `pair_clf.LR_C`，可用 `--c` 改；类别加权）。外层按册分折留出；门槛在训练折里再按册留出一遍，
取让有把握的格 0 错的最低门槛（仅快筛；正式按 diff/same 分别定门槛用 cv `scripts/build_pair_clf.py --per-pair-thresholds`）。再用全部样本训一次，套在同组没展示的格上，报有把握多少、和整理本同多少。
正式模型用 cv `scripts/build_pair_clf.py`（见 skill guji-near-group-flow 第五、六节），这里只看分不分得开、给多少。
"""
import argparse, csv, json, warnings, collections as C
import numpy as np
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression as LR
from sklearn.model_selection import GroupKFold
from common import D2
warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser(); ap.add_argument("--result", nargs="+", required=True); ap.add_argument("--out", default="train.json"); ap.add_argument("--c", type=float, default=8.0); a = ap.parse_args()
rows = {}
for f in a.result:
    for r in csv.DictReader(open(f), delimiter="\t"): rows[r["来源"], int(r["序号"])] = r
EC, OC = {}, {}
def emb(src): return EC.setdefault(src, np.load(D2 / f"{src}E.npy"))
TG = np.round(np.arange(.5, 1.0001, .01), 2)
mk = lambda: LR(C=a.c, max_iter=2000, class_weight="balanced")
def oof(X, y, g):
    cl = sorted(set(y)); p = np.zeros((len(y), len(cl)))
    for tr, te in GroupKFold(min(5, len(set(g)))).split(X, y, g):
        if len(set(y[tr])) < len(cl): p[te] = np.nan; continue
        p[te] = mk().fit(X[tr], y[tr]).predict_proba(X[te])
    return p, cl
def pickt(p, y, cl):
    ok = ~np.isnan(p[:, 0]); mx = p[ok].max(1); pr = np.array(cl)[p[ok].argmax(1)]
    for t in TG:
        c = mx >= t
        if not c.any(): return 1.01
        if not ((pr != y[ok]) & c).any(): return float(t)
    return 1.01
by = C.defaultdict(list)
for (src, i), r in rows.items(): by[r["组"]].append((src, i, r))
def run(p, L):
    lab = [(s, i, r["用户定的写法"], r["书"] + r["册"]) for s, i, r in L if r["结果"] == "看过"]
    un = [(s, i, r["整理本"]) for s, i, r in L if r["结果"] == "没展示"]
    cnt = C.Counter(x[2] for x in lab); keep = [k for k, v in cnt.items() if v >= 4]
    res = dict(p=p, lab=len(lab), cls=dict(cnt))
    if len(keep) < 2: res["note"] = "只见一种写法" if len(cnt) == 1 else "样本不足"; return res
    lab = [x for x in lab if x[2] in keep]; X = np.stack([emb(s)[i] for s, i, _, _ in lab]); y = np.array([x[2] for x in lab]); g = np.array([x[3] for x in lab])
    if len(set(g)) < 3: res["note"] = "册太少"; return res
    tot = bad = cov = 0
    for tr, te in GroupKFold(min(5, len(set(g)))).split(X, y, g):
        if len(set(y[tr])) < len(keep): continue
        pi, cl = oof(X[tr], y[tr], g[tr]); t = pickt(pi, y[tr], cl)
        m = mk().fit(X[tr], y[tr]); q = m.predict_proba(X[te]); pr = m.classes_[q.argmax(1)]; c = q.max(1) >= t
        tot += len(te); cov += int(c.sum()); bad += int(((pr != y[te]) & c).sum())
    pa, cl = oof(X, y, g); t = pickt(pa, y, cl); res.update(test=tot, give=cov, err=bad, th=t)
    if un:
        m = mk().fit(X, y); U = np.stack([emb(s)[i] for s, i, _ in un]); q = m.predict_proba(U); pr = m.classes_[q.argmax(1)]; c = q.max(1) >= t
        res.update(un=len(un), sure=int(c.sum()), same_ref=int((c & (pr == np.array([x[2] for x in un]))).sum()))
    return res
out = Parallel(4)(delayed(run)(p, L) for p, L in by.items())
json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=0)
t = [r for r in out if "test" in r]
print(C.Counter(r.get("note", "训了") for r in out), "留出", sum(r["test"] for r in t), "给字", sum(r["give"] for r in t), "错", sum(r["err"] for r in t))
for r in sorted(t, key=lambda r: (r["err"], -r["give"])):
    print(r["p"], "样", r["cls"], "留出", r["test"], "给", r["give"], "错", r["err"], "门槛", r["th"], "没展示", r.get("un"), "有把握", r.get("sure"), "同整", r.get("same_ref"))
