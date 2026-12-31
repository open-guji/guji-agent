#!/usr/bin/env python3
"""逐列切分缺陷表（宋书线 12-28，用户「切分要一列一列分析好」）：读一册产物包，对每个含 seg_defect 格的列出一行。

用法：col_report.py <包根> <册号> <out.tsv> [cells.tsv]
  cells.tsv＝`guji text launch prepare … --gate-only` 落的 reports/<册>/_v01/cells.tsv；给了就按首发闸口径（pending_reason=seg_defect，含 merged／clipped／bleed／jiazhu_uneven 等）取缺陷格，不给只认包里 doubts 带 seg_defect 的格。
  包根 = 含 <册号>/ 的目录（例 `guji products --label L --to D pack fetch 04` 之后用 D/04 作包根的上一级即 D）。
  即 <包根>/<册号>/{row_segment,char_decide,border_detect}/pNNNN.json。

列：册 页 列 列型 应有格数 切成格数 缺陷格号 缺陷数 缺陷字 格高比 上框 下框 问题 原因 结论 备注
 - 应有格数＝版面格数（row_segment 列的 n_body_slots，通常 21；夹注列半格 a/b 各算一格）；切成格数＝该列输出的格数（含夹注半格）。
 - 格高比＝缺陷格高 ÷ 列周期（正常≈1；首末行 <0.8 多是被裁短，>1.4 是并格）。
 - 上框／下框＝该页 border_detect 的 top_frame_kind／bottom_frame_kind（none＝版框线没认出）。
问题词（取自包里 seg_kind，首末行另按位置）：首行字被切断｜末行字被切断｜中段字被切断｜一字拆两格｜两字并一格｜夹注半格错位｜混入框线或异物｜仅无依据（框未必错）
原因词：上框线缺失｜下框线缺失｜数字笔画少｜稀疏版式｜夹注列框｜版框残条｜页图缝或黑条｜无字形依据｜其它待看图
结论词（初判，要看图确认）：真缺陷（换图可修）｜算法类→CV2｜非切分错（待审照旧）｜待看图
"""
import glob
import json
import os
import sys

NUM = set("一二三四五六七八九十廿卅〇")
#: 首发闸 cells.tsv 的 detail 词 → 包里 seg_kind 词
GATE_KIND = {"merged": "cut_quality:merge", "clipped": "cut_quality:trunc", "bleed": "frame_residue",
             "jiazhu_uneven": "cut_quality:split"}


