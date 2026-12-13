"""给放行格写 kind=confirm（level=ai）。通用版：读 gate.json（每行含 vol、cell、u、ai、same），不写死字组。
用法：python3 mkconfirm.py <批次名> <gate.json> [--apply]
前置：guji db pull 过涉及册；GUJI_WORKSPACE、GUJI_ACTOR 已设；ctx-ruling write 已写同批次的 ctx_ruling。
"""
import json, sys, time
from guji_manager._cv import EventLog, feedback_root, EventTarget, make_event
from guji_manager.feedback.majority import STEP
from guji_manager.feedback.web_votes import latest_human

BATCH, GATE = sys.argv[1], sys.argv[2]
apply = '--apply' in sys.argv
rows = [r for r in json.load(open(GATE)) if r.get('same')]
log = EventLog(feedback_root())
held = latest_human(log.iter_all())
gate = log._rev_gate()
evs, seq = [], 0
for r in rows:
    if r['cell'] in held:
        print('SKIP 有人裁', r['cell']); continue
    seq += 1
    payload = {"v": "confirm", "shape": r['ai'], "level": "ai", "by": "QTW-AI文意", "channel": "llm",
               "u": r['u'], "basis": "wenyi_2lu", "note": "按文意：两路独立文意同字且都高把握"}
    anchor = {"u": r['u'], "v": 1}
    sr = gate.rev(r['vol'])
    if sr is not None: anchor["source_rev"] = sr
    evs.append(make_event(BATCH + "-confirm", seq, "confirm",
        EventTarget(step=STEP, unit="cell", key=r['cell'], book=r['vol'], anchor=anchor),
        payload, actor="model", ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
print(len(evs), 'events')
if apply:
    from guji_manager.u_stamp import stamp_strict
    stamp_strict(evs); print('appended', log.append(evs), log.batch_path(BATCH + "-confirm"))
