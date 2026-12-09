#!/usr/bin/env python3
"""盲标结果与产物（或金标）比对。

标注文件 marks.json（blind_col.py 出的 marks.template.json 填好）::
  {"<页>:<列>": {"n": 字数, "bounds": [y0, y1, …, yn], "unsure": false, "note": ""}}
bounds 是原图 y（图左侧尺上读，右上原点系的 y 与左上原点同向），n+1 个值：首格上沿、各格界线、末格下沿。
只管纯正文单字列；雙行小注、空格、并格列不在此法内，标 `"skip": "原因"`，走人审。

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


def compare(marks, geom_spec, vol, tol=0.4):
    rows, cache = [], {}
    for key, m in marks.items():
        page, col = (int(x) for x in key.split(":"))
        pg = cache.setdefault(page, geom.load(geom_spec, vol, page))
        g = pg.get(col)
        r = {"key": key}
        if m.get("skip"):
            r.update(verdict="skip", why=m["skip"])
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
    scored = [r for r in rows if r["verdict"] in ("agree", "cut_diff", "count_diff")]
    summ = dict(columns=len(rows), scored=len(scored), agree=v.count("agree"), cut_diff=v.count("cut_diff"),
                count_diff=v.count("count_diff"), unsure=v.count("unsure"), skip=v.count("skip"),
                agree_rate=round(v.count("agree") / len(scored), 3) if scored else None,
                count_agree_rate=round((v.count("agree") + v.count("cut_diff")) / len(scored), 3) if scored else None)
    return summ, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--marks", required=True); ap.add_argument("--geom", required=True)
    ap.add_argument("--vol", required=True); ap.add_argument("--tol", type=float, default=0.4)
    ap.add_argument("--out"); a = ap.parse_args()
    summ, rows = compare(json.loads(Path(a.marks).read_text(encoding="utf-8")), a.geom, a.vol, a.tol)
    print(json.dumps(summ, ensure_ascii=False))
    for r in rows:
        if r["verdict"] not in ("agree",):
            print(r)
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summ, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
