"""R02 ref_gap／R01 ref_lacuna 逐格细分：从各册 main 包算出 pending_reason_kind（待审单上还没有时用）。

做法（QTW 12-14 试跑）：
  1. 取待审条目：guji_manager.pending_stats.load_db(ws, text, vols, False, True) → items.json（只留 ref_gap／ref_lacuna）。
  2. 取各册 main 包的 char_decide、align_ref：`guji products pack fetch <册> -w <书仓> --to <产物根> --steps char_decide,align_ref`
     （整包下载约 30MB，74 册几分钟；要设 GUJI_ACTOR）。
  3. 本脚本：review.reasons.book_cells(产物根, <册>) 取整理本前后文，ref_gap_kind／ref_lacuna_kind 判型。
  路径写死在 /tmp/r，换书／换目录先改。结果：全唐文 R02 458 格里 ref_absent 445、ref_unaligned 13（对位断了的很少，主要是整理本脱字）。
"""
import json,collections,sys
sys.path.insert(0,'/home/user/guji-manager')
from guji_manager.review import reasons as R
o=json.load(open('/tmp/r/items.json'))
byvol=collections.defaultdict(list)
for c in o: byvol[c['vol']].append(c)
rows=[]
for v,cs in sorted(byvol.items()):
    prod=R.book_cells('/tmp/r/prod',v)
    for c in cs:
        k=c['cell']; cell=prod.get(k)
        if cell is None: kind,l,r='NOCELL','',''
        else:
            kind = R.ref_gap_kind(cell) if c['pending_reason']=='ref_gap' else R.ref_lacuna_kind(cell)
            l,r=cell.ref_left[-6:],cell.ref_right[:6]
        rows.append(dict(vol=v,cell=k,u=c['u'],reason=c['pending_reason'],cause=c['pending_reason_cause'],kind=kind,left=l,right=r,ref=(cell.ref if cell else None),ai=(c.get('ai') or {}).get('st')))
json.dump(rows,open('/tmp/r/kinds.json','w'),ensure_ascii=False)
C=collections.Counter
print(C((r['reason'],r['kind']) for r in rows))
print(C((r['kind'],r['cause']) for r in rows if r['reason']=='ref_gap'))
print(C((r['kind'],r['ai']) for r in rows))
