#!/usr/bin/env python3
"""框偏／条带／噪点格的环墨扫描（只打旗，不进 seg gate；CV2/GM2，全唐文 12-10 方法）。

为什么只打旗：环墨比单独当 seg gate 判据误报极高（剔线后查全 0.82→0.24，命中多是列端格；宽高比单独不能标 seg_defect）。
本脚本只出「候选清单＋缩略图」给人／AI 看图，真错再 `guji seg pin` 钉；不改产物、不挡标 main。

用法：
  ring_ink_scan.py --packs DIR --imgs DIR --vols 01,02 [--pages 1-50] [--out out]
    DIR/packs/<册>/row_segment/pNNNN.json   （guji pipeline products pack fetch <册> --label … --root DIR/packs 取回）
    DIR/imgs/<册>/<页>.png                  原图（guji source pull）
  ring_ink_scan.py --selftest                自带合成图自测

输出 out/candidates.tsv：册 页 列 格 种类 环墨 框内墨 高 宽 相对正文高 命中 ；out/thumbs/*.png（红框＝格，12 格一张自己拼）。
判据（切分复核钉子与重切.md「框偏／拆块／噪点」节）：环墨（框外 3px 圈内墨占比，先剔整行水平线）>0.12，
或 高<90px／<0.55×本页正文格高，或框内墨<0.025；宽高比≥1.5 且宽≥150 记为「并格疑」另标。
坐标：cv 的 x 是离页面右缘的距离，取框要用 W−x。
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np

RING_PX = 3
RING_MIN, INK_MIN, H_ABS, H_REL, WIDE_R, WIDE_MIN = 0.12, 0.025, 90, 0.55, 1.5, 150


def binarize(gray: np.ndarray) -> np.ndarray:
    _, b = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return b.astype(np.uint8)


def strip_hlines(b: np.ndarray, min_len: int = 120) -> np.ndarray:
    """剔整行水平线（版框横线、列端底线），不然它们落进框外圈会被误当环墨。"""
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (min_len, 1))
    lines = cv2.morphologyEx(b, cv2.MORPH_OPEN, k)
    return cv2.bitwise_and(b, cv2.bitwise_not(lines * 255).astype(np.uint8) // 255) if lines.any() else b


def box_of(quad: list, W: int) -> tuple[int, int, int, int]:
    xs = [W - p[0] for p in quad]
    ys = [p[1] for p in quad]
    return int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))


def cell_metrics(b: np.ndarray, box: tuple[int, int, int, int]) -> tuple[float, float]:
    H, W = b.shape
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0:
        return 0.0, 0.0
    inner = b[y0:y1, x0:x1]
    ox0, oy0, ox1, oy1 = max(x0 - RING_PX, 0), max(y0 - RING_PX, 0), min(x1 + RING_PX, W), min(y1 + RING_PX, H)
    outer = b[oy0:oy1, ox0:ox1]
    ring_area = outer.size - inner.size
    ring_ink = (outer.sum() - inner.sum()) / ring_area if ring_area > 0 else 0.0
    return float(ring_ink), float(inner.mean())


def scan_page(img: np.ndarray, rs: dict, vol: str, page: int) -> list[list]:
    H, W = img.shape[:2]
    b = strip_hlines(binarize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img))
    rows, boxes = [], []
    for c in rs["cells"]["columns"]:
        for ce in c["cells"]:
            if ce.get("kind") == "blank" or not ce.get("quad_page"):
                continue
            boxes.append((c["col"], ce, box_of(ce["quad_page"], W)))
    body_h = statistics.median([bx[3] - bx[1] for _, ce, bx in boxes if not str(ce.get("kind")).startswith("jiazhu")] or [0])
    for col, ce, bx in boxes:
        ring, ink = cell_metrics(b, bx)
        h, w = bx[3] - bx[1], bx[2] - bx[0]
        hit = []
        if ring > RING_MIN:
            hit.append("环墨")
        if h < H_ABS or (body_h and h < H_REL * body_h):
            hit.append("条带")
        if ink < INK_MIN:
            hit.append("框内无墨")
        if w / max(h, 1) >= WIDE_R and w >= WIDE_MIN:
            hit.append("并格疑")
        if hit:
            rows.append([vol, page, col, f"{ce.get('slot')}{ce.get('sub') or ''}", ce.get("kind"),
                         round(ring, 3), round(ink, 3), h, w, round(h / body_h, 2) if body_h else "", "、".join(hit)])
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--packs"), ap.add_argument("--imgs"), ap.add_argument("--vols")
    ap.add_argument("--pages", help="如 1-50 或 3,5,9；缺省全部")
    ap.add_argument("--out", default="ring-ink-out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not (a.packs and a.imgs and a.vols):
        ap.error("要 --packs --imgs --vols")
    want = None
    if a.pages:
        want = set()
        for p in a.pages.split(","):
            lo, _, hi = p.partition("-")
            want |= set(range(int(lo), int(hi or lo) + 1))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    allrows = []
    for vol in a.vols.split(","):
        for f in sorted((Path(a.packs) / vol / "row_segment").glob("p*.json")):
            page = int(f.stem[1:])
            if want and page not in want:
                continue
            ip = Path(a.imgs) / vol / f"{page}.png"
            if not ip.exists():
                print(f"· 缺原图 {ip}，跳过", file=sys.stderr)
                continue
            allrows += scan_page(cv2.imread(str(ip)), json.loads(f.read_text(encoding="utf-8")), vol, page)
    head = ["册", "页", "列", "格", "种类", "环墨", "框内墨", "高", "宽", "相对正文高", "命中"]
    (out / "candidates.tsv").write_text("\n".join("\t".join(map(str, r)) for r in [head, *allrows]) + "\n", encoding="utf-8")
    print(f"候选 {len(allrows)} 格 → {out/'candidates.tsv'}（只打旗，真错再 guji seg pin；环墨单独不当 gate 判据）")
    return 0


def selftest() -> int:
    img = np.full((400, 300, 3), 255, np.uint8)
    cv2.rectangle(img, (100, 100), (160, 160), (0, 0, 0), -1)          # 框内有字
    cv2.rectangle(img, (95, 100), (99, 160), (0, 0, 0), -1)            # 框外紧贴一条竖笔画（环墨）
    cv2.line(img, (0, 300), (299, 300), (0, 0, 0), 2)                   # 整行横线：应被剔掉
    W = 300
    quad = lambda x0, y0, x1, y1: [[W - x0, y0], [W - x1, y0], [W - x1, y1], [W - x0, y1]]
    rs = {"cells": {"columns": [{"col": 1, "cells": [
        {"slot": 1, "sub": "", "kind": "char", "quad_page": quad(100, 100, 160, 160)},
        {"slot": 2, "sub": "", "kind": "char", "quad_page": quad(100, 295, 160, 305)}]}]}}
    rows = scan_page(img, rs, "01", 1)
    hits = {r[3]: r[-1] for r in rows}
    assert "环墨" in hits.get("1", ""), rows
    assert "环墨" not in hits.get("2", ""), rows                         # 横线已剔
    print("selftest ok", rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
