#!/usr/bin/env python3
"""4a 待审分诊（只读，公开接口，不要令牌）：把网站上开着的待审格逐格分到「该怎么处理」的路线，出表和一张看板网页。

配套文档：knowledge/4-反馈迭代/待审分诊-按类决策.md（每类能修什么、能否前移、留 4a 怎么做）。
依据：GM4 12-06 对六本书 12,558 个待审条目、3,938 格人裁的回放（ai-team domain/GM/GM4/待审漏出来源研究-2026-12-06/）。

用法：
  python3 pending_triage.py --book 988g89tszv --book 988g7gsqhd --out <目录> [--page-min 5] [--refresh]
输出：
  <out>/cells.tsv     逐格：书 册 格 u 原因 路线 理由 参校 库首(分) 文意 AI
  <out>/routes.tsv    书×路线 格数
  <out>/board.html    看板（自包含，可直接发成 artifact）
路线（按顺序判，先命中先算）：
  P 页级回修   本页待审 ≥ page-min 格：整页回 2b/2c/1d（见 page-scan），不逐格给人
  N 形近字组   形近、异体类原因：走 skill guji-step2d-near-groups（pending_near_scan 先按字对）
  R 放行候选   ref_ocr_diff 且 AI 高置信=参校字 且 库首选分≥0.99：回放 31/31 人裁=参校；现行放行规则第 4 节不许，须用户批才可放
  T 真图判别   参校缺字（ref_lacuna）：人裁 58% 是真图／缺损，先让 AI 看图判「是不是字」，再人批量确认留图不留字
  A AI二判再人 参校差异（ref_ocr_diff／ref_final_diff）且有文意字支持一方：AI 看图二判后，人只复核不一致的
  L 补库后放   库缺字／刻例少／库认不出（整格）：2c 按簇首例入库后重放；入库前人按簇批量判
  S 单格切分   切分类、不在成片页：单格钉或 recut-precheck 后重跑
  H 人看图     其余（参校这里没字、裁定冲突、机器改字、退回重审、无参校遮挡等）
"""
import argparse, collections, csv, html, json, os, re, sys, time, urllib.request
from pathlib import Path

API = "https://data.open-guji.com/v1/web/pending-doc?book={b}&vol={v}"

def _req(url, name="pending_triage"):
    """待审改读 Worker（Web 12-24）：不再打网站 /api/pending；要只读令牌与来源头。同一章别循环反复读，没有缓存。"""
    tok = os.environ.get("GUJI_DATA_TOKEN_READ")
    if not tok:
        sys.exit("需要 GUJI_DATA_TOKEN_READ（只读令牌，先 eval 密钥导出）；待审改读 Worker /v1/web/pending-doc")
    return urllib.request.Request(url, headers={"Authorization": "Bearer " + tok, "x-guji-src": os.environ.get("GUJI_ACTOR", "GM4") + "/" + name,
                                                 "User-Agent": "guji-agent-" + name})

SITE = "https://www.openguji.com/proofing/{b}/{v}"
NEAR = {"group_abstain", "group_conflict", "group_demoted", "group_ref_dissent", "group_unconfirmed", "group_weak",
        "group_form_open", "hard_pair", "near_form_guard", "variant_pair", "variant_form_open"}
LIB = {"lib_missing", "lib_sparse_dissent", "lib_sparse_agree", "lib_unrecognized"}
SEG = {"seg_defect", "seg_page_unaligned", "seg_col_unaligned", "col_width_out_of_band", "anchor_miss", "manual_cells_remapped"}
NAMES = {"P": "页级回修", "N": "形近字组", "R": "放行候选(待批)", "T": "真图判别", "A": "AI二判再人", "L": "补库后放", "S": "单格切分", "H": "人看图"}


def fetch_book(book, cache: Path, refresh=False):
    out = []
    for width in (1, 2, 3):
        miss = 0
        for n in range(1, 400):
            vol = f"{n:0{width}d}"
            f = cache / f"{book}-{vol}.json"
            d = {}
            if f.exists() and not refresh:
                d = json.loads(f.read_text("utf-8"))
            else:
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


def one(x):
    return x if isinstance(x, str) and len(x) == 1 and x not in "□〓" else ""


def route(c, page_n, page_min):
    rs = c.get("pending_reason") or ""
    ref = one(c.get("refc") or (c.get("ref") or {}).get("c"))
    top = (c.get("lib_top") or [{}])[0]
    lib, s = one(top.get("c")), float(top.get("s") or 0)
    ctx = one((c.get("ctx") or {}).get("c"))
    ai = c.get("ai") or {}
    aic, aik = one(ai.get("c")), ai.get("k")
    half = bool(re.search(r"[ab]$", c["cell"]))
    if page_n >= page_min:
        # 成片页分子类（GM4 12-06 看原图实测，见分诊文档第五节）
        if rs in ("seg_page_unaligned", "seg_col_unaligned", "ref_gap"):
            return "P", f"本页 {page_n} 格·对位失败（框多半是好的）→1d 整页重对位"
        if rs in ("ref_ocr_diff", "ref_final_diff"):
            return "P", f"本页 {page_n} 格·参校差异成片→先核定字=参校的比例，高则 2c 补库／借库重跑"
        if rs in SEG:
            return "P", f"本页 {page_n} 格·切分／钉子→2b"
        if rs in LIB and not ref:
            return "P", f"本页 {page_n} 格·无参校小字→留人，库首选预填（实测约 82% 对）"
        return "P", f"本页 {page_n} 格·混在页内→按原因另走"
    if rs in NEAR:
        return "N", rs
    if rs == "ref_ocr_diff" and aic and aic == ref and aik == "high" and s >= 0.99:
        return "R", "AI高=参校，库首选≥0.99"
    if rs == "ref_lacuna":
        return "T", "参校缺字"
    if rs in ("ref_ocr_diff", "ref_final_diff") and ctx and ctx in (ref, lib):
        return "A", f"文意字={'参校' if ctx == ref else '库首选'}"
    if rs in LIB and not half:
        return "L", rs
    if rs in SEG:
        return "S", rs
    return "H", rs or "(无原因)"


