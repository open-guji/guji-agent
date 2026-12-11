#!/usr/bin/env python3
"""AI 放行一条龙：tsv → 校验 → 写 level=ai 裁定事件 → 自测落定 → 推库 → route → 对账 → 读回。

用法（在书工作区跑，先 eval 令牌、export GUJI_ACTOR）：
  /opt/guji-venv/bin/python ai_release.py --ws <书id> --batch <批名> --in rows.tsv [--by claude-XX] [--apply]

rows.tsv 列（有表头）：册  u  key(册:页:列:格)  字  依据
- 只收：待审条目 open、u 对得上 key 的格号、该 (册,u) 没有人裁事件。
- 事件写法按 guji-agent「AI放行口径与留痕」：kind=confirm、level=ai、channel=llm、by=线名，**不写 payload.source**
  （写 source=llm 会被 manager 当「模型判断」，不扣待审——脉经 12-09 坑）。每条用 manager levels.settles_cell 自测。
- 不加 --apply 只报不写；--apply 写事件 → guji db push --only → guji events route → pending-settle --apply --sync。
"""
import argparse, csv, glob, json, os, subprocess, sys
from datetime import datetime, timezone
from guji_manager.feedback import levels as L

ap = argparse.ArgumentParser()
ap.add_argument('--ws', required=True); ap.add_argument('--batch', required=True)
ap.add_argument('--in', dest='inp', required=True); ap.add_argument('--by', default='claude')
ap.add_argument('--data', default=os.path.expanduser('~/.guji-data/main'))
ap.add_argument('--workspace', default=os.environ.get('GUJI_WORKSPACE', '.'))
ap.add_argument('--apply', action='store_true')
ap.add_argument('--gate', action='append', default=[], metavar='册=gate.json',
                help='文意 release_gate 结果；给了就只收闸判 release/both 的格，闸外的格须在 rows.tsv「口径」列写明凭据（如用户定的字组口径）')
ap.add_argument('--amend', action='store_true', help='改正本线已放行格的字（条目已 resolved、无人裁）')
ap.add_argument('--book-text', help='book-text 仓根；给了就核对码位：本书已用异体码位而本格写另一个的拦下（如 黃/黄）')
a = ap.parse_args()
# 开头先核书层字对（manager ≥ 含 book_pairs 的版本，GM3 12-11）：书配置里的 pure_meaning_pairs／ref_carved_pairs 放行闸都看得见才往下；老 manager 没这条命令时只提示
_r = subprocess.run(['guji', 'check', 'book-pairs', '--config-dir', f'{a.data}/{a.ws}'], capture_output=True, text=True)
print(_r.stdout.strip() or _r.stderr.strip()[-200:])
if _r.returncode == 1: sys.exit('书层字对与放行闸不一致，先补齐（guji check book-pairs）')
gate = {}
for g in a.gate:
    v, f = g.split('=', 1)
    for x in json.load(open(f)): gate[(v.lstrip('0'), x['cell'])] = x.get('v', '')
used = None
if a.book_text:
    import re
    used = {}
    for f in glob.glob(f'{a.book_text}/Book/*/*/*/{a.ws}/default/*.char.json'):
        for c in re.findall(r'"c":\s*"([^"]+)"', open(f).read()): used[c] = used.get(c, 0) + 1
    try:
        from opencc import OpenCC; _t2s = OpenCC('t2s').convert
    except Exception:
        _t2s = None
fb = f'{a.data}/{a.ws}/feedback'
human = set()
for f in glob.glob(f'{fb}/events/*.jsonl'):
    for l in open(f):
        try: e = json.loads(l)
        except Exception: continue
        if L.event_level(e) == 'human':
            t = e.get('target') or {}; human.add((str(t.get('book')).lstrip('0'), (t.get('anchor') or {}).get('u')))
