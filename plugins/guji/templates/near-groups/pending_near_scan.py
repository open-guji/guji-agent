#!/usr/bin/env python3
"""待审格形近字组首轮归类（只读，公开接口，不要令牌）。

把网站上开着的待审格按「这一格争的是哪一对字、这对登记了没有、是同义还是不同义」分成几类，
再按字对汇总，给出每对字下一步走哪条路（见 skill guji-step2d-near-groups 的 references/classify.md）。

用法：
  python3 pending_near_scan.py --cv <open-guji-cv 仓根> --book 995ejelvk0 --book 96mid1ogzk --out <目录>
  python3 pending_near_scan.py --cv <cv 根> --pack <产物根>/061 --out <目录> --min-cells 5   # round-check 跑不通时直接读包
  # 已有缓存（<out>/pend/<书>-<册>.json）就不重取；--refresh 强制重取
  # 上站前（出 v0.1 前）用候选包的逐格待审表，不取网站：
  python3 pending_near_scan.py --cv <open-guji-cv 仓根> --cells <册>/cells.tsv [--cells …] --out <目录> --min-cells 5
  #   cells.tsv 来自 `guji pipeline round-check`（任务结果 pending_cells）或 `guji feedback pending-stats`，
  #   用其中 ref（参校字）与 top（库首位字）两列当「争的字对」；没有库分与 AI 列，R1/R2/RW 照常，U/F 只作参考。
输出：
  <out>/cells.tsv   逐格：书 册 格 u 原因 类 争的字对 登记组 type action 库前4 参校 AI(置信)
  <out>/pairs.tsv   按字对：格数 册数 书数 类 登记组 dict(variant/near/none) 字体形近分 人/参校/AI 各偏哪边
  <out>/summary.md  各类格数与头部字对
类（第一轮机器分，人看图再定）：
  R1 已登记且 action=admit（应已能自动放：查为什么没放——档位、闸、入口）
  R2 已登记、action=evidence（只出证据：要么攒样本升 admit，要么走文意）
  RW 已登记为文意/混用组（wenyi.json）：走 3a，不出看图页
  U1 未登记、字关系表 ≥2 个来源认异体（同义）：码位结局或刻形拆，见 classify.md U1/U2
  U2 未登记、字体或 IDS 形近（不同义）：登记 near 组＋刻形或文意
  U3 未登记、参校字在库前4（只有本书证据）：先看图定是不是真形近
  F  假形近（库认不出、无库候选、参校缺字）：不按字组处理，回 2b/2c/4d
"""
import argparse, collections, json, os, sys, time, urllib.request
from pathlib import Path

API = "https://data.open-guji.com/v1/web/pending-doc?book={b}&vol={v}"

def _req(url, name="pending_near_scan"):
    """待审改读 Worker（Web 12-24）：不再打网站 /api/pending；要只读令牌与来源头。同一章别循环反复读，没有缓存。"""
    tok = os.environ.get("GUJI_DATA_TOKEN_READ")
    if not tok:
        sys.exit("需要 GUJI_DATA_TOKEN_READ（只读令牌，先 eval 密钥导出）；待审改读 Worker /v1/web/pending-doc")
    return urllib.request.Request(url, headers={"Authorization": "Bearer " + tok, "x-guji-src": os.environ.get("GUJI_ACTOR", "GM4") + "/" + name,
                                                 "User-Agent": "guji-agent-" + name})

NEAR_REASONS = {"group_abstain", "group_conflict", "group_demoted", "group_ref_dissent", "group_unconfirmed",
                "hard_pair", "near_form_guard", "variant_pair", "variant_form_open"}


