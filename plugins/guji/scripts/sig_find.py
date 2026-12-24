#!/usr/bin/env python3
"""找署名列候选：只跑 border_detect（快），按 13 个窗的墨量找孤立的非空窗。

用法（先 `guji source pull <册>`，再对候选页跑 border_detect：
  GUJI_PRODUCTS_DIR=/tmp/bd guji pipeline guji_default <册> -w . --from border_detect --to border_detect --pages 1-180 --force --no-pack --no-prep --allow-cv-mismatch --why x）::
    python3 sig_find.py --ws . --vol 003 --products /tmp/bd [--pages 20-60]
输出：每个候选「册:页:窗号(右起)」；窗号＝row_segment 的 col 号，可直接给 sig_pin.py --target。
判据：某窗墨量≥0.12 而左右邻窗墨量<0.012（孤立列；卷末叶署名列左右都是空窗，卷末半空叶也成立）。只是候选，用 sig_pin.py 出叠图看图确认（34 字小字）。
"""
import argparse, json, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None


def page_windows(img, bd, n=34):
    b = bd['borders']; W = b['width']
    ty = b['top']['y_at_right']; by = b['bottom']['y_at_right']; ym = (ty + by) / 2
    vs = b['verticals']
    if len(vs) < 14: return None
    xs = [v['x_at_top'] + v['slope'] * (ym - ty) for v in vs]; xs.sort()
    im = np.array(Image.open(img).convert('L')) < 130; H = im.shape[0]
    y0 = int(ty + 80); y1 = int(by - 80)
    out = []
    for i in range(13):
        a = int(W - 1 - xs[i + 1]) + 20; c = int(W - 1 - xs[i]) - 20     # right-origin → image x
        if c <= a: out.append((0, False)); continue
        seg = im[y0:y1, a:c]; ink = float(seg.mean())
        p = np.convolve(seg.mean(1), np.ones(9) / 9, 'same'); p = p - p.mean(); L = len(p)
        ac = np.correlate(p, p, 'full')[L - 1:]; ac = ac / (ac[0] + 1e-9)
        pk = lambda pit: float(ac[int(0.8 * pit):int(1.25 * pit) + 1].max())
        out.append((ink, pk(L / n) > 0.12 and pk(L / n) > pk(L / 25) + 0.05))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ws', default='.'); ap.add_argument('--vol', required=True); ap.add_argument('--products', required=True)
    ap.add_argument('--pages', default=None, help='起-止页，缺省查 border_detect 目录里实有的全部页')
    a = ap.parse_args()
    d = f'{a.products}/{a.vol}/border_detect' if os.path.isdir(f'{a.products}/{a.vol}') else f'{a.products}/border_detect'
    pages = sorted(int(x[1:-5]) for x in os.listdir(d) if x.startswith('p') and x.endswith('.json') and x[1:-5].isdigit())
    if a.pages:
        lo, _, hi = a.pages.partition('-'); lo = int(lo); hi = int(hi or lo)
        pages = [p for p in pages if lo <= p <= hi]
    for pg in pages:
        f = f'{d}/p{pg:04d}.json'
        r = page_windows(f'{a.ws}/data_full/{a.vol}/{pg}.png', json.load(open(f)))
        if not r: continue
        ink = [i for i, _ in r]
        # 署名列：孤立的非空窗（左右邻窗都近乎空，且不在最外两窗），同页最左窗常是卷题列
        cand = [i + 1 for i in range(1, 12) if ink[i] >= 0.12 and ink[i - 1] < 0.012 and ink[i + 1] < 0.012]
        if cand:
            print(f'署名列候选 {a.vol}:{pg} 窗(右起){cand} 各窗墨量 {[round(x, 2) for x in ink]}', flush=True)


if __name__ == '__main__':
    main()
