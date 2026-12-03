#!/usr/bin/env python3
"""给审阅页的每个待审格裁一张「所在列、上下各带 1 个字、目标字红框」的列图条。
红框=cell_shrink 的 bbox_page（页坐标）；bbox_col 只能在列图内部用，绝不能当页坐标画。

用法（在书的工作区外运行，需要已装 guji-cv 与 guji-manager，并已 `guji db pull -w <工作区>`）：
  python ctx_strips.py --ws <工作区> --cells cells.tsv --out img/ [--vols 01,02] [--context 3]

cells.tsv：带表头的制表符文件，必须有 instance_id 列，形如 v2:<册>:<页>:<列>:<格号>[a|b]。
每册的流程：取该册 ★main 产物包（要有 products/<册>/cell_shrink） → 取原图 → crop_cell（cv 统一取图入口）裁条并画红框 → 删原图。
输出：<out>/<instance_id 把冒号换成下划线>.png，宽约 300–400px，高 ≤460px。
没有列图的格（页或列在缓存里渲不出）不出图，页上应回退为单字图并标「无列图」。
不写库、不改产物指纹；原图用完即删，磁盘紧时注意 data_full/ 软链。
"""
import argparse, collections, csv, json, os, shutil, subprocess
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('--ws', required=True)
ap.add_argument('--cells', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--vols', default='')
ap.add_argument('--context', type=float, default=1, help='目标格上下各带几个格高（Sheldon 12-02 定：各 1 个字）')
ap.add_argument('--guji', default='guji')
ap.add_argument('--max-h', type=int, default=460, help='输出条最大高度（px）')
ap.add_argument('--book-id', required=True, help='书 ID，如 988g3f0wsu')
ap.add_argument('--src-tmp', default='/tmp/ctx_src')
a = ap.parse_args()
os.environ.setdefault('GUJI_WORKSPACE', a.ws)   # ProductStore 按它找产物
env = dict(os.environ)  # 需要 GUJI_DATA_HOME、GUJI_ACTOR 等，按 manager 文档设好
os.makedirs(a.out, exist_ok=True)
rows = list(csv.DictReader(open(a.cells, encoding='utf-8'), delimiter='\t'))
byvol = collections.defaultdict(list)
for r in rows:
    _, v, p, c, s = r['instance_id'].split(':')
    byvol[v].append((int(p), int(c), r['instance_id']))
only = set(filter(None, a.vols.split(',')))


def run(*cmd):
    return subprocess.run(cmd, cwd=a.ws, env=env, capture_output=True, text=True)


for v in sorted(byvol):
    if only and v not in only:
        continue
    src = f'{a.src_tmp}/{v}'
    run(a.guji, 'pipeline', 'products', 'pack', 'fetch', v, '-w', '.')
    run(a.guji, 'source', 'pull', '--book-id', a.book_id, '--vol', str(int(v)), '--to', src, '-w', '.')
    os.makedirs(f'{a.ws}/data_full', exist_ok=True)   # 册 yaml 的 raw_dir 是 data_full/<册>
    ln = f'{a.ws}/data_full/{v}'
    if os.path.islink(ln):
        os.unlink(ln)
    os.symlink(src, ln)
    # 取图走 cv 统一入口 crop_cell_by_key（cv >= 0.10.23；右上原点镜像 x→W−1−x，W 取这张原图自己的宽）
    import cv2
    from open_guji_cv.feedback.cell_image import crop_cell
    shrink = {}
    for p, c, iid in byvol[v]:
        try:
            # 画框一律用 cell_shrink 的 bbox_page（页坐标，右上原点，crop_cell 内部 x→W−1−x 镜像）。
            # bbox_col 是列图内部坐标，只能在列图里用，当页坐标画会整体偏位（2026-12-03 02:115:1:21a／37:150:8:21 教训）。
            # 不用 cells 产物的 quad_page：那是切行的格（可含 a/b 两半），框比字大很多，不代表字块。
            if p not in shrink:
                shrink[p] = json.load(open(f'{a.ws}/products/{v}/cell_shrink/p{p:04d}.json'))['char_index']['columns']
            key = iid[3:] if iid.startswith('v2:') else iid
            chars = [x for col in shrink[p] if col['col'] == c for x in col['chars']]
            ids = [x['id'] for x in chars]
            k = ids.index(key)
            own = chars[k]['bbox_page']
            hh = own[3] - own[1]   # 上下各取 context 个字高以内的同列字，不按下标取（夹注 a/b 两半下标会多取）
            near = [x['bbox_page'] for x in chars if x['id'] != key and x['bbox_page'][3] > own[1] - a.context * hh and x['bbox_page'][1] < own[3] + a.context * hh]
            img = cv2.imread(f'{src}/{p}.png', 0)
            w = own[2] - own[0]   # 左右各补约 1.6 个字宽（假想邻列框），上下取同列前后各 context 个字
            fake = [[own[0] - w * 1.6, own[1], own[2] - w * 1.6, own[3]], [own[0] + w * 1.6, own[1], own[2] + w * 1.6, own[3]]]
            out = crop_cell(img, own, ctx_boxes=near + fake, mark=True)
            if out.shape[0] > a.max_h:
                f = a.max_h / out.shape[0]
                out = cv2.resize(out, (max(1, int(out.shape[1] * f)), a.max_h), interpolation=cv2.INTER_AREA)
            cv2.imwrite(f'{a.out}/{iid.replace(":", "_")}.png', out)
        except Exception as e:
            print('缺', iid, e)
    shutil.rmtree(src, ignore_errors=True)
    print(v, '完成', len(byvol[v]))
