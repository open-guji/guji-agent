#!/usr/bin/env python3
"""盲标结果与产物（或金标）比对。

标注文件 marks.json（blind_col.py 出的 marks.template.json 填好）::
  {"<页>:<列>": {"n": 字数, "bounds": [y0, y1, …, yn], "unsure": false, "note": ""}}
bounds 是原图 y（图左侧尺上读，右上原点系的 y 与左上原点同向），n+1 个值：首格上沿、各格界线、末格下沿。
纯单字列用 n＋bounds；含雙行小注的列改填 segments（见下），空格、并格列标 `"skip": "原因"` 走人审。

含雙行小注的列（12-09 起）::
  {"<页>:<列>": {"segments": [
      {"type": "char",   "n": 11, "bounds": [y0, …, y11]},                       # 大字段
      {"type": "jiazhu", "a": {"n": 9, "bounds": […]}, "b": {"n": 9, "bounds": […]}},  # 雙行段：a＝右行（先读），b＝左行
      {"type": "solo",   "n": 1,  "bounds": [y0, y1]} ],                          # 单行小注（jiazhu_solo）
    "unsure": false}}
段按阅读顺序、一段一次（连续的雙行字合成一个 jiazhu 段，大字／单行小注把它隔开）。a、b 两行的界线各自读各自的，**不要强行对齐**；
一行比另一行多一字就如实写 n。只有右行没有左行时 b 写 {"n": 0, "bounds": []}。判定：段类型序列不同 → seg_diff；
否则逐行比字数（count_diff）与界线（≤tol×该行格距，否则 cut_diff），列取最差。

判定：字数一致且各内部界线偏差 ≤ tol×格距（缺省 0.4（12-09 校准：盲标读尺噪声 σ≈0.1 格距），格距＝参照列格高中位数）→ agree；字数一致但某线超差 → cut_diff；字数不同 → count_diff。
`unsure` 的列不计入一致率，单列出来排人审。agree 的列才算「AI 与产物一致」；differ 的列要叠线看图裁决，**不能直接算产物错**。

用法::
  python blind_compare.py --marks marks.json --geom gold:<目录> --vol 42 [--tol 0.25] [--out result.json]
"""
from __future__ import annotations
import argparse, json, sys, statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geom


def _row_cmp(ai, ref, tol):
    """一行（一列界线）比对 → (verdict, max_inner_dev, max_outer_dev)。"""
    if ref["n"] == 0 and ai.get("n") == 0:   # 只有右行小注：左行两边都是 n=0、bounds=[]，算一致
        return "agree", 0.0, 0.0
    if ai.get("n") != ref["n"] or len(ai.get("bounds") or []) != ref["n"] + 1:
        return "count_diff", None, None
    if ref["n"] == 0:
        return "agree", 0.0, 0.0
    pitch = ref["pitch"] or 1
    dev = [abs(x - y) / pitch for x, y in zip(ai["bounds"], ref["bounds"])]
    inner = dev[1:-1]
    mi = round(max(inner), 3) if inner else 0.0
    return ("agree" if mi <= tol else "cut_diff"), mi, round(max(dev[0], dev[-1]), 3)


