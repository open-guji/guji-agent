"""列几何读取：金标 jsonl 或产物包 row_segment。坐标一律 raw_page_px@top-right（x 从右往左量）。"""
from __future__ import annotations
import json
from pathlib import Path


def _segments(cs):
    """按阅读顺序把格分成段：char（大字）／jiazhu（雙行小注，a 右行、b 左行各自一列界线）／solo（jiazhu_solo 单行小注）。
    a、b 两行的 y 界线各自独立（金标里约 18% 的槽两行不齐），字数也可相差 1；只有 a 无 b 时 b 行为空。"""
    segs, cur = [], None
    for c in cs:
        k, sub = c.get("kind"), c.get("sub")
        t = "char" if k == "char" else "solo" if k == "jiazhu_solo" else "jiazhu" if k in ("jiazhu_a", "jiazhu_b") else None
        if t is None:
            t = "char"
        if cur is None or cur["type"] != t:
            cur = {"type": t, "cells": []}
            segs.append(cur)
        cur["cells"].append(c)

    def bnds(cells):
        cells = sorted(cells, key=lambda c: min(p[1] for p in c["quad"]))
        if not cells:
            return {"n": 0, "bounds": [], "pitch": None}
        tops = [min(p[1] for p in c["quad"]) for c in cells]
        bots = [max(p[1] for p in c["quad"]) for c in cells]
        hs = sorted(b - t for t, b in zip(tops, bots))
        return {"n": len(cells), "bounds": tops + [bots[-1]], "pitch": hs[len(hs) // 2]}
    out = []
    for sg in segs:
        if sg["type"] == "jiazhu":
            out.append({"type": "jiazhu", "a": bnds([c for c in sg["cells"] if c.get("sub") == "a"]),
                        "b": bnds([c for c in sg["cells"] if c.get("sub") == "b"])})
        else:
            out.append({"type": sg["type"], **bnds(sg["cells"])})
    return out


def _col_from_cells(cells):
    """cells: [{'slot','sub','kind','quad'}] → dict(x0,x1,y0,y1,bounds,kinds)；bounds＝每格上沿＋末格下沿（只对纯 char 列有意义）。"""
    cs = [c for c in cells if c.get("quad")]
    if not cs:
        return None
    xs = [p[0] for c in cs for p in c["quad"]]
    ys = [p[1] for c in cs for p in c["quad"]]
    kinds = [c.get("kind") for c in cs]
    tops = [min(p[1] for p in c["quad"]) for c in cs]
    bots = [max(p[1] for p in c["quad"]) for c in cs]
    plain = all(k == "char" for k in kinds) and not any(c.get("sub") for c in cs)
    return dict(x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys), kinds=kinds, plain=plain,
                bounds=(tops + [bots[-1]]) if plain else None, n=len(cs), segments=_segments(cs))


def load_gold(gold_dir: Path, vol: str, page: int):
    """dataset cut-bench/<书>/<册>-<页4位>.jsonl → {col: geom}；册号带不带前导零都试。"""
    for v in {vol, vol.lstrip("0") or "0", vol.zfill(2), vol.zfill(3)}:
        f = Path(gold_dir) / f"{v}-{page:04d}.jsonl"
        if f.exists():
            break
    else:
        return {}
    out = {}
    for line in f.read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        if "cells" not in d:
            continue
        g = _col_from_cells([{"slot": c["slot"], "sub": c.get("sub"), "kind": c.get("kind"), "quad": c["quad"]}
                             for c in d["cells"]])
        if g is None:
            continue
        g["meta"] = {k: d.get(k) for k in ("label_origin", "checked_level", "status", "n")}
        out[d["col"]] = g
    return out


def load_pack(book_products: Path, page: int):
    """产物根/<书>/row_segment/p<页>.json → {col: geom}（非 blank 格；quad_page）。"""
    f = Path(book_products) / "row_segment" / f"p{page}.json"
    if not f.exists():   # 产物包里页号补零成 p0050.json（pack fetch 取出的就是这种）
        f = Path(book_products) / "row_segment" / f"p{int(page):04d}.json"
    if not f.exists():
        f = Path(book_products) / "row_segment" / f"p{page:04d}.json"
    if not f.exists():
        return {}
    d = json.loads(f.read_text(encoding="utf-8"))
    d = d.get("cells", d)
    out = {}
    for cc in d.get("columns") or []:
        cells = [c for c in cc.get("cells") or [] if c.get("kind") not in ("blank", None) and c.get("quad_page")]
        if not cells:
            continue
        g = _col_from_cells([{"slot": c.get("slot"), "sub": c.get("sub"), "kind": c.get("kind"), "quad": c["quad_page"]}
                             for c in cells])
        if g is not None:
            out[cc["col"]] = g
    return out


def load(spec: str, vol: str, page: int):
    """spec: gold:<目录> 或 pack:<产物根/书>"""
    kind, _, path = spec.partition(":")
    if kind == "gold":
        return load_gold(Path(path), vol, page)
    if kind == "pack":
        return load_pack(Path(path), page)
    raise SystemExit(f"--geom 只认 gold:<目录> 或 pack:<产物根/书>，收到 {spec!r}")
