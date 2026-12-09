#!/usr/bin/env python3
"""字形库入库（通用；SGW g2 原型）（云端命令单用）：按 选入清单.json 从原页图裁格 → 过滤(格底/格顶被截、异体对) → 写 confirm 事件并 admit。
基于 guji-manager tools/开书/字形快速入库_自动.py 的 cmd_admit；盲读闸证据见同目录 README（150格0确认错）。
用法：g2_admit.py --ws <工作区> --packs <包根(含<册>/cell_shrink)> --cv <cv源码目录> [--dry] [--limit N] [--excl 异体对.txt]
--dry 只裁图+过滤，出统计，不碰库。"""
import argparse,json,collections,datetime,sys
from pathlib import Path
a=argparse.ArgumentParser()
a.add_argument('--ws',required=True);a.add_argument('--packs',required=True);a.add_argument('--sel',default=str(Path(__file__).with_name('选入清单.json')))
a.add_argument('--dry',action='store_true');a.add_argument('--limit',type=int,default=0)
a.add_argument('--batch',default='H-g2-1209')
a.add_argument('--excl',help='异体对字头清单(任意分隔)')
a.add_argument('--img',help='原页图目录模板，缺省 <ws>/data_full/<册>/<页>.png')
o=a.parse_args()
import cv2,numpy as np
from open_guji_cv.feedback.cell_image import crop_cell
from open_guji_cv.utils.binarized import binarize_page
VARIANT=set('囘回爲為燿耀㫄旁')   # 先行排除；完整表待 GM4
if o.excl: VARIANT|={c for c in Path(o.excl).read_text(encoding='utf-8') if not c.isspace() and c!='#'}
sel=json.load(open(o.sel,encoding='utf-8'))
if o.limit: sel=sel[:o.limit]
by=collections.defaultdict(list)
for r in sel: by[(r['vol'],r['page'])].append(r)
st=collections.Counter(); keep=[]
def clipped(g):
    # g: 二值墨(黑字=255)裁格；墨触到格底/格顶边缘行 → 被截
    h=g.shape[0]; k=max(2,int(h*0.03))
    return (g[-k:].mean()>25) or (g[:k].mean()>25)
for (v,p),L in sorted(by.items()):
    f=Path(o.packs)/v/'cell_shrink'/f'p{p:04d}.json'
    img=Path(o.img.format(vol=v,page=p)) if o.img else Path(o.ws)/'data_full'/v/f'{p}.png'
    if not f.exists() or not img.exists(): st['缺包或图']+=len(L); continue
    bx={c['id']:c['bbox_page'] for col in json.load(open(f))['char_index']['columns'] for c in col['chars']}
    im=cv2.imread(str(img)); W=im.shape[1]
    for r in L:
        if r['ch'] in VARIANT: st['异体对排除']+=1; continue
        b=bx.get(r['id'])
        if not b: st['无bbox']+=1; continue
        t=crop_cell(im,b)
        if t.size==0: st['空裁']+=1; continue
        bw=binarize_page(t,edge_margin=0)
        bwi=(bw<128).astype('uint8')*255 if bw.mean()>127 else bw
        if clipped(bwi): st['格边被截']+=1; continue
        if (bwi>0).mean()<0.03: st['墨量不足']+=1; continue
        keep.append((r,bw.copy())); st['保留']+=1
print(json.dumps(dict(st),ensure_ascii=False))
if o.dry: sys.exit(0)
from guji_manager.ops import lib_backfill as LB
from guji_manager._cv import glyph_db_path
batch=o.batch
picks=[(r['ch'],r['id'],cv2.imencode('.png',bw)[1].tobytes(),{'channel':'match_ref','tier':'b','verdict':'same','cov':r['cov']},{'gate':'g2-blind150-0err'}) for r,bw in keep]
rep=LB.admit(picks,batch,dbp=glyph_db_path())
print(json.dumps(rep,ensure_ascii=False,default=str)[:1500])
