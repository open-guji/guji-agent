#!/usr/bin/env python3
"""待审格按页体检（只读，公开接口，不要令牌）。

为什么：待审格常常成片出在少数几页上（整页偏位、夹注小字、对位整页错开），逐格点网站既慢又修不到根。
GM4 12-06 研究：live 待审里有近一半在「页内待审≥5 格」的页上；脉经 2 册 p18 一页 96 格，是夹注小字页。
这个脚本把待审按页聚合，给每个成片页一个建议去向（回哪一步整页修），出 v0.1 前、每波收尾各跑一次。

用法：
  python3 pending_page_scan.py --book 99k3i35yww --book 988g89tszv --out <目录> [--min-cells 5] [--refresh]
  # 上站前用候选包逐格待审表（列名含 册／格／原因，或 vol／cell／reason；tsv）：
  python3 pending_page_scan.py --cells <cells.tsv> --out <目录>
输出：
  <out>/pages.tsv    书 册 页 格数 夹注半格数 半格% 主因(前3) 建议去向
  <out>/summary.md   成片页总数、覆盖格数占比、头部页
建议去向（机器第一轮，人抽 3 页看图再定）：
  seg_*／manual_cells_remapped／anchor_miss 占 ≥40%  → 2b 整页切分／钉子换算复核（recut-precheck）
  lib_unrecognized／garble_gate 占 ≥40% 且半格 ≥60%   → 2c 夹注小字（字形库按小字尺寸、小注刻例）
  ref_ocr_diff／ref_gap／ref_lacuna／ref_final_diff 占 ≥50% → 1d 整页对位／参校本版次是否错开
  其余混合                                              → 逐格，但先抽样看图确认成因
"""
import argparse, collections, csv, json, os, re, sys, time, urllib.request
from pathlib import Path

API = "https://data.open-guji.com/v1/web/pending-doc?book={b}&vol={v}"

def _req(url, name="pending_page_scan"):
    """待审改读 Worker（Web 12-24）：不再打网站 /api/pending；要只读令牌与来源头。同一章别循环反复读，没有缓存。"""
    tok = os.environ.get("GUJI_DATA_TOKEN_READ")
    if not tok:
        sys.exit("需要 GUJI_DATA_TOKEN_READ（只读令牌，先 eval 密钥导出）；待审改读 Worker /v1/web/pending-doc")
    return urllib.request.Request(url, headers={"Authorization": "Bearer " + tok, "x-guji-src": os.environ.get("GUJI_ACTOR", "GM4") + "/" + name,
                                                 "User-Agent": "guji-agent-" + name})

SEG = {"seg_defect", "seg_page_unaligned", "seg_col_unaligned", "col_width_out_of_band", "anchor_miss", "manual_cells_remapped"}
LIB = {"lib_unrecognized", "garble_gate"}
REF = {"ref_ocr_diff", "ref_gap", "ref_lacuna", "ref_final_diff"}


def fetch_book(book, cache: Path, refresh=False):
    """逐册取；册号 1 位、2 位、3 位写法都试；连续 6 册没有就停。返回 [(册, cells)]。"""
    out = []
    for width in (1, 2, 3):
        miss = 0
        for n in range(1, 400):
            vol = f"{n:0{width}d}"
            f = cache / f"{book}-{vol}.json"
            if f.exists() and not refresh:
                d = json.loads(f.read_text("utf-8"))
            else:
                d = {}
                for _ in range(4):
                    try:
                        d = json.load(urllib.request.urlopen(_req(API.format(b=book, v=vol)), timeout=30))
                    except Exception as e:
                        d = {"err": str(e)}
                    if "cells" in d or d.get("found") is False:
                        break
                    time.sleep(2)
                if d.get("found") and "cells" in d:
                    f.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
            if not d.get("found") or "cells" not in d:
                miss += 1
                if miss >= 6:
                    break
                continue
            miss = 0
            out.append((vol, d["cells"]))
        if out:
            break
    return out


def advice(reasons: collections.Counter, n: int, half: int):
    g = lambda S: sum(c for r, c in reasons.items() if r in S) / n
    if g(SEG) >= 0.4:
        return "2b 整页切分／钉子换算复核（先 recut-precheck）"
    if g(LIB) >= 0.4 and half / n >= 0.6:
        return "2c 夹注小字页（字形库按小字尺寸、补小注刻例）"
    if g(REF) >= 0.5:
        return "1d 整页对位／参校本版次是否错开"
    return "混合：先抽 3 格看图确认成因"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", action="append", default=[])
    ap.add_argument("--cells", action="append", default=[], type=Path)
    ap.add_argument("--min-cells", type=int, default=5)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    (a.out / "pend").mkdir(parents=True, exist_ok=True)
    rows = []  # (book, vol, cell, reason)
    for b in a.book:
        for vol, cells in fetch_book(b, a.out / "pend", a.refresh):
            for c in cells:
                if c.get("review", "pending") == "pending":
                    rows.append((b, vol, c["cell"], c.get("pending_reason") or ""))
    for p in a.cells:
        with open(p, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                rows.append((r.get("书") or r.get("book") or p.stem, r.get("册") or r.get("vol"), r.get("格") or r.get("cell"), r.get("原因") or r.get("reason") or ""))
    pages = collections.defaultdict(list)
    for b, v, cell, rs in rows:
        pages[(b, v, str(cell).split(":")[0])].append((cell, rs))
    out = []
    for (b, v, pg), L in pages.items():
        n = len(L)
        half = sum(1 for c, _ in L if re.search(r"[ab]$", str(c)))
        rc = collections.Counter(r or "(无)" for _, r in L)
        out.append((b, v, pg, n, half, half / n, rc.most_common(3), advice(rc, n, half)))
    out.sort(key=lambda t: -t[3])
    with open(a.out / "pages.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["书", "册", "页", "格数", "夹注半格数", "半格%", "主因(前3)", "建议去向"])
        for b, v, pg, n, half, hp, top, adv in out:
            w.writerow([b, v, pg, n, half, f"{hp:.0%}", " ".join(f"{r}:{c}" for r, c in top), adv])
    tot = len(rows)
    big = [t for t in out if t[3] >= a.min_cells]
    cov = sum(t[3] for t in big)
    adv_c = collections.Counter(t[7] for t in big)
    lines = [f"# 待审按页体检", "", f"待审格 {tot}，涉及 {len(out)} 页；页内待审≥{a.min_cells} 格的成片页 {len(big)} 个，含 {cov} 格（{cov / max(tot, 1):.0%}）。", "",
             "建议去向分布：" + "；".join(f"{k} {v} 页" for k, v in adv_c.most_common()), "", "头部页：", ""]
    for b, v, pg, n, half, hp, top, adv in out[:15]:
        lines.append(f"- {b} 册{v} 第{pg}页：{n} 格（半格 {hp:.0%}）{top[0][0]}…→ {adv}")
    (a.out / "summary.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