# 书层字对配置守卫（MJ 12-11：cv 书配置 seed_admit.ref_carved_pairs 早已生效、manager 放行闸没对应表，AI 按文意把刻形 𮮲 放成 鼻）：
# 直接读 config/book_defaults.yaml＋books/<册>.yaml 的 ref_carved_pairs（"甲乙>甲,…"），AI 字在对里却不是刻形字 → 拦（口径列写明看图依据可放）。
import re as _re
def _carved(path):
    try: t = open(path, encoding='utf-8').read()
    except OSError: return {}
    m = _re.search(r'^\s*ref_carved_pairs:\s*"([^"]*)"', t, _re.M)
    out = {}
    for it in (m.group(1).split(',') if m else []):
        if '>' in it:
            pair, keep = it.split('>', 1)
            for ch in pair: out[ch] = (set(pair), keep)
    return out
CARVED_BOOK = _carved(f'{a.data}/{a.ws}/config/book_defaults.yaml')
def carved_for(v):
    d = dict(CARVED_BOOK); d.update(_carved(f'{a.data}/{a.ws}/books/{v}.yaml')); return d
items = {}
for f in glob.glob(f'{fb}/lists/pending/{a.ws}/*.items.jsonl'):
    v = os.path.basename(f).split('.')[0].lstrip('0')
    for l in open(f):
        x = json.loads(l)
        if 'u' in x: items[(v, x['u'])] = x
ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); out, bad = [], []
for r in csv.DictReader(open(a.inp), delimiter='\t'):
    v, u, key, ch, why = r['册'].lstrip('0'), int(r['u']), r['key'], r['字'], r['依据']
    it = items.get((v, u))
    if not it or (it['state'] != 'open' and not a.amend): bad.append((key, '条目不开')); continue
    rule = (r.get('口径') or '').strip()
    if gate:
        gv = gate.get((v, key.split(':', 1)[1]))
        if gv is None or not (gv.lower().startswith('release') or gv == 'both'):
            if not rule: bad.append((key, f'release_gate 未放（{(gv or "无闸记录")[:20]}），口径列空')); continue
            why = f'{why}；闸外放行，口径：{rule}'
    if used is not None and used.get(ch, 0) == 0 and _t2s:
        sib = [c for c in used if c != ch and _t2s(c) == _t2s(ch)]
        if sib: bad.append((key, f'本书用码位 {"/".join(sib)}，此格写 {ch}')); continue
    cv_ = carved_for(v)
    if ch in cv_ and ch != cv_[ch][1] and not rule:      # 真刻作另一形的格须在「口径」列写明看图依据才放
        bad.append((key, f'书层 ref_carved_pairs 定 {"".join(sorted(cv_[ch][0]))} 按刻形记「{cv_[ch][1]}」，此格写 {ch}')); continue
    if it['cell'] != key.split(':', 1)[1]: bad.append((key, f"格号变 {it['cell']}")); continue
    if (v, u) in human: bad.append((key, '已有人裁')); continue
    _, p, c, k = key.split(':', 3)
    e = {"actor": "model", "batch": a.batch, "id": f"evt_{a.batch}_{len(out)+1:06d}", "kind": "confirm",
         "payload": {"level": "ai", "channel": "llm", "by": a.by, "model": "claude", "shape": ch, "v": "confirm", "note": why, "why": why},
         "reviewer": None, "seq": len(out)+1, "source_format": None,
         "target": {"anchor": {"u": u}, "book": v, "col": int(c), "key": key, "page": int(p),
                    "slot": int(''.join(d for d in k if d.isdigit())), "step": "seed_admit", "unit": "cell"}, "ts": ts}
    assert L.settles_cell(e), e
    out.append(e)
print(f'可写 {len(out)}，拦下 {len(bad)}'); [print('  ', *b) for b in bad]
if not a.apply or not out: sys.exit(0)
rel = f'feedback/events/{a.batch}.jsonl'
with open(f'{a.data}/{a.ws}/{rel}', 'w') as f:
    for e in out: f.write(json.dumps(e, ensure_ascii=False) + '\n')
for cmd in (['guji', 'db', 'push', '--only', rel], ['guji', 'events', 'route', a.batch],
            ['guji', 'feedback', 'pending-settle', '-w', a.workspace, '--apply', '--sync']):
    print('$', ' '.join(cmd)); rc = subprocess.run(cmd, cwd=a.workspace).returncode
    if rc: sys.exit(f'失败：{" ".join(cmd)}')
