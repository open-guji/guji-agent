"""审阅页点选（ArtifactData 读回的 review_ref2/*.json）→ 人裁事件 jsonl（史記 12-03 参校本复核页用）。

用法：python3 votes_to_events.py <读回目录> <page_items.json> <批名> <册yaml目录> <out.jsonl>
- v=wiki／book：confirm，shape=选中的字（level=human、by=sheldon、channel=console）
- v=other 且手填了字：confirm，shape=手填字；v=unclear／没填字的 other：confirm v=skip + retract（放回待审，网站重判）
- 换过图源的册（册 yaml 有 source_rev）要在 anchor 里带 source_rev，否则中心库拒收（页表 rev 闸）
- 只写文件；推库前 guji db push --dry-run --only <文件> 看 voids，推完 db status 看 unpushed 为空。
"""
import json, glob, re, sys
votes_dir, items_f, B, books_dir, out = sys.argv[1:6]
items = {i['id']: i for i in json.load(open(items_f))}
V = [json.load(open(f)) for f in glob.glob(votes_dir + '/*.json')]
rev = {}
def src_rev(v):
    if v not in rev:
        try:
            m = re.search(r'^source_rev:\s*(\d+)', open(f'{books_dir}/{v}.yaml').read(), re.M)
            rev[v] = int(m.group(1)) if m else None
        except Exception:
            rev[v] = None
    return rev[v]
ev = []
for n, d in enumerate(sorted(V, key=lambda d: d['at']), 1):
    it = items[d['id']]; vol = d['id'].split('_')[0]; a = it['cell'].split(' ')[1]
    p, c, s = a.split(':'); slot = int(re.match(r'\d+', s).group())
    ts = d['at'][:19] + 'Z'
    anchor = {'u': d['u']}
    if src_rev(vol): anchor['source_rev'] = src_rev(vol)
    tgt = {'step': 'char_decide', 'unit': 'cell', 'key': f'{vol}:{a}', 'book': vol, 'page': int(p), 'col': int(c), 'slot': slot, 'anchor': anchor}
    base = {'source': 'char_review', 'level': 'human', 'by': 'sheldon', 'channel': 'console',
            'label_origin': f"用户 {ts} 在参校本复核页点选（书文 {d['book']}／维基 {d['wiki']}）"}
    if d['v'] in ('wiki', 'book') or (d['v'] == 'other' and d.get('t')):
        sh = d['wiki'] if d['v'] == 'wiki' else d['book'] if d['v'] == 'book' else d['t']
        pl = {**base, 'v': 'confirm', 'shape': sh, 'note': '参校本二遍对比看图定字'}
    else:
        pl = {**base, 'v': 'skip', 'retract': True, 'pending_reason': 'unknown', 'note': '看不清／别字：放回待审'}
    ev.append({'id': f'evt_{B}_{n:06d}', 'ts': ts, 'batch': B, 'seq': n, 'actor': 'user', 'kind': 'confirm',
               'target': tgt, 'payload': pl, 'source_format': None, 'reviewer': 'sheldon'})
open(out, 'w', encoding='utf-8').write('\n'.join(json.dumps(e, ensure_ascii=False) for e in ev) + '\n')
print(len(ev))
