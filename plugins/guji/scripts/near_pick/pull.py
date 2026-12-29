"""第 1 步：拉各书开着的待审单（pending_live state=open）、单上的备注、裁定事件，存 d2/pd_、nt_、ev_<书>.json。

    python pull.py [书 id ...]      # 不给就拉全部 11 部
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from common import BOOKS, D2, scada
B = scada()
W = sys.argv[1:] or list(BOOKS)

def pend(w):
    r = B.paged("select item_id,vol,cell,at,reason,recheck,json_extract(raw,'$.u') u,json_extract(raw,'$.doc.ref') ref,"
                "json_extract(raw,'$.doc.cands.list[0].c') c1,json_extract(raw,'$.doc.cands.list[1].c') c2,json_extract(raw,'$.doc.cands.list[2].c') c3,"
                "json_extract(raw,'$.doc.pending_reason') why,json_extract(raw,'$.doc.grp') grp,json_extract(raw,'$.doc.ai.c') aic,json_extract(raw,'$.doc.ai.st') aist "
                "from pending_live where book=? and state='open' and item_id>? order by item_id limit 5000", [w], "item_id")
    json.dump(r, open(D2 / f"pd_{w}.json", "w"), ensure_ascii=False)
    n = B.paged("select item_id,substr(json_extract(raw,'$.doc.note'),1,60) note,json_extract(raw,'$.doc.cands.list[0].src.c') s1,"
                "json_extract(raw,'$.doc.cands.list[1].src.c') s2,json_extract(raw,'$.doc.refc') refc "
                "from pending_live where book=? and state='open' and item_id>? order by item_id limit 5000", [w], "item_id")
    json.dump({x["item_id"]: x for x in n}, open(D2 / f"nt_{w}.json", "w"), ensure_ascii=False)
    return w, len(r)

def ev(w):
    rows = []
    for lv in ("human", "ai"):
        rows += [dict(x, level=lv) for x in B.paged(
            "select id,book,u,kind,value,submitted_by,source,batch,ts,json_extract(extra,'$.reading') reading "
            "from text_decision where ws=? and level=? and id>? order by id limit 5000", [w, lv], "id")]
    json.dump(rows, open(D2 / f"ev_{w}.json", "w"), ensure_ascii=False)
    return w, len(rows)

if __name__ == "__main__":
    with ThreadPoolExecutor(6) as ex:
        tot = 0
        for w, n in ex.map(pend, W): print(BOOKS[w], "待审", n); tot += n
        for w, n in ex.map(ev, W): print(BOOKS[w], "裁定", n)
    print("待审合计", tot)