def fetch_book(book, cache: Path, refresh=False):
    """逐册取；册号两种写法都试（全唐文三位，殿本、史記两位）；连续 6 册没有就停。"""
    got = []; errs = []
    for width in (3, 2):
        miss = 0
        for n in range(1, 400):
            vol = f"{n:0{width}d}"
            f = cache / f"{book}-{vol}.json"
            if f.exists() and not refresh:
                got.append(f); miss = 0; continue
            d = {}
            for _ in range(4):
                try:
                    d = json.load(urllib.request.urlopen(_req(API.format(b=book, v=vol)), timeout=30))
                except Exception as e:  # 限流或网络：退避重试
                    d = {"err": str(e)}
                if "cells" in d or d.get("success") is False or d.get("found") is False:
                    break
                time.sleep(2)
            if not d.get("found") or "cells" not in d:
                if d.get("err"):   # 限流／网络失败不是「没有这册」：别静默当 0
                    errs.append((vol, d["err"]))
                miss += 1
                if miss >= 6:
                    break
                continue
            miss = 0
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); got.append(f)
            time.sleep(0.2)
        if got:
            break
    if errs:
        print(f"警告：{len(errs)} 册取接口失败（如 {errs[0][0]}：{errs[0][1]}）。云端 IP 常被网站 429 限流，"
              f"数字不可信；改用 --cells（pending-stats 的 cells.tsv）", file=sys.stderr)
        if not got:
            sys.exit(2)
    return got


def load_cv(cv: Path):
    v2 = json.loads((cv / "config/near_groups/v2.json").read_text(encoding="utf-8"))
    pair2g = {}
    for gid, g in v2["groups"].items():
        for pk in g.get("pairs", {}):
            if len(pk) == 2:
                pair2g.setdefault(frozenset(pk), (gid, g.get("type"), g.get("handling", {}).get("action")))
    wen = json.loads((cv / "config/near_groups/wenyi.json").read_text(encoding="utf-8"))
    wchars = {gid: set(g.get("chars", [])) for gid, g in wen.get("groups", {}).items()}
    font = json.loads((cv / "config/confusable_font_degraded.json").read_text(encoding="utf-8"))["pairs"]
    font = {frozenset(k): s for k, s in font.items() if len(k) == 2}
    ids = set()
    for name in ("ids/confusable_pairs_v1.tsv", "ids/ids_confusable_pairs_v1.tsv"):
        p = cv / "config" / name
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("#") or line.startswith("a\t"):
                    continue
                a = line.split("\t")
                if len(a) >= 2 and len(a[0]) == 1 and len(a[1]) == 1:
                    ids.add(frozenset(a[:2]))
    var = collections.Counter()
    ep = cv / "config/hanzi/core/edges.tsv"
    if ep.exists():
        for line in ep.open(encoding="utf-8"):
            a = line.rstrip("\n").split("\t")
            if len(a) >= 5 and a[2] == "variant":
                var[frozenset(a[:2])] += 1
    return pair2g, wchars, font, ids, var


def classify(x, cvdata):
    pair2g, wchars, font, ids, var = cvdata
    lt = x.get("lib_top") or []
    top = lt[0]["s"] if lt else 0.0
    inlt = {c["c"]: c["s"] for c in lt}
    ai = (x.get("ai") or {}).get("c")
    refc = x.get("refc")
    comp = []
    for c in [c["c"] for c in lt if c["s"] >= top - 0.03] + [refc, ai]:
        if c and len(c) == 1 and c not in "〓□○" and c not in comp:
            comp.append(c)
    pairs = [frozenset((a, b)) for i, a in enumerate(comp) for b in comp[i + 1:]]
    for p in pairs:
        for gid, cs in wchars.items():
            if p <= cs:
                return "RW", p, (gid, "near", "wenyi")
    for p in pairs:
        if p in pair2g:
            g = pair2g[p]
            return ("R1" if g[2] == "admit" else "R2"), p, g
    if not lt or top < 0.93:
        return "F", None, None
    for p in pairs:
        if var[p] >= 2:  # 至少两个来源认异体，才当同义
            return "U1", p, None
    for p in pairs:
        if p in font or p in ids:
            return "U2", p, None
    if refc and len(refc) == 1 and refc in list(inlt)[:4] and refc != lt[0]["c"]:
        return "U3", frozenset((refc, lt[0]["c"])), None
    return "F", None, None


