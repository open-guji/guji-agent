#!/usr/bin/env python3
"""零刻例新书的看图路：借同版式别书的人裁刻例当参照，三模型一致才算看图同意（只读，不写库）。

背景：新书（汉书）字形库几乎没有本书刻例，形近组没有看图依据，文意两路一致的格也放不了
（放行要第二个独立证据）。同版式（都是文渊阁抄本）的书刻风相同，借它的人裁刻例当参照就能出看图一票。
实测（汉书试点 12-06）：史記↔wyg 库互借，三模型一致同字的格错 0（人裁刻例本身标错的除外），
借异版（殿本、全唐文）则千干错一半——所以只借同版式。

两个子命令：
  calib  在「两个同版式刻例来源」之间互相留出，量每对的查准率，定每对阈值（零错的最小分差）。
  apply  对一批待审格（guji text crops 出的 items.tsv）出看图判，再和文意路、参校字合成结论。

用法（令牌走环境变量 GUJI_DATA_TOKEN_READ，见 gsecrets；不打印）：
  python3 borrow_vis.py calib --cv <open-guji-cv 根> --pairs 傅傳,千干,大太 \
      --donors 988g3f0wsu,glyphlib-wyg-v1 --work work/ --out calib.json
  python3 borrow_vis.py apply --cv <cv 根> --crops crops/items.tsv --text 两路文意.tsv \
      --donors 988g3f0wsu,glyphlib-wyg-v1 --calib calib.json --work work/ --out out.tsv
文意 tsv 表头至少含：u、字对、路1（文意路字）、状态（含「两路一致」「名地名」字样）、参校字（可空）。

阈值规则：同版式留出里，三模型同号且最小分差 ≥t 的格 0 错、且 ≥30 格的最小 t（候选 0.02/0.03/0.05/0.08）；
找不到的对（吕呂、閒間、閭閻 现状）不开。分差 = 与本字对两形各自刻例 top3 平均相似度之差。
结论只作「第二个独立证据」，写库仍走既定检查（放行闸、抽样 0 错、干跑）。
"""
import argparse, collections, csv, json, os, sys, urllib.request, urllib.error
from pathlib import Path
import numpy as np, cv2

BASE = "https://data.open-guji.com/v1/sql?branch=main"
MODELS = ["glyph_sim_wyg", "glyph_sim_base_v1", "glyph_sim_qtw_v2"]
TS = (0.02, 0.03, 0.05, 0.08)
MERGE = {"𫝊": "傳"}  # 傳 的简写异体，库里分开存，这里并为一形


def q(sql, params=None):
    toks = [os.environ.get(k) for k in ("GUJI_DATA_TOKEN_READ", "GUJI_DATA_TOKEN") if os.environ.get(k)]
    if not toks:
        sys.exit("要读令牌 GUJI_DATA_TOKEN_READ（先 eval gsecrets export）")
    err = None
    for t in toks:
        req = urllib.request.Request(BASE, data=json.dumps({"query": {"sql": sql, "params": params or []}}).encode(),
                                     headers={"authorization": "Bearer " + t, "content-type": "application/json",
                                              "user-agent": "guji-manager-d1"})
        try:
            j = json.loads(urllib.request.urlopen(req, timeout=180).read())
            return j["rows"]
        except urllib.error.HTTPError as e:
            err = e.read()[:300]
    sys.exit(f"中心库读失败：{err}")


def setup_cv(cv):
    sys.path.insert(0, str(Path(cv)))
    global load_net, embed, normalize_patch, WorkerSource
    from open_guji_cv.clustering.sim_cnn import load_net, embed
    from open_guji_cv.clustering.normalize import normalize_patch
    from open_guji_cv.datastore.client import WorkerSource


def embed_all(cv, model, arrs):
    net = load_net(str(Path(cv) / "models" / model / "model.pt"))
    X = embed(net, [normalize_patch(a).astype(np.float32) for a in arrs])
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)


