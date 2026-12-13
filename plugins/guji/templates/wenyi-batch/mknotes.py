"""出 ai_notes tsv（每册一份，放行与不放行都写；纯中文白话，不写 high/mid 等代号）。
用法：python3 mknotes.py <输出目录>  → <输出目录>/notes_<册>.tsv，再逐册 write_notes.py（放行册要加 --release-batch <confirm 批名>）
"""
import json, sys, csv, collections
d = sys.argv[1].rstrip('/') + '/'; G = json.load(open(d + 'gate.json')); cm = {'high': '高', 'mid': '中', 'low': '低'}
by = collections.defaultdict(list)
for g in G:
    a, b = g['a'], g['b']
    if g['same']:
        st, s, det = 'released', f"两次文意都判{a['char']}，把握高：{a['why'][:20]}", f"两次独立文意判断都判「{a['char']}」，把握都高。{a['why']}；已放行。"
    else:
        st = 'pending' if a['char'] == b['char'] else 'unsure'
        why = [t for t, f in (('两读皆通', a['both'] or b['both']), ('把握不够高', a['conf'] != 'high' or b['conf'] != 'high'),
                              ('两次判断不一致', a['char'] != b['char']), ('疑为人名地名', a['isname'] or b['isname'])) if f]
        s = f"倾向{a['char'] if st == 'pending' else '难定'}；未放行：{'、'.join(why)}"[:40]
        det = f"第一次判「{a['char']}」（把握{cm[a['conf']]}），第二次判「{b['char']}」（把握{cm[b['conf']]}）。未放行原因：{'、'.join(why) or '无'}。留网站待审，人审时看上下文。"
    by[g['vol']].append(dict(册=g['vol'], u=g['u'], 格号=g['cell'], AI判=a['char'] if st != 'unsure' else '',
                             置信='high' if g['same'] else ('mid' if st == 'pending' else 'low'), 状态=st, 一句话=s, 详情=det, 检索='', 出处=''))
for v, R in by.items():
    with open(f'{d}notes_{v}.tsv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(R[0]), delimiter='\t'); w.writeheader(); w.writerows(R)
print({v: len(R) for v, R in by.items()})
