#!/usr/bin/env python3
"""无参校、库首选高分的格 → 「库首选预填、只点错的」核对页（char_grid）。

用法（在书仓根跑，data_full/<册>/<页>.png 是书影，--products 是 main 产物包根）：
  python3 mk_confirm_page.py --vol 02 --products /tmp/pack --cells cells.tsv --out /tmp/lg
cells.tsv：每行  页:列:行[后缀]<TAB>库首选字   （如 71:8:7<TAB>考）
然后：
  guji review-pages build char_grid --items /tmp/lg/items.jsonl --book <书id> \
      --out /tmp/lg/page.html --allow-missing-u --skip-seg-gate "<理由：看过图，非切分问题>"
  复制到 /home/user 下，补 <!DOCTYPE html> 与 <meta name="claude:search" ...>，
  publish_files，再 declare_capabilities {db:{},user:{}}（base_version 用发布返回的 version）。
"""
import argparse, json, os, cv2
from guji_manager.review_pages.cell_image import crop_cell_by_key
from guji_manager._cv import ProductStore

ap = argparse.ArgumentParser()
ap.add_argument('--vol', required=True)
ap.add_argument('--products', required=True)
ap.add_argument('--cells', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--img-dir', default='data_full')
a = ap.parse_args()
os.makedirs(a.out + '/img', exist_ok=True)
st = ProductStore(a.products)
items = []
for ln in open(a.cells, encoding='utf-8'):
    if not ln.strip():
        continue
    k, ch = ln.rstrip('\n').split('\t')[:2]
    key = f'{a.vol}:{k}'
    page = int(k.split(':')[0])
    img = cv2.imread(f'{a.img_dir}/{a.vol}/{page}.png')
    # ctx=1 带上下邻字，mark=True 画框；坐标是右上原点，别自己画框
    cr = crop_cell_by_key(key, img, store=st, ctx=1, pad=20, mark=True, box='char')
    if cr is None:
        print('跳过（无框）', key)
        continue
    h = 220
    cr = cv2.resize(cr, (int(cr.shape[1] * h / cr.shape[0]), h))
    f = f"{a.out}/img/{key.replace(':', '_')}.png"
    cv2.imwrite(f, cr)
    items.append({'id': key, 'pre': ch, 'pre_conf': 'high', 'img': f})
open(a.out + '/items.jsonl', 'w', encoding='utf-8').write(
    '\n'.join(json.dumps(i, ensure_ascii=False) for i in items) + '\n')
print(len(items), '格 →', a.out + '/items.jsonl')
