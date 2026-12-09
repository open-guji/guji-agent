import json,sys,time
from pathlib import Path
from guji_manager._cv import EventLog, feedback_root, EventTarget, make_event
from guji_manager.feedback.majority import STEP
from guji_manager.feedback.web_votes import latest_human
from guji_manager.feedback.levels import event_level
apply=len(sys.argv)>1 and sys.argv[1]=='--apply'
BATCH='GM3-tianyao-ai-confirm-20261209'
rows=json.load(open('gate.json'))
adm={}
for l in open('mine.jsonl'):
    p=json.loads(l)['payload']
    if p['admit_ok']: adm[p['cell']]=p
log=EventLog(feedback_root())
held=latest_human(log.iter_all())
gate=log._rev_gate()
evs=[];seq=0
for r in rows:
    if r['cell'] not in adm: continue
    book=r['册']
    if r['cell'] in held: print('SKIP held',r['cell']);continue
    seq+=1
    payload={"v":"confirm","shape":r['ai'],"level":"ai","by":"GM3-AI文意","channel":"llm","u":r['u'],
             "basis":"wenyi_2lu","note":f"天夭按文意：两路独立文意同字且都高把握，AI字＝{'整理本字' if r['ai']==r['ref'] else '机器首选'}"}
    anchor={"u":r['u'],"v":1}
    sr=gate.rev(book)
    if sr is not None: anchor["source_rev"]=sr
    evs.append(make_event(BATCH,seq,"confirm",EventTarget(step=STEP,unit="cell",key=r['cell'],book=book,anchor=anchor),payload,actor="model",ts=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())))
print(len(evs),'events; source_rev sample',evs[0].target.anchor if evs else None)
if apply:
    from guji_manager.u_stamp import stamp_strict
    stamp_strict(evs); print('appended',log.append(evs), log.batch_path(BATCH))