def jl(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    root, vol, out = sys.argv[1:4]
    gate = {}
    if len(sys.argv) > 4:
        import csv
        for r in csv.DictReader(open(sys.argv[4], encoding="utf-8"), delimiter="\t"):
            if r["pending_reason"] == "seg_defect":
                gate[r["cell"]] = r["detail"]
    base = os.path.join(root, vol)
    rows = []
    for f in sorted(glob.glob(os.path.join(base, "row_segment", "p*.json"))):
        pg = int(os.path.basename(f)[1:5])
        try:
            cd = jl(os.path.join(base, "char_decide", os.path.basename(f)))["char_decide"]
        except OSError:
            continue
        bd = {}
        try:
            bd = jl(os.path.join(base, "border_detect", os.path.basename(f))).get("borders", {})
        except OSError:
            pass
        defect, defect_kind = {}, {}
        for c in cd["columns"]:
            for x in c["chars"]:
                if gate:
                    if x["id"] in gate:
                        defect[x["id"]] = x.get("char") or ""
                        k = gate[x["id"]]
                        k = k or (x.get("evidence") or {}).get("seg_kind") or ""
                        defect_kind[x["id"]] = GATE_KIND.get(k, k)
                elif "seg_defect" in (x.get("doubts") or []):
                    defect[x["id"]] = x.get("char") or ""
                    defect_kind[x["id"]] = (x.get("evidence") or {}).get("seg_kind")
        if not defect:
            continue
        seg = jl(f)["cells"]
        page_cols = seg["columns"]
        # 稀疏版式：页内无字格（ink_ratio<0.02）占比
        allc = [c for col in page_cols for c in col.get("cells", [])]
        empty = sum(1 for c in allc if (c.get("ink_ratio") or 0) < 0.02)
        sparse = bool(allc) and empty / len(allc) > 0.35
        for col in page_cols:
            cells = col.get("cells", [])
            ds = []
            for c in cells:
                cid = f"{vol}:{pg}:{col['col']}:{c['slot']}{c.get('sub') or ''}"
                if cid in defect:
                    ds.append((c, defect[cid]))
            if not ds:
                continue
            period = col.get("period") or 0
            slots = sorted({c["slot"] for c in cells})
            last = max(slots) if slots else 0
            jz = any(c.get("kind") == "jiazhu" or c.get("sub") for c in cells)
            ratios = [((c["y1"] - c["y0"]) / period) if period else 0 for c, _ in ds]
            probs, reasons = [], []
            for (c, ch), r in zip(ds, ratios):
                s = c["slot"]
                cid = f"{vol}:{pg}:{col['col']}:{s}{c.get('sub') or ''}"
                sk = defect_kind.get(cid) or ""
                edge = "首" if s == 1 else ("末" if s == last else "")
                if sk == "cut_quality:trunc":
                    p = (edge + "行" if edge else "中段") + "字被切断"
                    rs = ("上框线缺失" if edge == "首" and bd.get("top_frame_kind") in (None, "none") else
                          "下框线缺失" if edge == "末" and bd.get("bottom_frame_kind") in (None, "none") else "其它待看图")
                elif sk == "cut_quality:split":
                    p = "夹注半格错位" if (c.get("sub") or c.get("kind") == "jiazhu") else "一字拆两格"
                    rs = ("夹注列框" if p == "夹注半格错位" else "数字笔画少" if ch in NUM else
                          "稀疏版式" if sparse else "其它待看图")
                elif sk == "cut_quality:merge":
                    p = "夹注半格错位" if (c.get("sub") or c.get("kind") == "jiazhu") else "两字并一格"
                    rs = ("夹注列框" if p == "夹注半格错位" else "数字笔画少" if ch in NUM else
                          "稀疏版式" if sparse else "其它待看图")
                elif sk in ("cut_quality:foreign", "frame_residue"):
                    p = "混入框线或异物"
                    rs = ("版框残条" if edge else "页图缝或黑条")
                elif sk in ("model_ref_only", "bar_unbacked"):
                    p = "仅无依据（框未必错）"
                    rs = "数字笔画少" if (ch in NUM or sk == "bar_unbacked") else "无字形依据"
                else:
                    p = "其它"; rs = "其它待看图"
                probs.append(p); reasons.append(rs)
            top = lambda xs: max(set(xs), key=xs.count)
            prob, reason = top(probs), top(reasons)
            concl = ("真缺陷（换图可修）" if reason in ("上框线缺失", "下框线缺失") else
                     "算法类→CV2" if reason in ("数字笔画少", "夹注列框", "稀疏版式", "版框残条") else
                     "非切分错（待审照旧）" if prob.startswith("仅无依据") else "待看图")
            rows.append([vol, pg, col["col"], "夹注" if jz else "body", col.get("n_body_slots") or "", len(cells),
                         ",".join(f"{c['slot']}{c.get('sub') or ''}" for c, _ in ds), len(ds),
                         "".join(ch for _, ch in ds), "/".join(f"{r:.2f}" for r in ratios),
                         bd.get("top_frame_kind") or "", bd.get("bottom_frame_kind") or "",
                         prob, reason, concl, ""])
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join("册 页 列 列型 应有格数 切成格数 缺陷格号 缺陷数 缺陷字 格高比 上框 下框 问题 原因 结论 备注".split()) + "\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    print(vol, len(rows), "列,", sum(r[7] for r in rows), "格")


if __name__ == "__main__":
    main()
