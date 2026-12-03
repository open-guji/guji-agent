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
ap.add_argument('--single-dir', default='', help='给了就同时出单字图（字框 box=char 外扩 --single-pad px，无红框），文件名同列图条')
ap.add_argument('--single-pad', type=int, default=4)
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
    from open_guji_cv import steps  # noqa: F401
    from open_guji_cv.core.spec import page_key
    from open_guji_cv.feedback.cell_image import char_boxes, crop_cell
    from open_guji_cv.products.kinds.chars import PageChars  # noqa: F401
    from open_guji_cv.products.store import ProductStore
    pcache = {}
    store = ProductStore()
    for p, c, iid in byvol[v]:
        try:
            # 画框一律用字框 box='char'（cell_shrink 的 bbox_page，页坐标右上原点，crop_cell 内部 x→W−1−x 镜像）。
            # crop_cell_by_key 缺省 box='cell' 是 cells 的 quad_page（切行格，可含 a/b 两半，比字大很多），出页一律不用；
            # 这里要左右补假想邻列，所以直接用 cv 的 char_boxes（与 box='char' 同一取框逻辑，cv dev #2573，正式版前用 dev）。
            # bbox_col 是列图内部坐标，只能在列图里用（2026-12-03 02:115:1:21a／37:150:8:21 教训）。
            if p not in pcache:
                pcache[p] = store.read(v, 'cell_shrink', page_key(p), 'char_index')
            own, near = char_boxes(pcache[p], iid[3:] if iid.startswith('v2:') else iid, max(1, int(a.context)))
            hh = own[3] - own[1]   # char_boxes 按读序取邻格，列尾会取到别处的字（37:150:8:21 下邻是 y=103 的字）：只留上下 context 个字高以内的
            near = [b for b in near if b[3] > own[1] - a.context * hh and b[1] < own[3] + a.context * hh]
            img = cv2.imread(f'{src}/{p}.png', 0)
            w = own[2] - own[0]   # 左右各补约 1.6 个字宽（假想邻列框），上下取同列前后各 context 个字
            fake = [[own[0] - w * 1.6, own[1], own[2] - w * 1.6, own[3]], [own[0] + w * 1.6, own[1], own[2] + w * 1.6, own[3]]]
            if a.single_dir:   # Book 12-03：单字图一律用字框（box='char'）外扩约 4px；列图条上画的也是字框（已核贴字）
                os.makedirs(a.single_dir, exist_ok=True)
                cv2.imwrite(f'{a.single_dir}/{iid.replace(":", "_")}.png', crop_cell(img, own, pad=a.single_pad))
            out = crop_cell(img, own, ctx_boxes=near + fake, mark=True)
            if out.shape[0] > a.max_h:
                f = a.max_h / out.shape[0]
                out = cv2.resize(out, (max(1, int(out.shape[1] * f)), a.max_h), interpolation=cv2.INTER_AREA)
            cv2.imwrite(f'{a.out}/{iid.replace(":", "_")}.png', out)
        except Exception as e:
            print('缺', iid, e)
    shutil.rmtree(src, ignore_errors=True)
    print(v, '完成', len(byvol[v]))