def board(rows, by_book, pages, path: Path):
    books = sorted(by_book)
    th = "".join(f"<th>{html.escape(NAMES[k])}</th>" for k in NAMES)
    trs = []
    for b in books:
        c = by_book[b]
        tds = "".join(f"<td>{c.get(k, 0) or ''}</td>" for k in NAMES)
        trs.append(f"<tr><th>{html.escape(b)}</th>{tds}<td><b>{sum(c.values())}</b></td></tr>")
    tot = collections.Counter(r["路线"] for r in rows)
    trs.append("<tr class=tot><th>合计</th>" + "".join(f"<td>{tot.get(k, 0) or ''}</td>" for k in NAMES) + f"<td><b>{len(rows)}</b></td></tr>")
    pg = "".join(f"<li><a href='{SITE.format(b=b, v=v)}' target=_blank>{html.escape(b)} 册{v} 第{p}页</a>：{n} 格（{html.escape(top)}）</li>"
                 for (b, v, p), (n, top) in pages[:15])
    doc = f"""<!DOCTYPE html><html lang=zh><meta charset=utf-8><title>4a 待审分诊看板</title>
<style>body{{font:14px/1.6 system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#222}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ddd;padding:4px 8px;text-align:right}}th{{background:#f6f3ec}}
tr.tot td,tr.tot th{{background:#efe9dc}}td:first-child,th:first-child{{text-align:left}}dt{{font-weight:600;margin-top:6px}}</style>
<h1>4a 待审分诊看板</h1><p>只读，取自网站公开待审接口；每格按顺序判到第一条命中的路线。路线说明见下，做法见 guji-agent「待审分诊-按类决策」。</p>
<table><tr><th>书</th>{th}<th>合计</th></tr>{''.join(trs)}</table>
<h2>成片页（先整页回修，别逐格给人）</h2><ol>{pg or '<li>无</li>'}</ol>
<h2>路线怎么走</h2><dl>
<dt>页级回修</dt><dd>抽 3 格看原图定成因：整页偏位、夹注小字、对位错开，回 2b／2c／1d 修完整页再出单。</dd>
<dt>形近字组</dt><dd>先跑 pending_near_scan，≥5 格的字对按对修（码位结局、组表、刻形），余下长尾走按簇批量判。</dd>
<dt>放行候选(待批)</dt><dd>回放 31/31 人裁取参校字，但放行规则第 4 节不许 AI 放 ref_ocr_diff；攒够样本请用户批，批前给人看。</dd>
<dt>真图判别</dt><dd>先让 AI 看图只判「是不是字」，是真图／缺损的出一页批量确认（留图不留字），是字的再人认。</dd>
<dt>AI二判再人</dt><dd>AI 看图二判，与文意字一致的放进复核页批量点，不一致的逐格人看。</dd>
<dt>补库后放</dt><dd>按簇出首例入库单（2c），入库后重放；簇内人裁一次可代全簇。</dd>
<dt>单格切分</dt><dd>单格钉（guji seg pin）或 recut-precheck 后重跑。</dd>
<dt>人看图</dt><dd>留网站人审，按原因分批派。</dd></dl></html>"""
    path.write_text(doc, "utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", action="append", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--page-min", type=int, default=5)
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    (a.out / "pend").mkdir(parents=True, exist_ok=True)
    cells = []
    for b in a.book:
        for vol, cs in fetch_book(b, a.out / "pend", a.refresh):
            cells += [(b, vol, c) for c in cs if c.get("review", "pending") == "pending"]
    pn = collections.Counter((b, v, c["cell"].split(":")[0]) for b, v, c in cells)
    rows, by_book = [], collections.defaultdict(collections.Counter)
    ptop = collections.defaultdict(collections.Counter)
    for b, v, c in cells:
        k = (b, v, c["cell"].split(":")[0])
        r, why = route(c, pn[k], a.page_min)
        ptop[k][c.get("pending_reason") or ""] += 1
        top = (c.get("lib_top") or [{}])[0]
        rows.append({"书": b, "册": v, "格": c["cell"], "u": c.get("u", ""), "原因": c.get("pending_reason", ""), "路线": r, "理由": why,
                     "参校": c.get("refc") or (c.get("ref") or {}).get("c", ""), "库首": f"{top.get('c', '')}({top.get('s', '')})",
                     "文意": (c.get("ctx") or {}).get("c", ""), "AI": f"{(c.get('ai') or {}).get('c', '')}{(c.get('ai') or {}).get('k', '')}"})
        by_book[b][r] += 1
    with open(a.out / "cells.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["书"], delimiter="\t"); w.writeheader(); w.writerows(rows)
    with open(a.out / "routes.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t"); w.writerow(["书"] + [NAMES[k] for k in NAMES] + ["合计"])
        for b, c in by_book.items():
            w.writerow([b] + [c.get(k, 0) for k in NAMES] + [sum(c.values())])
    pages = sorted(((k, (n, " ".join(f"{r}:{m}" for r, m in ptop[k].most_common(2)))) for k, n in pn.items() if n >= a.page_min), key=lambda t: -t[1][0])
    board(rows, by_book, pages, a.out / "board.html")
    tot = collections.Counter(r["路线"] for r in rows)
    print(f"待审 {len(rows)} 格：" + "，".join(f"{NAMES[k]} {tot[k]}" for k in NAMES if tot[k]))


if __name__ == "__main__":
    main()