def compare_segments(m, g, tol, trim_ends=False):
    """含雙行小注的列：marks["segments"] 与参照 g["segments"] 逐段比。段类型序列不同 → seg_diff；
    否则逐行（char／solo 一行，jiazhu 的 a 右行、b 左行各一行）比字数与界线，列的结论取最差。"""
    ai, ref = m["segments"], g["segments"]
    if trim_ends:   # 产物（row_segment）列首/尾常有空白位上的 char 格；AI 没有该首/尾 char 段时，把参照这端多出的 char 段去掉再比
        ref = list(ref)
        if len(ref) > len(ai) and ref and ref[0]["type"] == "char" and ai and ai[0]["type"] != "char":
            ref = ref[1:]
        if len(ref) > len(ai) and ref and ref[-1]["type"] == "char" and ai and ai[-1]["type"] != "char":
            ref = ref[:-1]
    r = {"n_seg_ai": len(ai), "n_seg_ref": len(ref)}
    if [s["type"] for s in ai] != [s["type"] for s in ref]:
        r.update(verdict="seg_diff", seg_ai=[s["type"] for s in ai], seg_ref=[s["type"] for s in ref])
        return r
    order = {"agree": 0, "cut_diff": 1, "count_diff": 2}
    worst, detail = "agree", []
    for i, (sa, sr) in enumerate(zip(ai, ref)):
        rows = [("a", sa["a"], sr["a"]), ("b", sa["b"], sr["b"])] if sr["type"] == "jiazhu" else [("", sa, sr)]
        for name, x, y in rows:
            v, mi, mo = _row_cmp(x, y, tol)
            if v != "agree":
                detail.append({"seg": i, "type": sr["type"], "row": name, "verdict": v,
                               "n_ai": x.get("n"), "n_ref": y["n"], "max_inner_dev": mi})
            if order[v] > order[worst]:
                worst = v
    r.update(verdict=worst, diff=detail)
    return r


def compare(marks, geom_spec, vol, tol=0.4, trim_ends=False):
    rows, cache = [], {}
    for key, m in marks.items():
        page, col = (int(x) for x in key.split(":"))
        pg = cache.setdefault(page, geom.load(geom_spec, vol, page))
        g = pg.get(col)
        r = {"key": key}
        if m.get("skip"):
            r.update(verdict="skip", why=m["skip"])
        elif m.get("segments") is not None and g is not None and not m.get("unsure"):
            r.update(compare_segments(m, g, tol, trim_ends))
        elif g is None or not g["plain"]:
            r.update(verdict="skip", why="参照列不是纯正文单字列或缺失")
        elif m.get("unsure"):
            r.update(verdict="unsure", n_ai=m.get("n"), n_ref=g["n"], note=m.get("note", ""))
        else:
            ref = g["bounds"]; ai = m["bounds"]
            pitch = statistics.median(b - a for a, b in zip(ref, ref[1:]))
            r.update(n_ai=m["n"], n_ref=g["n"], pitch=round(pitch, 1))
            if m["n"] != g["n"] or len(ai) != m["n"] + 1:
                r["verdict"] = "count_diff"
            else:
                dev = [abs(x - y) / pitch for x, y in zip(ai, ref)]
                inner = dev[1:-1]
                r["max_inner_dev"] = round(max(inner), 3) if inner else 0.0
                r["max_outer_dev"] = round(max(dev[0], dev[-1]), 3)
                r["verdict"] = "agree" if (not inner or max(inner) <= tol) else "cut_diff"
        rows.append(r)
    v = [r["verdict"] for r in rows]
    scored = [r for r in rows if r["verdict"] in ("agree", "cut_diff", "count_diff", "seg_diff")]
    summ = dict(columns=len(rows), scored=len(scored), agree=v.count("agree"), cut_diff=v.count("cut_diff"),
                count_diff=v.count("count_diff"), seg_diff=v.count("seg_diff"), unsure=v.count("unsure"), skip=v.count("skip"),
                agree_rate=round(v.count("agree") / len(scored), 3) if scored else None,
                count_agree_rate=round((v.count("agree") + v.count("cut_diff")) / len(scored), 3) if scored else None)  # 字数、段结构都对（切点可能偏）
    return summ, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--marks", required=True); ap.add_argument("--geom", required=True)
    ap.add_argument("--vol", required=True); ap.add_argument("--tol", type=float, default=0.4)
    ap.add_argument("--out"); ap.add_argument("--trim-ends", action="store_true", help="夹注列：参照列首/尾比 AI 多的 char 段（产物空白位上的格）忽略后再比")
    a = ap.parse_args()
    summ, rows = compare(json.loads(Path(a.marks).read_text(encoding="utf-8")), a.geom, a.vol, a.tol, a.trim_ends)
    print(json.dumps(summ, ensure_ascii=False))
    for r in rows:
        if r["verdict"] not in ("agree",):
            print(r)
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summ, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