def fetch_donors(chars, wss, work):
    """人裁刻例（label_status=human）及其图；图缓存在 work/img。"""
    img = Path(work) / "img"; img.mkdir(parents=True, exist_ok=True)
    meta = []
    chars = set(chars) | {k for k, v in MERGE.items() if v in chars}
    for ws in wss:
        for ch in sorted(chars):
            for iid, page, sha in q("SELECT instance_id,page,patch_sha FROM glyph_instances WHERE ws=? AND label=? "
                                    "AND label_status='human' AND patch_sha IS NOT NULL ORDER BY instance_id LIMIT 400",
                                    [ws, ch]):
                meta.append(dict(ws=ws, ch=MERGE.get(ch, ch), id=iid, page=page, sha=sha))
    need = list({m["sha"] for m in meta if not (img / f"{m['sha']}.png").exists()})
    src = WorkerSource(token=os.environ.get("GUJI_DATA_TOKEN_READ") or os.environ["GUJI_DATA_TOKEN"])
    for i in range(0, len(need), 300):
        for sha, data in src.fetch_blobs(need[i:i + 300], skip_missing=True):
            if data: (img / f"{sha}.png").write_bytes(data)
    meta = [m for m in meta if (img / f"{m['sha']}.png").exists()]
    arrs = [cv2.imread(str(img / f"{m['sha']}.png"), 0) for m in meta]
    return meta, arrs


def topk(x, D, k=3):
    return float(np.sort(D @ x)[::-1][:k].mean())


def margins(XS, i_vecs, a, b, Da, Db):
    return [topk(i_vecs[m], XS[m][Da]) - topk(i_vecs[m], XS[m][Db]) for m in MODELS]


def same_sign(ms):
    s = [1 if v > 0 else -1 for v in ms]
    return s[0] if len(set(s)) == 1 else 0


def cmd_calib(a):
    setup_cv(a.cv)
    pairs = a.pairs.split(","); wss = a.donors.split(",")
    meta, arrs = fetch_donors(set("".join(pairs)), wss, a.work)
    XS = {m: embed_all(a.cv, m, arrs) for m in MODELS}
    out = {}
    for p in pairs:
        x, y = p[0], p[1]; recs = []
        for tgt in wss:
            others = [w for w in wss if w != tgt]
            for i, m in enumerate(meta):
                if m["ws"] != tgt or m["ch"] not in (x, y): continue
                def don(ch):  # 别的来源全用；同来源的只用别的页
                    return [j for j, n in enumerate(meta) if n["ch"] == ch and (n["ws"] in others or (n["ws"] == tgt and n["page"] != m["page"]))]
                Da, Db = don(x), don(y)
                if tgt in wss and len(wss) > 1 and False: pass
                if len(Da) < 3 or len(Db) < 3: continue
                ms = margins(XS, {k: XS[k][i] for k in MODELS}, x, y, Da, Db)
                recs.append(dict(tgt=tgt, id=m["id"], ch=m["ch"], ok_if_a=(m["ch"] == x), ms=ms))
        t_ok = None; stat = {}
        for t in TS:
            n = err = 0
            for r in recs:
                s = same_sign(r["ms"])
                if s and min(abs(v) for v in r["ms"]) >= t:
                    n += 1; err += ((s == 1) != r["ok_if_a"])
            stat[t] = (n, err)
            if t_ok is None and err == 0 and n >= 30: t_ok = t
        out[p] = dict(n=len(recs), threshold=t_ok, stat={str(k): v for k, v in stat.items()},
                      errors=[dict(id=r["id"], ws=r["tgt"], label=r["ch"], ms=[round(v, 3) for v in r["ms"]])
                              for r in recs if same_sign(r["ms"]) and (same_sign(r["ms"]) == 1) != r["ok_if_a"]])
        print(p, "留出", len(recs), "阈值", t_ok, "各阈值(放,错)", stat, "疑似库里标错", len(out[p]["errors"]))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))


