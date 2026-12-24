#!/usr/bin/env python3
"""卷末叶署名列（固定 34 字）按墨块切点出整列钉草稿＋叠图。

背景：全上古文各册卷末叶有一列署名「賜進士出身二品銜廣東等處提刑按察使司按察使兼管驛傳事務黃岡王毓藻校刊」
共 34 字，列里小字，row_segment 按正文行距切成 25 格（并字）。做法同全上古文 001/003/023 的 34 格整列钉。

找候选：``--scan 1-168``（对已重放出 row_segment 的页，自相关判行距 L/34；候选还要看图确认）。

用法（在书的工作区里跑，先用本册产物重放过该页，见下）::

    python3 sig_pin.py --ws . --vol 003 --products /tmp/pr --target 51:10 --target 67:10 \
        --out /tmp/sigpins [--n 34] [--why "署名列34字并字"]

前提：
  * 该册原图已拉好（``guji source pull <册>``），在 ``<ws>/data_full/<册>/<页>.png``；
  * ``--products`` 目录里有该页的 row_segment 产物（``guji pipeline guji_default <册> --from border_detect
    --to cell_shrink --pages N --force --no-pack --no-prep --allow-cv-mismatch --why x``，GUJI_PRODUCTS_DIR=该目录）；
输出（每个 target）：
  * ``<out>/<册>-<页>-<列>/item.json``：``guji seg pin --ys`` 起稿的整列钉（含 geom，可 db sync 推库）；
  * ``<out>/<册>-<页>-<列>.png``：列叠图（红线＝34 个格界，请逐字看一遍有没有并字／劈字）；
  * 终端打印每格高度，最小／最大格高比平均偏离太大的会提示。
切法：列内 ink 投影，用 DP 在每个均分位置 ±30% 内找 33 条谷值界，格长限制在 0.62–1.5 倍平均格长，最后一格收到版框前。
推库前要重放验证（用钉后的 manual-cells 重放该页，应 34 格、无 flags），再给验收线看叠图。
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None


def cut_dp(img_path, col, n=34, lam=0.35):
    im = np.array(Image.open(img_path).convert('L')); H, W = im.shape
    cells = col['cells']; c0 = cells[0]; cl = cells[-1]
    off = c0['quad_page'][0][1] - c0['y0']          # 页 y = 列 y + off
    ytop = c0['y0']; ybot = cl['y1']
    q0 = c0['quad_page']; q1 = cl['quad_page']
    prof = []
    for yc in range(int(ytop), int(ybot)):
        t = (yc - ytop) / (ybot - ytop)
        xl = q0[1][0] * (1 - t) + q1[1][0] * t; xh = q0[0][0] * (1 - t) + q1[0][0] * t
        a = int(W - 1 - xh); b = int(W - 1 - xl); yp = int(yc + off)
        prof.append((im[yp, a:b] < 130).mean())
    p = np.convolve(np.array(prof), np.ones(9) / 9, 'same'); L = len(p); pit = L / n
    S = 4; m = L // S; INF = 1e9
    best = np.full((n + 1, m + 1), INF); arg = np.zeros((n + 1, m + 1), int); best[0][0] = 0
    lo_l = int(0.62 * pit / S); hi_l = int(1.5 * pit / S)
    for k in range(1, n + 1):
        for j in range(1, m + 1):
            for l in range(lo_l, hi_l + 1):
                i = j - l
                if i < 0: break
                if best[k - 1][i] >= INF: continue
                c = best[k - 1][i] + (p[min(L - 1, j * S)] if k < n else 0) * 3 + lam * ((l * S - pit) / pit) ** 2
                if c < best[k][j]: best[k][j] = c; arg[k][j] = i
    j = m if best[n][m] < INF else int(np.argmin(best[n]))
    bs = [j * S]
    for k in range(n, 0, -1):
        j = arg[k][j]; bs.append(j * S)
    bs = bs[::-1]; bs[-1] = L
    ys = [round(ytop + b, 1) for b in bs]
    return ys, off, (a, b)


def col_profile(img_path, col):
    """列内 ink 投影（沿列 y），返回 (profile, ytop)。"""
    im = np.array(Image.open(img_path).convert('L')); H, W = im.shape
    cells = col['cells']; c0 = cells[0]; cl = cells[-1]
    off = c0['quad_page'][0][1] - c0['y0']; ytop = c0['y0']; ybot = cl['y1']
    q0 = c0['quad_page']; q1 = cl['quad_page']
    prof = []
    for yc in range(int(ytop), int(ybot)):
        t = (yc - ytop) / (ybot - ytop)
        xl = q0[1][0] * (1 - t) + q1[1][0] * t; xh = q0[0][0] * (1 - t) + q1[0][0] * t
        a = int(W - 1 - xh); b = int(W - 1 - xl); yp = int(yc + off)
        prof.append((im[yp, a:b] < 130).mean())
    return np.convolve(np.array(prof), np.ones(9) / 9, 'same')


def looks_like_sig(img_path, col, n=34):
    """判断一列像不像「n 字小字列被切成 25 格」：行距约 L/n 而不是 L/25。
    取投影自相关在 0.8–1.25×(L/n) 内的最大峰，与 0.8–1.25×(L/25) 内的最大峰比。返回 (是否, 比值)。"""
    cells = col['cells'] or []
    if len(cells) < 20: return False, 0.0
    p = col_profile(img_path, col); p = p - p.mean(); L = len(p)
    ac = np.correlate(p, p, 'full')[L - 1:]; ac = ac / (ac[0] + 1e-9)
    def peak(pit): return float(ac[int(0.8 * pit):int(1.25 * pit) + 1].max())
    a = peak(L / n); b = peak(L / len(cells))
    return a > b + 0.05 and a > 0.12, round(a - b, 3)


def overlay(img_path, col, ys, off, out_png):
    im = Image.open(img_path).convert('RGB'); W, H = im.size
    c0 = col['cells'][0]; q = c0['quad_page']
    x0 = int(W - 1 - q[0][0]) - 40; x1 = int(W - 1 - q[1][0]) + 40
    y0 = int(ys[0] + off) - 40; y1 = int(ys[-1] + off) + 40
    crop = im.crop((max(0, x0), max(0, y0), min(W, x1), min(H, y1)))
    dr = ImageDraw.Draw(crop)
    for y in ys:
        yy = y + off - max(0, y0)
        dr.line([(0, yy), (crop.size[0], yy)], fill=(255, 0, 0), width=2)
    for i in range(len(ys) - 1):
        dr.text((3, (ys[i] + off - max(0, y0)) + 3), str(i + 1), fill=(0, 0, 255))
    s = 0.5; crop = crop.resize((int(crop.size[0] * s), int(crop.size[1] * s)))
    crop.save(out_png)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ws', default='.'); ap.add_argument('--vol', required=True)
    ap.add_argument('--products', required=True); ap.add_argument('--target', action='append', default=[], help='页:列[:lam]；lam 是格高先验权重，缺省0.35，界线切进字时单列加大到2.0（会整列移位，用后必看图）')
    ap.add_argument('--out', required=True); ap.add_argument('--n', type=int, default=34)
    ap.add_argument('--why', default='卷末署名列34字并字，按墨块切点整列钉')
    ap.add_argument('--scan', help='页码列表如 1-168 或 51,67：在 --products 里扫这些页的所有列，只打印像署名列的（不出钉）')
    ap.add_argument('--no-draft', action='store_true', help='只出叠图和格界，不调 guji seg pin')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.scan:
        pgs = []
        for part in a.scan.split(','):
            lo, _, hi = part.partition('-'); pgs += range(int(lo), int(hi or lo) + 1)
        for pg in pgs:
            f = f'{a.products}/{a.vol}/row_segment/p{pg:04d}.json'
            if not os.path.exists(f): f = f'{a.products}/row_segment/p{pg:04d}.json'
            if not os.path.exists(f): continue
            rs = json.load(open(f))
            for c in rs['cells']['columns']:
                if not c.get('ok') or not c.get('cells'): continue
                ok, sc = looks_like_sig(f'{a.ws}/data_full/{a.vol}/{pg}.png', c, a.n)
                if ok: print(f'候选 {a.vol}:{pg}:{c["col"]} 格数 {len(c["cells"])} 得分 {sc}')
        return
    for t in a.target:
        tp = t.split(':'); pg, cn = int(tp[0]), int(tp[1]); lam = float(tp[2]) if len(tp) > 2 else 0.35
        rs = json.load(open(f'{a.products}/{a.vol}/row_segment/p{pg:04d}.json')) if os.path.isdir(f'{a.products}/{a.vol}') \
            else json.load(open(f'{a.products}/row_segment/p{pg:04d}.json'))
        col = next(c for c in rs['cells']['columns'] if c['col'] == cn)
        img = f'{a.ws}/data_full/{a.vol}/{pg}.png'
        ys, off, _ = cut_dp(img, col, a.n, lam)
        hs = np.diff(ys); print(f'{a.vol}:{pg}:{cn} 原格数 {len(col["cells"])} -> {a.n}；格高 min {hs.min():.0f} max {hs.max():.0f} 均 {hs.mean():.0f}')
        tag = f'{a.vol}-{pg}-{cn}'
        overlay(img, col, ys, off, f'{a.out}/{tag}.png')
        json.dump(ys, open(f'{a.out}/{tag}.ys.json', 'w'))
        if not a.no_draft:
            env = dict(os.environ); env['GUJI_PRODUCTS_DIR'] = os.path.abspath(a.products)
            subprocess.run(['guji', 'seg', 'pin', f'{a.vol}:{pg}:{cn}', '--ys', ','.join(str(y) for y in ys),
                            '--why', a.why, '--out', f'{a.out}/{tag}', '-w', a.ws], check=True, env=env)


if __name__ == '__main__':
    main()
