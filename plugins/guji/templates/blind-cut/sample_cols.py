#!/usr/bin/env python3
"""从产物包抽验收样本列（随机分层、固定种子），给 blind_col.py crop 用。

分层：plain（纯单字列）／jiazhu（含雙行小注或单行小注的列）；人钉列（row_segment 带 manual_cells 旗）单独列出，
不进抽样（它们走「钉列 pinned_exact=100%」另一道闸）。空列、整列空白不抽。每层各按页型无关随机抽；--n 是总列数目标，
按层占比分配，但夹注层不少于 --min-jiazhu（缺省 60，层内不足就全取＝普查）。

用法：
  python sample_cols.py --products <产物根>/<书> --n 100 --seed 20261210 --out sample.json
输出 sample.json：{"seed","n_requested","strata":{"plain":["页:列",…],"jiazhu":[…]},"pinned":[…],"pages":[…],"population":{…}}
再 `blind_col.py fetch --pages <pages 逗号串>`、`blind_col.py crop --cols <两层合并>`。
"""
import argparse, json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--products", required=True); ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261210); ap.add_argument("--min-jiazhu", type=int, default=60)
    ap.add_argument("--pages", default="", help="只在这些页里抽，如 1-50,70（缺省全册）")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.products) / "row_segment"
    want = None
    if a.pages:
        want = set()
        for part in a.pages.split(","):
            lo, _, hi = part.partition("-")
            want.update(range(int(lo), int(hi or lo) + 1))
    pool = {"plain": [], "jiazhu": []}; pinned = []
    for f in sorted(root.glob("p*.json")):
        page = int(f.stem[1:])
        if want is not None and page not in want:
            continue
        d = json.loads(f.read_text(encoding="utf-8")); d = d.get("cells", d)
        for cc in d.get("columns") or []:
            cells = [c for c in cc.get("cells") or [] if c.get("kind") not in ("blank", None)]
            if not cells:
                continue
            key = f"{page}:{cc['col']}"
            if "manual_cells" in (cc.get("flags") or []):
                pinned.append(key); continue
            jz = any(c.get("kind") in ("jiazhu_a", "jiazhu_b", "jiazhu_solo") or c.get("sub") for c in cells)
            pool["jiazhu" if jz else "plain"].append(key)
    rng = random.Random(a.seed)
    tot = len(pool["plain"]) + len(pool["jiazhu"])
    nj = min(len(pool["jiazhu"]), max(a.min_jiazhu, round(a.n * len(pool["jiazhu"]) / tot))) if tot else 0
    nj = min(nj, a.n) if pool["jiazhu"] else 0
    npl = min(len(pool["plain"]), a.n - nj)
    pick = {"plain": sorted(rng.sample(pool["plain"], npl), key=lambda k: tuple(map(int, k.split(":")))),
            "jiazhu": sorted(rng.sample(pool["jiazhu"], nj), key=lambda k: tuple(map(int, k.split(":"))))}
    pages = sorted({int(k.split(":")[0]) for v in pick.values() for k in v})
    out = dict(seed=a.seed, n_requested=a.n, strata=pick, pinned=pinned, pages=pages,
               population={"plain": len(pool["plain"]), "jiazhu": len(pool["jiazhu"]), "pinned": len(pinned)})
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"population": out["population"], "sampled": {k: len(v) for k, v in pick.items()}, "pages": len(pages)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