def red_box_crop(path):
    im = cv2.imread(path)
    b, g, r = [im[:, :, i].astype(int) for i in range(3)]
    ys, xs = np.where((r > 180) & (g < 90) & (b < 90))
    if not len(ys): return None
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    return cv2.cvtColor(im[y0 + 6:y1 - 5, x0 + 6:x1 - 5], cv2.COLOR_BGR2GRAY)  # 红框外扩 4px＋线宽，退回真框


def cmd_apply(a):
    setup_cv(a.cv)
    cal = json.loads(Path(a.calib).read_text())
    items = {r["u"]: r for r in csv.DictReader(open(a.crops), delimiter="\t")}
    base = Path(a.crops).parent
    rows = list(csv.DictReader(open(a.text), delimiter="\t"))
    pairs = sorted({r["字对"] for r in rows})
    wss = a.donors.split(",")
    meta, arrs = fetch_donors(set("".join(pairs)), wss, a.work)
    XS = {m: embed_all(a.cv, m, arrs) for m in MODELS}
    cells = [red_box_crop(str(base / items[r["u"]]["裁图"])) for r in rows]
    XC = {m: embed_all(a.cv, m, cells) for m in MODELS}
    hdr = ["u", "字对", "文意路", "参校字", "看图路", "三模型分差", "最小分差", "该对阈值", "结论"]
    out = []
    for k, r in enumerate(rows):
        p = r["字对"]; x, y = p[0], p[1]; text = r["路1"]; ref = r.get("参校字", "")
        Da = [j for j, n in enumerate(meta) if n["ch"] == x]; Db = [j for j, n in enumerate(meta) if n["ch"] == y]
        vis, mn, ms = None, 0.0, []
        if len(Da) >= 3 and len(Db) >= 3:
            ms = margins(XS, {m: XC[m][k] for m in MODELS}, x, y, Da, Db)
            s = same_sign(ms)
            if s: vis = x if s == 1 else y; mn = min(abs(v) for v in ms)
        t = (cal.get(p) or {}).get("threshold")
        name = "名地名" in r.get("状态", ""); agree2 = "两路一致" in r.get("状态", "")
        if text not in p: tier = "文意字不在字对内→留审"
        elif name: tier = "名地名→留审"
        elif not agree2: tier = "文意两路未一致→留审"
        elif vis and vis != text and mn >= 0.02: tier = "看图路反对→留审（先查切分／框）"
        elif vis == text and t is not None and mn >= t:
            tier = "A 文意＋参校＋看图三证一致→可放" if ref == text else "B 文意＋看图一致、参校不同或缺→可放"
        elif vis == text: tier = "C 看图同向但分差低于该对阈值（或该对未开）→留审"
        else: tier = "D 看图弃权或无参照→留审"
        out.append([r["u"], p, text, ref, vis or "分歧/无", " ".join(f"{v:+.3f}" for v in ms), f"{mn:.3f}", t, tier])
    with open(a.out, "w") as f:
        f.write("\t".join(hdr) + "\n")
        for o in out: f.write("\t".join(map(str, o)) + "\n")
    c = collections.Counter(o[-1].split(" ")[0] if o[-1][0] in "ABCD" else o[-1] for o in out)
    print(dict(c))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("calib"); c.add_argument("--cv", required=True); c.add_argument("--pairs", required=True)
    c.add_argument("--donors", required=True); c.add_argument("--work", default="work"); c.add_argument("--out", default="calib.json")
    c.set_defaults(f=cmd_calib)
    p = sub.add_parser("apply"); p.add_argument("--cv", required=True); p.add_argument("--crops", required=True)
    p.add_argument("--text", required=True); p.add_argument("--donors", required=True); p.add_argument("--calib", required=True)
    p.add_argument("--work", default="work"); p.add_argument("--out", default="out.tsv")
    p.set_defaults(f=cmd_apply)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
