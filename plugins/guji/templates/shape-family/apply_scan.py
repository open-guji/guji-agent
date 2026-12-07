#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分类器扫全书候选格，出「高把握且与现判不同／还没放行」清单，给放行（第二个独立证据）用。只读，不写库。

已出 v0.1 的书不重跑，分类器要作用在**现有格**上：先扫出高把握格，再交 3a 两路文意（GM3），
两路一致且与分类器同字的才按放行闸写 AI 级 confirm；不一致的留网站待审（全唐文 候侯俟、刺剌 12-07：清单 1,720 格→放 1,117）。

    python apply_scan.py <spec.yaml> --work <dir> [--p-min 0.98] [--out hi.tsv]

读 family_flow 的 --work 产物：cands.tsv（格、现判、前3候选、放行、金标）、gold*.json、emb*.npz、emb_out.npz。
用全部标签＋组外陪衬训一个最终模型，给 cands 里每格判字，分四类：
  未放行     放行≠true，分类器给字 → 交文意终审
  与现判不同 已放行但分类器给的字不同 → **会改已出版文字**，不自动动，先看图（12-07 31 格看图全是现判对）
  现判组外   现判是组外字（勅 賴 剝 㓨…）→ 剔除：多半是分类器没见过这类字，补进 outsiders 再训
  同         已放行且同字 → 不用动
输出 tsv：格、现判、放行、分类器字、把握、类别；并打印各类计数。
"""
import argparse, collections, json, os
import numpy as np
import yaml
from sklearn.linear_model import LogisticRegression


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec'); ap.add_argument('--work', required=True); ap.add_argument('--p-min', type=float); ap.add_argument('--out')
    a = ap.parse_args()
    spec = yaml.safe_load(open(a.spec, encoding='utf-8')); w = a.work; p_min = a.p_min or spec.get('p_min', 0.98)
    F = set(spec['chars'])
    gold = json.load(open(f'{w}/gold.json')) if os.path.exists(f'{w}/gold.json') else {}
    if os.path.exists(f'{w}/gold_cluster.json'): gold.update(json.load(open(f'{w}/gold_cluster.json')))
    ids, E = [], []
    for f in ('emb.npz', 'emb_cands.npz'):
        if os.path.exists(f'{w}/{f}'):
            z = np.load(f'{w}/{f}'); ids += [str(i) for i in z['ids']]; E.append(z['E'])
    E = np.concatenate(E); ix = {k: n for n, k in enumerate(ids)}
    cnt = collections.Counter(v['char'] for k, v in gold.items() if k in ix)
    classes = [c for c in spec['chars'] if c not in spec.get('abstain', []) and cnt.get(c, 0) >= spec.get('min_train', 8)]
    names = classes + ['他']
    X = [E[ix[k]] for k in gold if k in ix]; y = [names.index(gold[k]['char']) if gold[k]['char'] in classes else len(classes) for k in gold if k in ix]
    if os.path.exists(f'{w}/emb_out.npz'):
        zo = np.load(f'{w}/emb_out.npz')['E']; X += list(zo); y += [len(classes)] * len(zo)
    m = LogisticRegression(C=16, max_iter=3000, class_weight='balanced').fit(np.array(X), np.array(y))
    rows = [l.split('\t') for l in open(f'{w}/cands.tsv').read().splitlines()[1:]]
    rows = [r for r in rows if r[0] in ix]
    P = np.zeros((len(rows), len(names))); P[:, m.classes_] = m.predict_proba(E[[ix[r[0]] for r in rows]])
    pred = P.argmax(1); conf = P.max(1)
    out, c = [], collections.Counter()
    for r, p, q in zip(rows, pred, conf):
        if p == len(classes) or q < p_min: continue
        ch, cur, rel = names[p], r[1], r[3].lower() == 'true'
        kind = '现判组外' if cur and cur not in F else ('同' if rel and cur == ch else ('与现判不同' if rel else '未放行'))
        c[kind] += 1; out.append((r[0], cur, r[3], ch, f'{q:.4f}', kind))
    o = a.out or f'{w}/apply_scan.tsv'
    with open(o, 'w') as f:
        f.write('格\t现判\t放行\t分类器字\t把握\t类别\n')
        for t in out: f.write('\t'.join(t) + '\n')
    print(f'{spec["name"]}：候选 {len(rows)}，p≥{p_min} 给字 {len(out)}', dict(c), '→', o)
    print('下一步：「未放行」交 3a 两路文意（GM3）；「与现判不同」先看图；「现判组外」补 outsiders 后重训')


if __name__ == '__main__':
    main()
