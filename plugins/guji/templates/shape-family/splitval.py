#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""聚类定名后的验收：挑一小份字形差异大的格，量分类器给字错不错（只读 family_flow 的 --work 产物）。

用户 12-07 定：聚类页上的点选就是用户本人人裁，不再另出抽查图问一遍；用「字形差异大的 30 格」验收。两种切法：

  val   每字按嵌入最远点采样挑 30 格（每册至多 2 格，保跨册）作验证集，其余＋组外陪衬训练；
        验证集 p≥p_min 给字 0 错＝验收通过（史記 陰隂、關闗 用法）。判反的低把握格多是整簇定名时的错标，先弃权不进金标。
  k30   每类（含「他」）用 k-center 挑 30 格训练，其余全部做测试（全唐文 候侯俟、刺剌 用法）；测试量大，能看各门槛的给字/错。

    python splitval.py val  <spec.yaml> --work <dir> [--n 30] [--per-vol 2]
    python splitval.py k30  <spec.yaml> --work <dir> [--n 30]

读：gold.json（可无）、gold_cluster.json、emb.npz（可无）、emb_cands.npz、emb_out.npz（组外陪衬，可无）。
写：<work>/splitval-<mode>.json（每格 真/判/把握）与 splitval-<mode>.tsv（错例）。
局限：同簇字形相近，测试成绩偏乐观；少数字（如 剌）测试量小要单独报。
"""
import argparse, collections, json, os
import numpy as np
import yaml
from sklearn.linear_model import LogisticRegression


def load(work):
    gold = json.load(open(f'{work}/gold.json')) if os.path.exists(f'{work}/gold.json') else {}
    gold.update(json.load(open(f'{work}/gold_cluster.json')))
    ids, E = [], []
    for f in ('emb.npz', 'emb_cands.npz'):
        if os.path.exists(f'{work}/{f}'):
            z = np.load(f'{work}/{f}'); ids += [str(i) for i in z['ids']]; E.append(z['E'])
    E = np.concatenate(E); ix = {k: n for n, k in enumerate(ids)}
    zo = np.load(f'{work}/emb_out.npz')['E'] if os.path.exists(f'{work}/emb_out.npz') else np.zeros((0, E.shape[1]))
    return gold, E, ix, zo


def far_points(X, n, vols=None, per_vol=None, seed=0):
    rng = np.random.RandomState(seed); s = [int(rng.randint(len(X)))]
    vc = collections.Counter([vols[s[0]]] if vols else [])
    d = np.linalg.norm(X - X[s[0]], axis=1)
    while len(s) < min(n, len(X)):
        j = None
        for c in np.argsort(-d):
            if int(c) in s: continue
            if vols and per_vol and vc[vols[c]] >= per_vol: continue
            j = int(c); break
        if j is None: break
        s.append(j); vc[vols[j] if vols else 0] += 1; d = np.minimum(d, np.linalg.norm(X - X[j], axis=1))
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['val', 'k30']); ap.add_argument('spec'); ap.add_argument('--work', required=True)
    ap.add_argument('--n', type=int, default=30); ap.add_argument('--per-vol', type=int, default=2); ap.add_argument('--p-min', type=float)
    a = ap.parse_args()
    spec = yaml.safe_load(open(a.spec, encoding='utf-8')); p_min = a.p_min or spec.get('p_min', 0.98)
    gold, E, ix, zo = load(a.work)
    keys = [k for k in gold if k in ix]
    cnt = collections.Counter(gold[k]['char'] for k in keys)
    classes = [c for c in spec['chars'] if c not in spec.get('abstain', []) and cnt.get(c, 0) >= spec.get('min_train', 8)]
    names = classes + ['他']; lab = {k: (gold[k]['char'] if gold[k]['char'] in classes else '他') for k in keys}
    test, train = [], []
    for c in names:
        ks = [k for k in keys if lab[k] == c]
        if not ks: continue
        X = E[[ix[k] for k in ks]]
        if a.mode == 'val':
            if c == '他': train += ks; continue
            sel = far_points(X, a.n, [k.split(':')[0] for k in ks], a.per_vol)
            test += [ks[j] for j in sel]; train += [k for j, k in enumerate(ks) if j not in set(sel)]
        else:
            sel = far_points(X, a.n)
            train += [ks[j] for j in sel]; test += [k for j, k in enumerate(ks) if j not in set(sel)]
    Xt = np.concatenate([E[[ix[k] for k in train]], zo]); yt = [names.index(lab[k]) for k in train] + [len(classes)] * len(zo)
    m = LogisticRegression(C=16, max_iter=3000, class_weight='balanced').fit(Xt, yt)
    P = np.zeros((len(test), len(names))); P[:, m.classes_] = m.predict_proba(E[[ix[k] for k in test]])
    pred = P.argmax(1); conf = P.max(1); y = np.array([names.index(lab[k]) for k in test])
    print(f'{spec["name"]} {a.mode}：训练 {len(train)}（＋陪衬 {len(zo)}），测试 {len(test)}', dict(collections.Counter(lab[k] for k in test)))
    for p in sorted({0.9, p_min, 0.995}):
        g = (conf >= p) & (pred < len(classes)); print(f'  p≥{p}：给字 {int(g.sum())}，错 {int((g & (pred != y)).sum())}')
    for i, c in enumerate(names):
        n = int((y == i).sum())
        if n: print(f'  {c} 召回 {((pred == y) & (y == i)).sum() / n:.3f}（n={n}，册数 {len({k.split(":")[0] for j, k in enumerate(test) if y[j] == i})}）')
    rows = [(k, names[y[j]], names[pred[j]], round(float(conf[j]), 3)) for j, k in enumerate(test)]
    json.dump(rows, open(f'{a.work}/splitval-{a.mode}.json', 'w'), ensure_ascii=False)
    with open(f'{a.work}/splitval-{a.mode}.tsv', 'w') as f:
        f.write('格\t标签\t判\t把握\n')
        for r in rows:
            if r[1] != r[2]: f.write('\t'.join(map(str, r)) + '\n')
    bad = [r for r in rows if r[1] != r[2] and r[2] != '他' and r[3] >= p_min]
    print('验收', '通过' if not bad else f'不过：p≥{p_min} 给错 {len(bad)} 格，见 splitval-{a.mode}.tsv（先看图，多是簇里混进的错标）')


if __name__ == '__main__':
    main()
