#!/usr/bin/env python3
"""整簇判页出页：读格表 → 按字形聚类 → 出 index.html＋页数据（读回用）。

格表 TSV（带表头）必填列：pair（两个候选字，如 黃黄）、book、ws、vol、key（格键 册:页:列:格）、u、img（单字图路径，相对格表所在目录）。
可选列：ctrl（已废弃：用户 12-24 定不出复点／对照格；读到也不进页，人裁格请用 --exclude 剔掉）、cluster（已经分好簇就用它，不再聚类）。
别的列一律不进页面，尤其现书文、模型读数，免得影响人判。

用法：
  python3 build.py 格表.tsv --title "异体整簇判：史記五对" --page-id sj-yiti-1 --out 出页目录 \
      [--samples 样图目录] [--model <cv>/models/glyph_sim_wyg/model.pt] [--max 40] [--note 页头补充说明]
样图目录（可选）：<目录>/<字>/*.png，每字取前 5 张当刻形参考。
--model 给字形嵌入模型（要能 import open_guji_cv）；不给就用 24×24 灰度向量，分得差一些。
依赖：numpy、pillow。
"""
import argparse, base64, collections, csv, io, json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageOps

HERE = pathlib.Path(__file__).parent


def b64(path, width=120):
    im = ImageOps.autocontrast(Image.open(path).convert("L"), cutoff=1)
    im = im.resize((width, max(1, int(im.height * width / im.width))), Image.LANCZOS)
    bio = io.BytesIO()
    im.save(bio, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(bio.getvalue()).decode()


def unit(E):
    return E / (np.linalg.norm(E, axis=-1, keepdims=True) + 1e-9)


def pixel_features(paths):
    F = np.stack([255.0 - np.asarray(ImageOps.autocontrast(
        Image.open(p).convert("L").resize((24, 24), Image.BILINEAR), cutoff=1), dtype=np.float32).ravel()
        for p in paths])
    return unit(F - F.mean(1, keepdims=True))


def model_features(paths, model):
    from open_guji_cv.clustering import sim_cnn
    from open_guji_cv.clustering.normalize import normalize_patch
    net = sim_cnn.load_net(str(model))
    return unit(sim_cnn.embed(net, [normalize_patch(np.asarray(Image.open(p).convert("L"))) for p in paths]))


def kmeans(E, k, seed=0, runs=10):
    """单位向量上的 k-means（余弦）。"""
    rng = np.random.default_rng(seed)
    best, best_score = None, -np.inf
    for _ in range(runs):
        cen = E[rng.choice(len(E), k, replace=False)]
        for _ in range(50):
            lab = (E @ cen.T).argmax(1)
            new = unit(np.stack([E[lab == j].sum(0) if (lab == j).any() else cen[j] for j in range(k)]))
            if np.allclose(new, cen):
                break
            cen = new
        score = (E @ cen.T).max(1).sum()
        if score > best_score:
            best, best_score = (E @ cen.T).argmax(1), score
    return best


def split(E, idx, size):
    """递归二分到每簇不超过 size 格。"""
    if len(idx) <= size:
        return [idx]
    lab = kmeans(E[idx], 2)
    a, b = [i for i, x in zip(idx, lab) if x == 0], [i for i, x in zip(idx, lab) if x == 1]
    if not a or not b:  # 全一样分不开：按序对半
        a, b = idx[:len(idx) // 2], idx[len(idx) // 2:]
    return split(E, a, size) + split(E, b, size)


def cluster(E, size):
    n = len(E)
    if n < 12:
        return [list(range(n))]
    k = max(2, math.ceil(n / size))
    lab = kmeans(E, k)
    return [c for j in range(k) if (lab == j).any() for c in split(E, [i for i in range(n) if lab[i] == j], size)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table")
    ap.add_argument("--title", required=True)
    ap.add_argument("--page-id", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples")
    ap.add_argument("--model")
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--note", default="")
    ap.add_argument("--big", type=int, default=0)
    ap.add_argument("--skip-align", action="store_true", help="跳过 u+书文现址框对位核（须在交页说明里写明为什么）")
    ap.add_argument("--exclude", action="append", default=[], help="人裁名单 TSV（有 册/ws 与 u 列，或 key 列）；名单里的格不进页，不进簇（不要用 ctrl 列做过滤：ctrl 是混进簇的对照格）")
    a = ap.parse_args()
    table = pathlib.Path(a.table)
    rows = list(csv.DictReader(table.open(encoding="utf-8-sig"), delimiter="\t"))
    need = {"pair", "book", "ws", "vol", "key", "u", "img"}
    if not rows or need - set(rows[0]):
        sys.exit(f"格表缺列：{sorted(need - set(rows[0] if rows else []))}")
    no_u = [r["key"] for r in rows if not r["u"].strip()]
    if no_u:
        sys.exit(f"{len(no_u)} 格没有 u，先补 u 再出页：{no_u[:5]}")
    if not a.skip_align:
        import align_check
        cnt, bad, fix = align_check.check(rows)
        print(f"对位核：{dict(cnt)}", file=sys.stderr)
        if bad:
            sys.exit(f"对位核有 {len(bad)} 格不过，先修再出页（取框一律以书文现址框为准）：{bad[:8]}")
    excl_u, excl_k = set(), set()
    for ex in a.exclude:
        for er in csv.DictReader(open(ex, encoding="utf-8-sig"), delimiter="\t"):
            if (er.get("u") or "").strip():
                excl_u.add((str(er.get("册") or er.get("vol") or "").lstrip("0"), str(er["u"]).strip()))
            for kk in ("key", "格键", "现址"):
                if (er.get(kk) or "").strip():
                    excl_k.add(er[kk].strip())
    if excl_u or excl_k:
        keep = [r for r in rows if r["key"] not in excl_k and (str(r["vol"]).lstrip("0"), str(r["u"]).strip()) not in excl_u]
        print(f"按人裁名单剔 {len(rows) - len(keep)} 格", file=sys.stderr)
        rows = keep
    for r in rows:
        r["path"] = table.parent / r["img"]

    by = collections.defaultdict(list)
    for r in rows:
        by[(r["ws"], r["book"], r["pair"], r.get("part") or "")].append(r)
    groups, data_groups = [], []
    for (ws, book, pair, part), rs in sorted(by.items(), key=lambda kv: (kv[0][3], kv[0][2])):
        forms = list(pair)
        if len(forms) not in (2, 3):
            sys.exit(f"pair 要 2 或 3 个字：{pair!r}")
        paths = [r["path"] for r in rs]
        E = model_features(paths, a.model) if a.model else pixel_features(paths)
        if rs[0].get("cluster"):
            named = collections.defaultdict(list)
            for i, r in enumerate(rs):
                named[r["cluster"]].append(i)
            clusters = list(named.values())
        else:
            clusters = sorted(cluster(E, a.max), key=len, reverse=True)
        samples = {}
        for f in forms:
            if a.samples:
                samples[f] = [b64(p, 90) for p in sorted((pathlib.Path(a.samples) / f).glob("*.png"))[:5]]
        for n, idx in enumerate(clusters, 1):
            cen = unit(E[idx].mean(0))
            idx = sorted(idx, key=lambda i: float(E[i] @ cen))  # 最不像的排前
            outs = set(idx[:min(4, len(idx) // 5)])
            # 存档 id 只许 ASCII，汉字转码位
            gid = f"cg_{ws}_{''.join(f'{ord(c):x}' for c in pair)}_{(part or 'x').lower()}{n}"
            g = dict(gid=gid, book=book, ws=ws, pair=pair, forms=forms, cluster_no=str(n), part=part, **({"type": rs[0]["type"]} if (rs[0].get("type") or "").strip() else {}), **({"note": rs[0]["note"]} if rs[0].get("note") else {}),
                     cluster_method="sim_cnn_kmeans" if a.model else "pixel24_kmeans")
            cells = [dict(k=rs[i]["key"], u=int(rs[i]["u"]), vol=rs[i]["vol"], img=b64(rs[i]["path"]), **({"big": b64(rs[i]["path"], a.big)} if a.big else {}), out=i in outs)
                     for i in idx]
            groups.append(dict(g, cells=cells, samples=samples))
            data_groups.append(dict(g, cells=[
                dict(k=rs[i]["key"], u=int(rs[i]["u"]), ctrl="",
                     loc=dict(ws=ws, vol=rs[i]["vol"], cell=rs[i]["key"])) for i in idx]))

    D = dict(page_type="cluster_judge", tpl_version="2.0.0", page_id=a.page_id, coll="cluster_judge",
             note=a.note, groups=groups)
    title = a.title.replace("&", "&amp;").replace("<", "&lt;")
    html = (HERE / "tpl.html").read_text(encoding="utf-8").replace("__TITLE__", title).replace(
        "__DATA__", json.dumps(D, ensure_ascii=False).replace("<", "\\u003c"))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "页数据.json").write_text(json.dumps(dict(D, groups=data_groups), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(groups)} 张卡、{len(rows)} 格、{len(html) / 1e6:.1f} MB → {out}")
    for g in groups:
        print(f"  {g['gid']} {g['pair']} {len(g['cells'])} 格")


if __name__ == "__main__":
    main()
