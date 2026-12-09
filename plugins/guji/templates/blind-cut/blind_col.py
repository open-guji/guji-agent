#!/usr/bin/env python3
"""盲标列图：给页号＋列号，出 ≥1 倍原图、不叠任何算法切线的整列图（左侧带原图 y 坐标尺）。

为什么：无金标册的验收靠「AI 先盲标、再和产物比对」（见 knowledge/1-新书启动/新书切分验收口径-无金标册.md）。
给 AI 看着算法线问「对不对」会被锚定；cell_shrink 的 bbox_page 是拉直空间的框，也不能直接裁原图。这里只用
`row_segment` 格的 quad_page（raw_page_px@top-right，已是原图坐标）定列的左右边与上下范围，**不画线、不画框**。

用法（云端，装了 open-guji-cv＋guji-manager；取原图要 GUJI 数据令牌，见项目管理指南「取令牌」）::

  # 1) 取原图（只拉要的页，落 <页>.png）
  python blind_col.py fetch --book-id 988g3f0wsu --vol 42 --pages 3,38,40 --raw-dir /tmp/raw/shiji42
  # 2) 出盲标图：--cols 写 页:列，逗号分隔
  python blind_col.py crop --raw-dir /tmp/raw/shiji42 --vol 42 --geom pack:<产物根>/<书> \\
        --cols 3:5,3:6,38:2 --out /tmp/blind/shiji42
  #    --geom gold:<dataset>/char-segmentation/cut-bench/<书> 用于校准（只取列左右边与上下范围，不用格线）

每列 1 张或多张 png（`p<页>_c<列>_a.png`…）：高于 --panel-h（缺省 900 px）就纵向分段（重叠 --overlap 120 px），一段一张图（不拼，免得看图工具缩小），
每张左侧是 y 坐标尺（刻度＝原图 y，每 50px 一刻、100px 标数）。**一律 1 倍，不缩小**；
`--scale` 只许 ≥1。同目录写 `index.json`（每图的段范围）和 `marks.template.json`（交给标注员填）。
标注格式见 blind_compare.py。
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def cmd_fetch(a):
    from guji_manager._cv import sources as S
    from guji_manager.cli_source import _src
    src = _src()
    table = S.read_table(src, a.book_id, S.norm_vol(a.vol), a.rev)
    want = {int(x) for x in a.pages.split(",")}
    t2 = dict(table)
    t2["pages"] = [p for p in table["pages"] if p["page"] in want]
    miss = want - {p["page"] for p in t2["pages"]}
    if miss:
        raise SystemExit(f"页表里没有这些页：{sorted(miss)}")
    to = Path(a.raw_dir)
    res = S.pull(src, t2, lambda page: to / f"{page}.png")
    print(f"✓ {a.book_id}/{a.vol} r{res['rev']:03d}：{res['pages']} 页 → {to}")


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def crop_col(img, g, ymin, ymax, a):
    """img: PIL 灰度/RGB（左上原点）；g: 列几何（右上原点）。返回 (PIL 图, panels[{y0,y1}], box)."""
    from PIL import Image, ImageDraw
    W, H = img.size
    wcol = g["x1"] - g["x0"]
    mx = max(20, int(wcol * a.x_margin))
    # 右上原点 → 左上原点
    xl = int(max(0, W - 1 - (g["x1"] + mx)))
    xr = int(min(W, W - 1 - (g["x0"] - mx) + 1))
    y0 = int(max(0, ymin)); y1 = int(min(H, ymax))
    segs, y = [], y0
    while True:
        ye = min(y + a.panel_h, y1)
        segs.append((y, ye))
        if ye >= y1:
            break
        y = ye - a.overlap
    ruler = 64
    pw = xr - xl
    s = a.scale
    pw2 = int(pw * s)
    ft = _font(13)
    tiles = []
    for i, (ys, ye) in enumerate(segs):
        ph2 = int((ye - ys) * s)
        canvas = Image.new("RGB", (ruler + pw2, ph2 + 22), (255, 255, 255))
        d = ImageDraw.Draw(canvas)
        tile = img.crop((xl, ys, xr, ye)).convert("RGB")
        if s != 1.0:
            tile = tile.resize((int(tile.width * s), int(tile.height * s)), Image.LANCZOS)
        canvas.paste(tile, (ruler, 22))
        d.text((4, 3), f"seg {chr(97+i)}  y {ys}-{ye}", fill=(0, 0, 0), font=ft)
        for yy in range((ys // 50 + 1) * 50, ye, 50):
            py = 22 + int((yy - ys) * s)
            big = yy % 100 == 0
            d.line([(ruler - (14 if big else 7), py), (ruler - 1, py)], fill=(200, 0, 0), width=1)
            if big:
                d.text((2, py - 7), str(yy), fill=(200, 0, 0), font=ft)
        tiles.append(canvas)
    return tiles, [{"y0": s0, "y1": e0} for s0, e0 in segs], dict(xl=xl, xr=xr)


def cmd_crop(a):
    if a.scale < 1.0:
        raise SystemExit("--scale 只许 ≥1（盲标要 ≥1 倍原图）")
    from PIL import Image
    import geom
    Image.MAX_IMAGE_PIXELS = None
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cols = [tuple(int(v) for v in c.split(":")) for c in a.cols.split(",")]
    cache, index, tmpl = {}, {}, {}
    for page, col in cols:
        if page not in cache:
            cache[page] = geom.load(a.geom, a.vol, page)
        pg = cache[page]
        if col not in pg:
            print(f"! {page}:{col} 几何里没有这一列，跳过", file=sys.stderr); continue
        g = pg[col]
        f = Path(a.raw_dir) / f"{page}.png"
        if not f.exists():
            print(f"! {f} 不存在（先 fetch）", file=sys.stderr); continue
        img = Image.open(f)
        if a.geom.startswith("pack:"):      # 同页各列的上下并集：列上下范围对所有列一视同仁，不泄漏本列切到哪
            ymin = min(v["y0"] for v in pg.values()); ymax = max(v["y1"] for v in pg.values())
            ymin -= a.y_margin; ymax += a.y_margin
        else:                                # gold：本列范围各外扩 1.5 格高
            ph = (g["y1"] - g["y0"]) / max(1, g["n"])
            ymin, ymax = g["y0"] - 1.5 * ph, g["y1"] + 1.5 * ph
        tiles, panels, box = crop_col(img, g, ymin, ymax, a)
        names = []
        for i, t in enumerate(tiles):
            name = f"p{page}_c{col}_{chr(97+i)}.png"
            t.save(out / name)
            names.append(name)
        index[f"{page}:{col}"] = dict(files=names, panels=panels, box=box, page_size=list(img.size), scale=a.scale)
        tmpl[f"{page}:{col}"] = {"n": None, "bounds": [], "unsure": False, "note": ""}
        print(f"✓ {page}:{col}  {len(names)} 张  {tiles[0].size[0]}×{tiles[0].size[1]}")
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "marks.template.json").write_text(json.dumps(tmpl, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fetch"); f.add_argument("--book-id", required=True); f.add_argument("--vol", required=True)
    f.add_argument("--pages", required=True); f.add_argument("--raw-dir", required=True); f.add_argument("--rev", type=int, default=None)
    c = sp.add_parser("crop"); c.add_argument("--raw-dir", required=True); c.add_argument("--vol", required=True)
    c.add_argument("--geom", required=True); c.add_argument("--cols", required=True); c.add_argument("--out", required=True)
    c.add_argument("--panel-h", type=int, default=900); c.add_argument("--overlap", type=int, default=120)
    c.add_argument("--scale", type=float, default=1.0); c.add_argument("--x-margin", type=float, default=0.3)
    c.add_argument("--y-margin", type=int, default=60)
    a = ap.parse_args()
    {"fetch": cmd_fetch, "crop": cmd_crop}[a.cmd](a)


if __name__ == "__main__":
    main()
