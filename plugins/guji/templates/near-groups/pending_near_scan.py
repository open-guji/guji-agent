#!/usr/bin/env python3
"""待审格形近字组首轮归类（只读，公开接口，不要令牌）。

把网站上开着的待审格按「这一格争的是哪一对字、这对登记了没有、是同义还是不同义」分成几类，
再按字对汇总，给出每对字下一步走哪条路（见 skill guji-near-groups 的 references/classify.md）。

用法：
  python3 pending_near_scan.py --cv <open-guji-cv 仓根> --book 995ejelvk0 --book 96mid1ogzk --out <目录>
  # 已有缓存（<out>/pend/<书>-<册>.json）就不重取；--refresh 强制重取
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

API = "https://www.openguji.com/api/pending?book={b}&vol={v}"
NEAR_REASONS = {"group_abstain", "group_conflict", "group_demoted", "group_ref_dissent", "group_unconfirmed",
                "hard_pair", "near_form_guard", "variant_pair", "variant_form_open"}


def fetch_book(book, cache: Path, refresh=False):
    """逐册取；册号两种写法都试（全唐文三位，殿本、史記两位）；连续 6 册没有就停。"""
    got = []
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
                    d = json.load(urllib.request.urlopen(API.format(b=book, v=vol), timeout=30))
                except Exception as e:  # 限流或网络：退避重试
                    d = {"err": str(e)}
                if "cells" in d or d.get("success") is False or d.get("found") is False:
                    break
                time.sleep(2)
            if not d.get("found") or "cells" not in d:
                miss += 1
                if miss >= 6:
                    break
                continue
            miss = 0
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); got.append(f)
            time.sleep(0.2)
        if got:
            break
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True, type=Path)
    ap.add_argument("--book", action="append", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    cache = a.out / "pend"; cache.mkdir(parents=True, exist_ok=True)
    cvdata = load_cv(a.cv)
    _, _, font, _, var = cvdata
    rows = []
    for b in a.book:
        for f in fetch_book(b, cache, a.refresh):
            vol = f.stem.split("-", 1)[1]
            for x in json.loads(f.read_text(encoding="utf-8")).get("cells", []):
                k, p, g = classify(x, cvdata)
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
    cnt = collections.Counter(r["cls"] for r in rows)
    lines = [f"# 待审格形近归类（{time.strftime('%Y-%m-%d %H:%M')}，{len(rows)} 格）", "", "| 类 | 格数 |", "|---|---:|"]
    lines += [f"| {k} | {cnt[k]} |" for k in sorted(cnt)]
    lines += ["", "## 头部字对", "", "| 对 | 格数 | 类 | 组 |", "|---|---:|---|---|"]
    lines += [f"| {p} | {len(rs)} | {rs[0]['cls']} | {rs[0]['grp']} |" for p, rs in sorted(by.items(), key=lambda t: -len(t[1]))[:40]]
    (a.out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4 + len(cnt)]))


if __name__ == "__main__":
    sys.exit(main())