def cells_from_tsv(paths):
    """round-check／pending-stats 的 cells.tsv → 与网站卡片同形的格（只取单字 ref、top 都有且不同的格）。"""
    import csv
    out = []
    for p in paths:
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                top, ref = (r.get("top") or "").strip(), (r.get("ref") or "").strip()
                if len(top) == 1 and len(ref) == 1 and top != ref:
                    vol = r.get("vol") or ""
                    out.append((str(p), vol.zfill(3) if vol.isdigit() else vol,
                                {"cell": r.get("cell"), "u": "", "pending_reason": r.get("pending_reason"),
                                 "lib_top": [{"c": top, "s": 1.0}], "refc": ref, "_pair": frozenset((top, ref))}))
    return out


def cells_from_pack(paths):
    """上站前：直接读产物包目录（含 char_decide／align_ref／glyph_match）→ 未放的格（只取参校、库首位都有且不同的）。
    用于 round-check 跑不通（如缺语料文件）时；目录名当册号。"""
    import glob
    out = []
    for root in paths:
        root = Path(root); vol = root.name
        ref, top = {}, {}
        for f in glob.glob(str(root / "align_ref" / "p*.json")):
            for e in json.load(open(f, encoding="utf-8"))["align_ref"].get("chars", []):
                ref[e["id"]] = e.get("align_char") or ""
        for f in glob.glob(str(root / "glyph_match" / "p*.json")):
            for col in json.load(open(f, encoding="utf-8"))["glyph_match"].get("columns") or []:
                for e in col.get("chars", []):
                    c = e.get("candidates") or []
                    top[e["id"]] = c[0][0] if c else ""
        for f in sorted(glob.glob(str(root / "char_decide" / "p*.json"))):
            for col in json.load(open(f, encoding="utf-8"))["char_decide"]["columns"]:
                for e in col["chars"]:
                    if e.get("admit"):
                        continue
                    t, r = top.get(e["id"], ""), ref.get(e["id"], "")
                    if len(t) == 1 and len(r) == 1 and t != r:
                        out.append((str(root), vol.zfill(3) if vol.isdigit() else vol,
                                    {"cell": e["id"].split(":", 1)[1], "u": "", "pending_reason": e.get("reason") or "",
                                     "lib_top": [{"c": t, "s": 1.0}], "refc": r, "_pair": frozenset((t, r))}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True, type=Path)
    ap.add_argument("--book", action="append", default=[])
    ap.add_argument("--cells", action="append", default=[], type=Path, help="上站前：逐格待审表 cells.tsv，可多个")
    ap.add_argument("--pack", action="append", default=[], type=Path, help="上站前：产物包册目录（guji products pack fetch --to 解出的 <根>/<册>），可多个")
    ap.add_argument("--min-cells", type=int, default=0, help="同一字对不少于这个格数的列入「先按对修」清单（出 v0.1 前建议 5）")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    if not a.book and not a.cells and not a.pack:
        ap.error("要 --book（网站）或 --cells／--pack（上站前）")
    cache = a.out / "pend"; cache.mkdir(parents=True, exist_ok=True)
    cvdata = load_cv(a.cv)
    _, _, font, _, var = cvdata
    rows = []
    srcs = []
    for b in a.book:
        for f in fetch_book(b, cache, a.refresh):
            srcs.append((b, f.stem.split("-", 1)[1], json.loads(f.read_text(encoding="utf-8")).get("cells", [])))
    if a.cells:
        for path, vol, x in cells_from_tsv(a.cells):
            srcs.append((Path(path).parent.name or "cells", vol, [x]))
    if a.pack:
        packed = cells_from_pack(a.pack)
        with (a.out / "pack_cells.tsv").open("w", encoding="utf-8") as fo:   # 与 --cells 输入同列，可直接复用
            fo.write("vol\tcell\tpending_reason\tref\ttop\tsrc\n")
            for path, vol, x in packed:
                t = next(iter(x["lib_top"]))["c"]
                fo.write(f"{vol}\t{x['cell']}\t{x['pending_reason']}\t{x['refc']}\t{t}\tpack:{path}\n")
        for path, vol, x in packed:
            srcs.append((Path(path).name, vol, [x]))
    for b, vol, cells in srcs:
        if True:
            for x in cells:
                k, p, g = classify(x, cvdata)
                if p is None and x.get("_pair"):   # 上站前模式：没分上类也要按字对计数（类仍记 F，只作参考）
                    p = x["_pair"]
                lt = x.get("lib_top") or []
                aio = x.get("ai") or {}
                rows.append(dict(book=b, vol=vol, cell=x.get("cell"), u=x.get("u"), reason=x.get("pending_reason") or "",
                                 cls=k, pair="".join(sorted(p)) if p else "", grp=g[0] if g else "", type=g[1] if g else "",
                                 action=g[2] if g else "", lib="".join(c["c"] for c in lt[:4]),
                                 top=round(lt[0]["s"], 3) if lt else "", refc=x.get("refc") or "",
                                 ai=aio.get("c") or "", aik=aio.get("k") or ""))
    cols = list(rows[0]) if rows else []
    with (a.out / "cells.tsv").open("w", encoding="utf-8") as fo:
        fo.write("\t".join(cols) + "\n")
        for r in rows:
            fo.write("\t".join(str(r[c]) for c in cols) + "\n")
    by = collections.defaultdict(list)
    for r in rows:
        if r["pair"]:
            by[r["pair"]].append(r)
    with (a.out / "pairs.tsv").open("w", encoding="utf-8") as fo:
        fo.write("pair\tcells\tvols\tbooks\tcls\tgrp\tdict\tfont\tref_side\tai_side\tlib_side\n")
        for p, rs in sorted(by.items(), key=lambda t: -len(t[1])):
            fp = frozenset(p)
            side = lambda key: "".join(f"{c}{n}" for c, n in collections.Counter(r[key] for r in rs if r[key] and r[key] in p).most_common())
            fo.write("\t".join(map(str, [p, len(rs), len({(r['book'], r['vol']) for r in rs}), len({r['book'] for r in rs}),
                                         rs[0]["cls"], rs[0]["grp"], "variant" if var[fp] >= 2 else ("variant?" if var[fp] else "none"),
                                         font.get(fp, ""), side("refc"), side("ai"),
                                         "".join(f"{c}{n}" for c, n in collections.Counter(r['lib'][:1] for r in rs if r['lib'][:1] and r['lib'][:1] in p).most_common())])) + "\n")
    if a.min_cells:
        fix = [(p, rs) for p, rs in sorted(by.items(), key=lambda t: -len(t[1])) if len(rs) >= a.min_cells]
        with (a.out / "fix_by_pair.tsv").open("w", encoding="utf-8") as fo:
            fo.write("pair\tcells\tvols\tcls\tgrp\treasons\n")
            for p, rs in fix:
                fo.write("\t".join(map(str, [p, len(rs), len({(r['book'], r['vol']) for r in rs}), rs[0]["cls"], rs[0]["grp"],
                                             ",".join(f"{k}{n}" for k, n in collections.Counter(r["reason"] for r in rs).most_common())])) + "\n")
        print(f"同一字对 ≥{a.min_cells} 格：{len(fix)} 对（fix_by_pair.tsv），共 {sum(len(rs) for _, rs in fix)} 格")
    cnt = collections.Counter(r["cls"] for r in rows)
    lines = [f"# 待审格形近归类（{time.strftime('%Y-%m-%d %H:%M')}，{len(rows)} 格）", "", "| 类 | 格数 |", "|---|---:|"]
    lines += [f"| {k} | {cnt[k]} |" for k in sorted(cnt)]
    lines += ["", "## 头部字对", "", "| 对 | 格数 | 类 | 组 |", "|---|---:|---|---|"]
    lines += [f"| {p} | {len(rs)} | {rs[0]['cls']} | {rs[0]['grp']} |" for p, rs in sorted(by.items(), key=lambda t: -len(t[1]))[:40]]
    (a.out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4 + len(cnt)]))


if __name__ == "__main__":
    sys.exit(main())
