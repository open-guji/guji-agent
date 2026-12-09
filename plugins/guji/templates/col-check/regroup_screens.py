#!/usr/bin/env python3
"""把 col_check 页（guji review-pages build col_check 出的 html）改成「每屏 N 列横排」的紧凑版。
用法：regroup_screens.py in.html out.html [N=12] [show_w=100]
原理：页内 const D={...} 的 items[].screen 决定分屏；compact=true＋show_w 让列等宽缩略横排（右→左）。
item.id 不变，所以已点的结果（db 集合 review_colcheck）重发后仍保留。"""
import json,sys
src,dst=sys.argv[1],sys.argv[2]; N=int(sys.argv[3]) if len(sys.argv)>3 else 12; W=int(sys.argv[4]) if len(sys.argv)>4 else 100
s=open(src).read(); a=s.index('const D=')+8
D,end=json.JSONDecoder().raw_decode(s[a:])
for k,it in enumerate(D['items']):
    it.update(screen=k//N,compact=True,show_w=W,mixed=True)   # mixed：列标题带 册·页
D['hint']=f"一屏 {N} 列，从右到左排开（每列标了册·页·列）。蓝框＝正文格，橙框＝夹注格。看格框切得对不对：两个字并进一格、一个字被劈开、框明显歪了，就点那一格标红（再点取消）；看不清的列点「看不出」。整列都对不用点，点「本页没问题，下一页」时没点的列记作全对。这一轮只确认格数对、大致切分对，字与字连在一起处切点准不准、格框带不带框线不算错。每点一下就存后台。"
out=s[:a]+json.dumps(D,ensure_ascii=False,separators=(',',':'))+s[a+end:]
out=out.replace('main{max-width:1100px;','main{max-width:1560px;').replace('max-width:1100px}','max-width:1560px}')
open(dst,'w').write(out); print('屏数',max(i['screen'] for i in D['items'])+1)
