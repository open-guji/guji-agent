#!/usr/bin/env python3
"""裁字格图的公共函数（带镜像换算与自检）。

**坐标口径**：cv 产物里 `bbox_page`、`quad_page`、表格 `vlines` 等页坐标一律是**右上原点**：x_tr = W-1-x（数小的靠右、先读），
y 向下。PIL／OpenCV 裁图用的是左上原点，**必须先把 x 镜像**：左上原点框 = (W-1-x1, y0, W-1-x0, y1)。
忘了镜像，红框落在别的列上，看到的是邻列的字或空白、会把对的钉当成错的（CV4 2026-12-22 脉经重放，27 格「钉错」全是这个坑）。

用法（命令行）：
  crop_cell.py --image 页.png --cell-json <产物>/cell_shrink/p0047.json --cell 6:47:1:1 --out a.png [--overlay 整页叠框.png]
库内用：from crop_cell import page_box_to_image_box, crop_cell, orientation_check, overlay_page

自检（`orientation_check`）：取该页全部字格框，分别按「镜像」与「不镜像」算框内墨比，镜像口径应明显更高；不是（≤）就抛 AssertionError。
`overlay_page` 把全部框叠回整页缩略图，肉眼再看一眼框是否都压在字上。
"""
from __future__ import annotations

import argparse
import json
import sys

from PIL import Image, ImageDraw


def page_box_to_image_box(bbox_page, width: int):
    """右上原点页坐标 [x0,y0,x1,y1]（x 小的靠右）→ 左上原点图像坐标 (left, top, right, bottom)。"""
    a, y0, b, y1 = bbox_page
    return (width - 1 - b, y0, width - 1 - a, y1)


def _ink_fraction(gray, box, thr: int) -> float:
    l, t, r, b = (int(round(v)) for v in box)
    l, r = max(0, l), min(gray.width, r)
    t, b = max(0, t), min(gray.height, b)
    if r <= l or b <= t:
        return 0.0
    px = gray.crop((l, t, r, b)).tobytes()
    n = len(px)
    return sum(1 for p in px if p < thr) / n if n else 0.0


def orientation_check(img: Image.Image, bboxes, sample: int = 60, min_gain: float = 1.05) -> float:
    """镜像口径的平均框内墨比 / 不镜像口径的，应 ≥ min_gain；否则 AssertionError（坐标口径或图不对）。返回比值。"""
    gray = img.convert("L")
    thr = int(sum(gray.resize((64, 64)).tobytes()) / (64 * 64) * 0.75)
    pick = list(bboxes)[:: max(1, len(list(bboxes)) // sample)][:sample]
    W = gray.width
    right = [_ink_fraction(gray, page_box_to_image_box(b, W), thr) for b in pick]
    wrong = [_ink_fraction(gray, (b[0], b[1], b[2], b[3]), thr) for b in pick]
    mr, mw = sum(right) / max(1, len(right)), sum(wrong) / max(1, len(wrong))
    ratio = mr / mw if mw > 0 else float("inf")
    assert ratio >= min_gain, f"框内墨比镜像 {mr:.3f} 不高于不镜像 {mw:.3f}（比值 {ratio:.2f}）：页坐标口径或图对不上，别据此看图下结论"
    return ratio


def crop_cell(img: Image.Image, bbox_page, pad_w: float = 1.0, pad_h: float = 1.5, mark: bool = True, check_bboxes=None) -> Image.Image:
    """裁一格带邻格上下文：左右各 pad_w 个格宽、上下各 pad_h 个格高，红框标这一格。
    `check_bboxes`（整页字格框列表）给了就先做 `orientation_check`。"""
    if check_bboxes:
        orientation_check(img, check_bboxes)
    l, t, r, b = page_box_to_image_box(bbox_page, img.width)
    w, h = r - l, b - t
    box = (max(0, int(l - pad_w * w)), max(0, int(t - pad_h * h)), min(img.width, int(r + pad_w * w)), min(img.height, int(b + pad_h * h)))
    c = img.convert("RGB").crop(box)
    if mark:
        ImageDraw.Draw(c).rectangle((l - box[0], t - box[1], r - box[0], b - box[1]), outline=(255, 0, 0), width=2)
    return c


def overlay_page(img: Image.Image, bboxes, out: str, scale: float = 0.25) -> None:
    """把整页全部字格框叠回缩略图存盘（自检用：框应压在字上，而不是列间空白）。"""
    c = img.convert("RGB")
    d = ImageDraw.Draw(c)
    for bb in bboxes:
        l, t, r, b = page_box_to_image_box(bb, c.width)
        d.rectangle((l, t, r, b), outline=(255, 0, 0), width=2)
    c = c.resize((int(c.width * scale), int(c.height * scale)))
    c.save(out)


def _page_bboxes(cell_json: dict):
    cols = cell_json["char_index"]["columns"]
    return [ch["bbox_page"] for col in cols for ch in col["chars"] if ch.get("bbox_page")], {ch["id"]: ch["bbox_page"] for col in cols for ch in col["chars"] if ch.get("bbox_page")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True)
    ap.add_argument("--cell-json", required=True, help="产物 cell_shrink/pNNNN.json（char_index.columns[].chars[].bbox_page）")
    ap.add_argument("--cell", required=True, help="格号，如 6:47:1:1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--overlay", help="另存整页叠框缩略图")
    a = ap.parse_args(argv)
    img = Image.open(a.image)
    boxes, by_id = _page_bboxes(json.load(open(a.cell_json, encoding="utf-8")))
    ratio = orientation_check(img, boxes)
    print(f"自检通过：镜像口径框内墨比是不镜像的 {ratio:.2f} 倍")
    crop_cell(img, by_id[a.cell]).save(a.out)
    if a.overlay:
        overlay_page(img, boxes, a.overlay)
    return 0


if __name__ == "__main__":
    sys.exit(main())
