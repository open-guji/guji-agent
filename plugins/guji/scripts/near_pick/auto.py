"""形近字组自动预标、分流、传播（少让用户点）。和 rows.py／readback.py 配合用，中间文件照旧在 d2/。

    python auto.py fonts --tag p6 [--model glyph_sim_wyg]          # 标准字体渲染 → 嵌入（缓存 d2/fontproto_<模型>.npz）
    python auto.py bank-init --feats feats.npz --meta meta.pkl --bank 标注库_wyg.npz   # 一次性：用已有点选/人裁建标注库
    python auto.py prior --tag p6 --bank 标注库_wyg.npz           # 出页前：每格预标＋把握，每组分流 → d2/<tag>_prior.json
    python rows.py --tag p6 --prior                                  # 按预标分行，只摆簇心和没把握的格
    （出页、点选、readback.py 照旧）
    python auto.py propagate --tag p6 --result 逐格结果.tsv --bank 标注库_wyg.npz --out <目录>
                                                                     # 读回后：用看过的格训，传给没展示的格；自检；抽检名单
    python auto.py bank-add --tag p6 --result 逐格结果.tsv --bank 标注库_wyg.npz      # 看过的格进标注库，下一本书直接用

做法（2026-12-31 实验，见 ai-team `domain/CV/形近字/自动化-1231/`）：
- 每组一个逻辑回归，训练样本＝本书用户点过的格（权 1）＋别的书标注库里同组的格（权 0.5，异体组只收用户点选）＋
  19 套标准字体 × 3 种笔粗的渲染（权 0.3）。在已标的 6,265 格上：每形只标 2 格就和原来每形标 8 格一样准，放得更多。
- 自检：本组人标格留一，留一判错且把握过门槛 → 本组不自动给（多半是刻形两可或标签按文意，如 户戸、傳𫝊、大太）。
- 门槛：异形 p≥0.98（实验错约 1.3%，用户 12-29：异形可放宽、不要求 0 错），异义 p≥0.995 且只出草案（异义按图给字仍走
  cv build_pair_clf 的按对门槛）。没把握的格留待审／交文意，不硬给。
- 每组自动给的格随机抽几格进下一页一行「抽检」，抽出错就整组撤回自动给字。
标签只来自用户点选和人裁；本脚本自己判的字不回灌进标注库（bank-add 只收「看过」）。
"""
import argparse, csv, json, sys, collections as C
from pathlib import Path
import numpy as np
from common import CV, D2, WORK, BOOKS

FONTS = [  # (名, 路径, ttc 序号)；缺的字体跳过
    ("Jigmo", CV / "fonts/jigmo/Jigmo.ttf", 0), ("Jigmo2", CV / "fonts/jigmo/Jigmo2.ttf", 0), ("Jigmo3", CV / "fonts/jigmo/Jigmo3.ttf", 0),
    ("GenRyuMin", CV / "fonts/genmin/GenRyuMin2TC-R.otf", 0), ("GenWanMin", CV / "fonts/genmin/GenWanMin2TC-R.otf", 0),
    ("GenYoMin", CV / "fonts/genmin/GenYoMin2TC-R.otf", 0), ("IMing", CV / "fonts/iming/I.Ming-8.10.ttf", 0),
    ("TWSung", Path("/usr/share/fonts/truetype/cns11643/TW-Sung-98_1.ttf"), 0),
    ("TWSungB", Path("/usr/share/fonts/truetype/cns11643/TW-Sung-Ext-B-98_1.ttf"), 0),
    ("TWSungP", Path("/usr/share/fonts/truetype/cns11643/TW-Sung-Plus-98_1.ttf"), 0),
    ("NotoJP", Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"), 0),
    ("NotoKR", Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"), 1),
    ("NotoSC", Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"), 2),
    ("NotoTC", Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"), 3),
    ("NotoTCb", Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"), 3),
    ("HanaA", Path("/usr/share/fonts/truetype/hanazono/HanaMinA.ttf"), 0), ("HanaB", Path("/usr/share/fonts/truetype/hanazono/HanaMinB.ttf"), 0),
    ("UMing", Path("/usr/share/fonts/truetype/arphic/uming.ttc"), 0), ("UKai", Path("/usr/share/fonts/truetype/arphic/ukai.ttc"), 0),
]
W_FONT, W_BANK, LR_C = 0.3, 0.5, 100.0
TH = {"V": 0.98, "D": 0.995}

def l2(X): X = np.asarray(X, np.float64); return X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)

# ---------- 字体原型 ----------
def font_protos(chars, model):
    """返回 {字: (k,128) 嵌入}；没算过的字现算并并进缓存。"""
    path = D2 / f"fontproto_{model}.npz"; have = {}
    if path.exists():
        z = np.load(path); have = {c: z["E"][z["ch"] == c] for c in set(z["ch"].tolist())}
    need = sorted(set(chars) - set(have))
    if need:
        sys.path.insert(0, str(CV))
        from PIL import Image, ImageDraw, ImageFont
        from fontTools.ttLib import TTFont, TTCollection
        from open_guji_cv.clustering.normalize import normalize_patch
        from open_guji_cv.clustering import sim_cnn
        P, ch = [], []
        for nm, p, i in FONTS:
            if not p.exists(): continue
            f = TTCollection(str(p)).fonts[i] if str(p).endswith(".ttc") else TTFont(str(p), lazy=True)
            cm = set(f.getBestCmap()); font = ImageFont.truetype(str(p), 220, index=i)
            for c in need:
                if ord(c) not in cm: continue
                for sw in (0, 4, 9):
                    im = Image.new("L", (384, 384), 255); d = ImageDraw.Draw(im); bb = d.textbbox((0, 0), c, font=font)
                    d.text(((384 - bb[2] - bb[0]) // 2, (384 - bb[3] - bb[1]) // 2), c, fill=0, font=font, stroke_width=sw, stroke_fill=0)
                    a = np.asarray(im)
                    if (a < 128).sum() < 30: continue
                    P.append(normalize_patch(np.asarray(im.resize((96, 96), Image.LANCZOS)))); ch.append(c)
        if P:
            E = l2(sim_cnn.embed(sim_cnn.load_net(str(CV / f"models/{model}/model.pt")), P)).astype(np.float32)
            for c in set(ch): have[c] = E[np.array(ch) == c]
        allc = sorted(have); np.savez_compressed(path, ch=np.array([c for c in allc for _ in range(len(have[c]))]),
                                                 E=np.concatenate([have[c] for c in allc]) if allc else np.zeros((0, 128), np.float32))
    return {c: have[c] for c in chars if c in have and len(have[c])}

def font_scores(X, forms, FPd, topk=3):
    S = np.full((len(X), len(forms)), -1.0)
    for j, c in enumerate(forms):
        if c in FPd: s = X @ l2(FPd[c]).T; S[:, j] = np.sort(s, 1)[:, -min(topk, s.shape[1]):].mean(1)
    return S

# ---------- 标注库 ----------
def load_bank(p):
    if not Path(p).exists(): return dict(E=np.zeros((0, 128), np.float32), y=np.array([], str), book=np.array([], str), vol=np.array([], str), grp=np.array([], str), src=np.array([], str), key=np.array([], str))
    z = np.load(p); return {k: z[k] for k in z.files}
def save_bank(p, B): np.savez_compressed(p, **B)

def fit_predict(forms, Xl, yl, Xb, yb, FPd, Xq):
    """本书人标格＋别书标注库＋字体渲染，训一个多类 LR，返回 Xq 的概率 (n, len(forms))。"""
    from sklearn.linear_model import LogisticRegression
    Xs, ys, ws = [Xl, Xb], [yl, yb], [np.ones(len(yl)), np.full(len(yb), W_BANK)]
    for c in forms:
        if c in FPd: Xs.append(l2(FPd[c])); ys.append(np.array([c] * len(FPd[c]))); ws.append(np.full(len(FPd[c]), W_FONT))
    X = np.vstack([x for x in Xs if len(x)]); y = np.concatenate([x for x in ys if len(x)]); w = np.concatenate([x for x in ws if len(x)])
    P = np.zeros((len(Xq), len(forms)))
    if len(set(y)) < 2: P[:, forms.index(y[0]) if len(y) and y[0] in forms else 0] = 1; return P
    import warnings; warnings.filterwarnings("ignore")
    m = LogisticRegression(C=LR_C, max_iter=2000).fit(X, y, sample_weight=w); p = m.predict_proba(Xq)
    for j, c in enumerate(m.classes_):
        if c in forms: P[:, forms.index(c)] = p[:, j]
    return P

def group_forms(x, O, B):
    """一组要分的写法：本组字（p）＋候选 v 里在标注库或整理本里真出现过的。"""
    cells = [c for s in x["s"] for c in s["cells"]]
    seen = set(B["y"][B["grp"] == x["p"]].tolist()) | {O[c]["ref"] for c in cells if O[c].get("ref")}
    forms = list(dict.fromkeys(list(x["p"]) + [c for c in (x.get("v") or []) if c in seen]))
    return [c for c in forms if len(c) == 1]

# ---------- 子命令 ----------
def cmd_fonts(a):
    chars = set(a.chars or "")
    if a.tag:
        for x in json.load(open(D2 / f"{a.tag}_rows.json")): chars |= set(x["p"]) | set(x.get("v") or [])
    d = font_protos(sorted(c for c in chars if len(c) == 1), a.model); print(len(d), "字有字体原型", "缺", sorted(chars - set(d)))

def cmd_bank_init(a):
    import pickle
    F = np.load(a.feats); M = pickle.load(open(a.meta, "rb")); E = l2(F[a.key])
    sys.path.insert(0, str(Path(a.feats).parent)); grp = {}
    try:
        from groups import G, VARG  # 算法对比-1229 的字组名单
        for g in G:
            for c in g: grp.setdefault(c, g)
    except ImportError: VARG = set()
    keep = [i for i, m in enumerate(M) if not (grp.get(m["y"]) in VARG and m["src"] == "lib")]   # 异体组不收库人裁
    B = dict(E=E[keep].astype(np.float32), y=np.array([M[i]["y"] for i in keep]), book=np.array([M[i]["book"] for i in keep]),
             vol=np.array([M[i]["vol"] for i in keep]), grp=np.array([grp.get(M[i]["y"], "") for i in keep]),
             src=np.array([M[i]["src"] for i in keep]), key=np.array([M[i]["id"] for i in keep]))
    save_bank(a.bank, B); print("标注库", len(keep), "格", C.Counter(B["src"].tolist()))

def _ctx(a):
    O = json.load(open(D2 / f"{a.tag}.json")); E = l2(np.load(D2 / f"{a.tag}E.npy")); R = json.load(open(D2 / f"{a.tag}_rows.json"))
    B = load_bank(a.bank) if a.bank else load_bank("")
    return O, E, R, B

def _bank_for(B, x, forms, skip_keys, holdout=None):
    """标注库里同组写法的格（按写法找，不靠组名）；本页自己的格不算，评测时 --holdout-book 整本书不用。"""
    m = np.isin(B["y"], forms) & ~np.isin(B["key"], list(skip_keys))
    if holdout: m &= B["book"] != holdout
    if x.get("t") == "异体": m &= B["src"] != "lib"
    return B["E"][m].astype(np.float64), B["y"][m]

def cmd_prior(a):
    O, E, R, B = _ctx(a); out = {"cells": {}, "groups": {}}
    chars = {c for x in R for c in group_forms(x, O, B)}; FPd = font_protos(sorted(chars), a.model)
    for x in R:
        forms = group_forms(x, O, B); cells = sorted({c for s in x["s"] for c in s["cells"]})
        if len(forms) < 2: out["groups"][x["p"]] = dict(route="单一", forms=forms); continue
        X = E[cells]; kind = "D" if x["t"] in ("异义", "新") else "V"
        Xb, yb = _bank_for(B, x, forms, {_key(O[c]) for c in cells}, a.holdout_book)
        P = fit_predict(forms, np.zeros((0, X.shape[1])), np.array([], str), Xb, yb, FPd, X)
        S = font_scores(X, forms, FPd); fo = np.argsort(-S, 1)
        pr = [forms[j] for j in P.argmax(1)]; pm = P.max(1)
        for k, c in enumerate(cells):
            o = O[c]
            out["cells"][str(c)] = dict(pred=pr[k], p=round(float(pm[k]), 4), font=forms[fo[k, 0]],
                                       font_mg=round(float(S[k, fo[k, 0]] - S[k, fo[k, 1]]), 4), ref=o.get("ref") or "", top=o.get("c") or "")
        agree = np.mean([out["cells"][str(c)]["pred"] == (O[c].get("ref") or "") for c in cells])
        cnt = C.Counter(pr); route = "可分"
        if len(cnt) == 1 and pm.min() >= TH[kind]: route = "单一"
        out["groups"][x["p"]] = dict(route=route, kind=kind, forms=forms, n=len(cells), pred=dict(cnt), sure=int((pm >= TH[kind]).sum()),
                                     agree_ref=round(float(agree), 3), bank=int(len(yb)))
    json.dump(out, open(D2 / f"{a.tag}_prior.json", "w"), ensure_ascii=False)
    g = out["groups"]; print(len(g), "组", C.Counter(v["route"] for v in g.values()), "有把握格", sum(v.get("sure", 0) for v in g.values()), "/", sum(v.get("n", 0) for v in g.values()))

def _key(o): return f"U:{o['w']}:{o['v']}:{o['u']}"

def _read_result(paths):
    rows = {}
    for f in paths:
        for r in csv.DictReader(open(f), delimiter="\t"): rows[r["来源"], int(r["序号"])] = r
    return rows

def cmd_propagate(a):
    O, E, R, B = _ctx(a); rows = _read_result(a.result); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0); by = C.defaultdict(list)
    for (src, i), r in rows.items():
        if src == a.tag: by[r["组"]].append((i, r))
    chars = {c for x in R for c in group_forms(x, O, B)}; FPd = font_protos(sorted(chars), a.model)
    res, summ, audit = [], [], {}
    for x in R:
        L = by.get(x["p"]) or []
        if not L: continue
        kind = "D" if x["t"] in ("异义", "新") else "V"; th = a.th or TH[kind]
        lab = [(i, r["用户定的写法"]) for i, r in L if r["结果"] == "看过" and r["用户定的写法"]]
        un = [i for i, r in L if r["结果"] == "没展示"]
        forms = list(dict.fromkeys(group_forms(x, O, B) + [y for _, y in lab]))
        Xb, yb = _bank_for(B, x, forms, {_key(O[i]) for i, _ in L}, a.holdout_book)
        li = np.array([i for i, _ in lab], int); ly = np.array([y for _, y in lab])
        st = dict(组=x["p"], 类=kind, 看过=len(lab), 没展示=len(un), 写法=dict(C.Counter(ly.tolist())))
        if len(set(ly)) == 1 and len(un):
            # 看过的全是一种写法：模型仍要判（可能有别的写法藏在没展示里），字体＋标注库能补另一类
            pass
        # 自检：留一
        bad = 0
        for j in range(len(li)):
            m = np.ones(len(li), bool); m[j] = False
            if not m.any(): continue
            p = fit_predict(forms, E[li[m]], ly[m], Xb, yb, FPd, E[li[j:j + 1]])[0]
            if forms[p.argmax()] != ly[j] and p.max() >= th: bad += 1
        st["留一高把握错"] = bad
        if not len(un): summ.append(st); continue
        P = fit_predict(forms, E[li], ly, Xb, yb, FPd, E[un]); pr = np.array([forms[j] for j in P.argmax(1)]); pm = P.max(1)
        S = font_scores(E[un], forms, FPd); fo = np.argsort(-S, 1); fp = np.array([forms[j] for j in fo[:, 0]]); fmg = S[np.arange(len(un)), fo[:, 0]] - S[np.arange(len(un)), fo[:, 1]]
        ok = (pm >= th) & ~((fmg > .05) & (fp != pr)) & (bad == 0)
        st.update(自动给=int(ok.sum()), 留待审=int((~ok).sum()), 自动给写法=dict(C.Counter(pr[ok].tolist())))
        if ok.any():
            na = min(a.audit, max(2, int(np.ceil(ok.sum() * .1))), int(ok.sum()))   # 每组抽 10%，至少 2 格，至多 --audit 格
            pick = rng.choice(np.where(ok)[0], na, replace=False); audit[x["p"]] = [[int(un[k]), str(pr[k])] for k in pick]
        for k, c in enumerate(un):
            o = O[c]; res.append([x["p"], kind, c, BOOKS.get(o["w"], o["w"]), o["v"], o.get("cell", ""), o["u"], o.get("id", ""), o.get("c", ""), o.get("ref") or "",
                                  pr[k], round(float(pm[k]), 4), "自动给" if ok[k] else "留待审", "抽检" if c in {z for z, _ in audit.get(x["p"], [])} else ""])
        summ.append(st)
    with open(out / "传播结果.tsv", "w") as fh:
        w = csv.writer(fh, delimiter="\t"); w.writerow(["组", "类", "序号", "书", "册", "格", "u", "单号", "首选", "整理本", "模型判", "把握", "处理", "抽检"]); w.writerows(res)
    json.dump(dict(groups=summ, audit=audit, th=TH, note="自动给＝按图给写法的草案；落字照梳理线程的批次规矩；抽检名单进下一页"), open(out / "传播汇总.json", "w"), ensure_ascii=False, indent=0)
    json.dump(audit, open(D2 / f"{a.tag}_audit.json", "w"), ensure_ascii=False)
    n_un = sum(s["没展示"] for s in summ); n_ok = sum(s.get("自动给", 0) for s in summ)
    print(len(summ), "组；没展示", n_un, "格，自动给", n_ok, f"（{n_ok / max(1, n_un):.0%}）；留一出错停自动的组", sum(s["留一高把握错"] > 0 for s in summ), "；抽检", sum(map(len, audit.values())), "格")

def cmd_bank_add(a):
    O, E, R, B = _ctx(a); rows = _read_result(a.result); grp = {x["p"]: x for x in R}; add = C.defaultdict(list)
    have = set(B["key"].tolist())
    for (src, i), r in rows.items():
        if src != a.tag or r["结果"] != "看过" or not r["用户定的写法"]: continue
        o = O[i]; key = _key(o)
        if key in have: continue
        for k, v in dict(E=E[i].astype(np.float32), y=r["用户定的写法"], book=r["书"], vol=r["书"] + str(r["册"]), grp=r["组"], src=a.tag, key=key).items(): add[k].append(v)
    if add:
        for k in B: B[k] = np.concatenate([B[k], np.array(add[k]) if k != "E" else np.stack(add[k])]) if len(B[k]) else (np.stack(add[k]) if k == "E" else np.array(add[k]))
    save_bank(a.bank, B); print("加入", len(add.get("y", [])), "格；标注库共", len(B["y"]))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("fonts"); p.add_argument("--tag"); p.add_argument("--chars"); p.add_argument("--model", default="glyph_sim_wyg")
    p = sp.add_parser("bank-init"); p.add_argument("--feats", required=True); p.add_argument("--meta", required=True); p.add_argument("--key", default="E_wyg"); p.add_argument("--bank", required=True)
    for nm in ("prior", "propagate", "bank-add"):
        p = sp.add_parser(nm); p.add_argument("--tag", required=True); p.add_argument("--bank", default=""); p.add_argument("--model", default="glyph_sim_wyg")
        p.add_argument("--holdout-book", help="只给评测用：标注库里这本书的格一律不用")
        if nm != "prior": p.add_argument("--result", nargs="+", required=True)
        if nm == "propagate": p.add_argument("--out", required=True); p.add_argument("--audit", type=int, default=6); p.add_argument("--th", type=float)
    a = ap.parse_args()
    {"fonts": cmd_fonts, "bank-init": cmd_bank_init, "prior": cmd_prior, "propagate": cmd_propagate, "bank-add": cmd_bank_add}[a.cmd](a)
