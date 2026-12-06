#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形近字族「找数据→标注→训练→登记」一条流水（spec 驱动）。用法见 经验/形近字组建库训练流程.md。

    python family_flow.py <阶段> families/<族>.yaml [--work DIR] [选项]

阶段（每步幂等、产物都在 --work 下，下一步只读上一步的文件）：
  gold      找数据：从事件日志取人裁标签（level=human，或 H- 批的旧事件），后写覆盖先写，u 解析成现行格号 → gold.json、gold_report.md
  scan      全书挖候选：产物里放的字或前3候选含本族字的格 → cands.tsv
  cluster   候选聚类出标注页材料 items.json（每类问一次是哪个字）
  crops     裁字块＋嵌入：原图按 cell_shrink 的 bbox_page 裁（x 镜像），normalize_patch，相似度 CNN 嵌入 → cells.npz、emb.npz
  outsiders 组外陪衬：字形库里的非本族字 patch → 嵌入，进 emb_out.npz（不用拉原图）
  cluster   聚类标注页材料：对待标格（现行 5a 判法与 gold 不一致、或未标）kmeans，出 clusters.json＋每类样例图（人点一次一类）
  train     训练：K 类＋他 逻辑回归，按册 5 折留出，出 model.json、heldout.tsv、audit.tsv
  clf       pair_clf 输入：把 gold 展开成 刻例.json＋嵌入.npz，调 cv scripts/build_pair_clf.py（--prev 比档位）
  report    汇总：各类样本数、留出成绩、需要补样本的类、错例清单 → report.md
  emit      把 gold 写成裁定事件（confirm shape，H- 批，目标带 u）→ events.jsonl（缺省不落库）
  register  登记：把 model/pair_clf 拷进数据目录 config/groups/，打印 db push --dry-run 命令（推库另走 db pull＋dry-run＋读回）

规矩：标签只收独立证据（人点名的聚类、人逐格选字）；分类器自己的输出不回收。
"""
import argparse, collections, datetime, glob, json, math, os, re, shutil, subprocess, sys
try:
    import numpy as np
except ImportError:   # 只做 register／检查时不需要 numpy（guji family 包装与测试）
    np = None

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('GUJI_DATA_ROOT', '/root/.guji-data/main')


def load_spec(path):
    import yaml
    s = yaml.safe_load(open(path, encoding='utf-8'))
    s.setdefault('abstain', []); s.setdefault('min_train', 8); s.setdefault('merge', {})
    return s


def paths(a, spec):
    ws = os.path.abspath(a.ws); work = os.path.abspath(a.work or f'{ws}/experiments/family-{spec["name"]}')
    os.makedirs(work, exist_ok=True)
    wsid = a.wsid
    return ws, work, f'{DATA}/{wsid}' if os.path.isdir(f'{DATA}/{wsid}') else f'{DATA}/main/{wsid}'


# ───────────── gold ─────────────
def stage_gold(a, spec):
    ws, work, droot = paths(a, spec)
    chars = set(spec['chars']); lab = {}
    for f in glob.glob(f'{droot}/feedback/events/*.jsonl'):
        b = os.path.basename(f)[:-6]
        if b.endswith('~u'): continue
        for l in open(f, encoding='utf-8'):
            try: e = json.loads(l)
            except Exception: continue
            p = e.get('payload') or {}; t = e.get('target') or {}
            s = p.get('shape')
            if e.get('kind') != 'confirm' or s not in chars or not t.get('key'): continue
            lv = p.get('level'); human = lv == 'human' or (lv is None and b.startswith('H-'))
            if not human: continue
            u = (t.get('anchor') or {}).get('u')
            ident = f"{t['book']}#{u}" if u else t['key']
            ts = e.get('ts') or ''
            if ident not in lab or ts >= lab[ident]['ts']:
                lab[ident] = {'key0': t['key'], 'book': t['book'], 'u': u, 'char': spec['merge'].get(s, s), 'batch': b, 'ts': ts}
    # u → 现行格号
    from guji_manager.cell_ref import cell_of
    gold, lost = {}, []
    for ident, r in lab.items():
        key = r['key0']
        if r['u']:
            try: key = cell_of(r['u'], r['book'], root=f'{droot}/feedback/uid')
            except Exception: key = None
        if not key: lost.append(ident); continue
        gold[key] = {'char': r['char'], 'u': r['u'], 'batch': r['batch']}
    json.dump(gold, open(f'{work}/gold.json', 'w'), ensure_ascii=False, indent=0)
    C = collections.Counter(v['char'] for v in gold.values()); V = collections.Counter(k.split(':')[0] for k in gold)
    with open(f'{work}/gold_report.md', 'w') as f:
        f.write(f'# {spec["name"]} 金标（人裁）\n\n总 {len(gold)} 格，覆盖 {len(V)} 册；u 解不出 {len(lost)} 格\n\n')
        for c in spec['chars']:
            n = C.get(c, 0); tag = '正式类' if n >= spec['min_train'] and c not in spec['abstain'] else '弃权类（样本不足或定为弃权）'
            f.write(f'- {c}: {n} 格 → {tag}\n')
    print(dict(C), 'lost', len(lost))


# ───────────── crops + embed ─────────────
def crop_keys(a, spec, keys, tag):
    """按格号裁字块：原图＋cell_shrink bbox_page（x 镜像）→ normalize_patch → work/<tag>.npz，png 存 work/png。"""
    ws, work, droot = paths(a, spec)
    os.environ['GUJI_WORKSPACE'] = ws
    from guji_manager._cv import load_book, sources as S
    from guji_manager.cli_source import _src, _locate
    from open_guji_cv.clustering.normalize import normalize_patch
    from PIL import Image
    byv = collections.defaultdict(lambda: collections.defaultdict(list))
    for k in keys:
        v, pg = k.split(':')[:2]; byv[v][int(pg)].append(k)
    src = _src(); ids, bits = [], []; os.makedirs(f'{work}/png', exist_ok=True)
    for v, pages in sorted(byv.items()):
        book = load_book(v); bid, vol = _locate(src, S, v)
        table = S.read_table(src, bid, vol, book.source_rev)
        sub = dict(table); sub['pages'] = [p for p in table['pages'] if int(p['page']) in pages]
        S.pull(src, sub, book.raw_path)
        for pg, cells in pages.items():
            fp = f'{ws}/products/{v}/cell_shrink/p{pg:04d}.json'
            if not os.path.exists(fp): print('no shrink', v, pg); continue
            bb = {c['id']: c for col in json.load(open(fp))['char_index']['columns'] for c in col['chars']}
            try: im = np.array(Image.open(book.raw_path(pg)).convert('L'))
            except Exception as e: print('noimg', v, pg, e); continue
            W = im.shape[1]
            for cid in cells:
                c = bb.get(cid)
                if not c: print('no cell', cid); continue
                x0, y0, x1, y1 = [int(round(t)) for t in c['bbox_page']]
                p = im[max(y0, 0):y1, max(W - 1 - x1, 0):W - 1 - x0]
                if p.size == 0: continue
                Image.fromarray(p).save(f"{work}/png/{cid.replace(':', '_')}.png")
                ids.append(cid); bits.append(normalize_patch(p))
            try: book.raw_path(pg).unlink()
            except Exception: pass
        print(v, len(ids), flush=True)
    np.savez_compressed(f'{work}/{tag}.npz', ids=np.array(ids), bits=np.packbits(np.stack(bits).astype(bool), axis=1))
    embed(work, f'{tag}.npz', f'emb_{tag}.npz' if tag != 'cells' else 'emb.npz', a.cv)


def stage_crops(a, spec):
    ws, work, droot = paths(a, spec)
    crop_keys(a, spec, list(json.load(open(f'{work}/gold.json'))), 'cells')


def stage_scan(a, spec):
    """全书挖候选：产物里 seed_admit 放的字、或 glyph_match 前 3 候选含本族字的格（不含已在 gold 的）→ cands.tsv。
    读 products/<册>/（`guji pipeline products pack fetch <册>` 取到的主包）。"""
    ws, work, droot = paths(a, spec)
    F = set(spec['chars']); gold = json.load(open(f'{work}/gold.json')) if os.path.exists(f'{work}/gold.json') else {}
    rows = []
    for vd in sorted(glob.glob(f'{ws}/products/[0-9][0-9][0-9]')):
        v = os.path.basename(vd); sa = {}
        for f in glob.glob(f'{vd}/seed_admit/p*.json'):
            for col in json.load(open(f))['seed_admit']['columns']:
                for c in col['chars']: sa[c['id']] = c
        for f in glob.glob(f'{vd}/glyph_match/p*.json'):
            for col in json.load(open(f))['glyph_match']['columns']:
                for c in col['chars']:
                    cs = c.get('candidates', [])[:3]; cur = (sa.get(c['id']) or {}).get('char') or c.get('char')
                    th = spec.get('cand_score', 0.93)
                    if cur in F or (cs and cs[0][0] in F) or any(x in F and sc >= th for x, sc in cs):
                        rows.append((c['id'], cur or '', ' '.join(f'{x}:{s:.2f}' for x, s in cs), (sa.get(c['id']) or {}).get('admit', ''), gold.get(c['id'], {}).get('char', '')))
    rows.sort()
    with open(f'{work}/cands.tsv', 'w') as f:
        f.write('格\t现判\t前3候选\t放行\t金标\n'); [f.write('\t'.join(map(str, r)) + '\n') for r in rows]
    new = [r for r in rows if not r[4]]
    print('候选', len(rows), '其中无金标', len(new), '→', f'{work}/cands.tsv')


def stage_cluster(a, spec):
    """无金标候选格 → 嵌入 → kmeans(k≈n/12) → 每类 8 典型＋4 离群 → items.json（页型 pair_whitelist，每类自带选项＝本族字＋混杂＋都不是）。
    预选 pre＝最近金标类心的字。再用 `guji review-pages build pair_whitelist --items items.json --book <文本id> --out page.html` 出页。"""
    ws, work, droot = paths(a, spec)
    from sklearn.cluster import KMeans
    gold = json.load(open(f'{work}/gold.json'))
    ec = 'emb_cands.npz'; pre_k = ''
    if a.remix:   # 上一轮标「混杂」或点红剔除的格：小 k 重聚，页上类名前缀 R
        keys = json.load(open(f'{work}/remix.json')); ec = 'emb_cands.npz'; pre_k = 'R'
    else:
        keys = [l.split('\t')[0] for l in open(f'{work}/cands.tsv').read().splitlines()[1:] if l.split('\t')[4] == '']
    if not os.path.exists(f'{work}/{ec}'): crop_keys(a, spec, keys, 'cands')
    z = np.load(f'{work}/{ec}'); ids = [str(i) for i in z['ids']]; E = z['E']
    g = np.load(f'{work}/emb.npz'); gid = [str(i) for i in g['ids']]; GE = g['E']
    cent = {c: GE[[i for i, k in enumerate(gid) if gold[k]['char'] == c]].mean(0) for c in set(v['char'] for v in gold.values())}
    if a.remix:
        keep = [i for i, x in enumerate(ids) if x in set(keys)]; ids = [ids[i] for i in keep]; E = E[keep]
    k = max(2, round(len(ids) / (5 if a.remix else 12))); km = KMeans(k, n_init=10, random_state=0).fit(E)
    max_tiles = int(spec.get('cluster_max_tiles', 48))
    opts = list(spec['chars']) + ['混杂（要拆）', '都不是本族字', '看不清']
    items = []
    for ci in range(k):
        m = np.where(km.labels_ == ci)[0]
        if len(m) == 0: continue
        d = np.linalg.norm(E[m] - km.cluster_centers_[ci], axis=1); o = np.argsort(d)
        pick = list(o[:max_tiles])   # 全列（按离类心由近到远），点一格＝剔除；超过 max_tiles 的尾部是最离群的，也要看，故取头尾
        if len(o) > max_tiles: pick = list(o[:max_tiles - 8]) + list(o[-8:])
        near = max(cent, key=lambda c: float(km.cluster_centers_[ci] @ cent[c]) / (np.linalg.norm(cent[c]) * np.linalg.norm(km.cluster_centers_[ci]) + 1e-9))
        tiles = [[ids[m[j]], f'{work}/png/{ids[m[j]].replace(":", "_")}.png', ('近类心' if n < len(pick) - 8 else '离群') + ' ' + ids[m[j]]] for n, j in enumerate(pick)]
        items.append({'key': f'{pre_k}类{ci + 1:02d}', 'label': f'{pre_k}类{ci + 1:02d}（{len(m)} 格）', 'n': int(len(m)), 'pre': near if near in spec['chars'] else None,
                      'hint': '这一类是哪个字？本类全部格都列出（由近类心到离群）。个别混进别字的格：点一下变红＝剔除；整类都乱就选「混杂」', 'options': opts, 'tiles': tiles})
    json.dump(items, open(f'{work}/items{pre_k}.json', 'w'), ensure_ascii=False)
    json.dump({it['key']: [t[0] for t in it['tiles']] for it in items}, open(f'{work}/clusters_shown{pre_k}.json', 'w'), ensure_ascii=False)
    json.dump({ids[i]: f'{pre_k}类{km.labels_[i] + 1:02d}' for i in range(len(ids))}, open(f'{work}/cl_map{pre_k}.json', 'w'), ensure_ascii=False)
    print('聚类', len(items), '类，候选', len(ids), '→ items.json、cl_map.json')
    print(f'下一步：guji review-pages build pair_whitelist --items {work}/items.json --book {a.text or a.wsid} --out {work}/page.html --per-page 3')


def embed(work, src, dst, cvroot):
    import torch
    from open_guji_cv.clustering import sim_cnn
    z = np.load(f'{work}/{src}'); X = np.unpackbits(z['bits'], axis=1).astype(np.uint8)
    net = sim_cnn.load_net(f'{cvroot}/models/glyph_sim_qtw_v2/model.pt')
    E = sim_cnn.embed(net, X)
    np.savez(f'{work}/{dst}', ids=z['ids'], E=E.astype(np.float32)); print(dst, E.shape)


def stage_outsiders(a, spec):
    ws, work, droot = paths(a, spec)
    import sqlite3, io
    from PIL import Image
    from open_guji_cv.clustering.normalize import normalize_patch
    o = spec.get('outsiders') or {}
    chars = [c for c in o.get('chars', []) if c not in spec['chars']]
    db = sqlite3.connect(f'{ws}/output/glyph.db'); ids, bits = [], []
    vol_of = {}   # source_id → 册号（留出折按册号%5，不用字符串哈希：哈希每个进程不同，留出不可复现，GM4 12-06）
    try:
        for sid, vol in db.execute('select source_id, volume from sources'):
            m = re.search(r'\d+', str(vol or ''))
            if m: vol_of[sid] = int(m.group())
    except Exception as e:
        print('警告：读不到 sources.volume，他类样本折用 crc32(instance_id)%5（可复现，但不是册号%5）:', e)
    for c in chars:
        rows = db.execute("select instance_id,patch_png,source_id from instances where label=? and label_status='human' limit ?", (c, o.get('per_char', 12))).fetchall()
        for iid, png, sid in rows:
            v = vol_of.get(sid)
            ids.append(f'X:v{v}:' + iid + ':' + c if v is not None else 'X:' + iid + ':' + c); bits.append(normalize_patch(np.array(Image.open(io.BytesIO(png)).convert('L'))))
        print(c, len(rows))
    if not ids: print('no outsiders'); return
    np.savez_compressed(f'{work}/cells_out.npz', ids=np.array(ids), bits=np.packbits(np.stack(bits).astype(bool), axis=1))
    embed(work, 'cells_out.npz', 'emb_out.npz', a.cv)


# ───────────── train ─────────────
def _out_fold(i):
    """他类样本的留出折：带来源册号（X:v<册>:…）取 册号%5，与本族格口径一致；没册号的（旧嵌入）返回 -1＝不进任何留出折、全进训练（口径不同会泄漏，CV3 12-06），report 里写明个数。"""
    m = re.match(r'X:v(\d+):', i)
    return int(m.group(1)) % 5 if m else -1


def stage_train(a, spec):
    ws, work, droot = paths(a, spec)
    from sklearn.linear_model import LogisticRegression
    gold = json.load(open(f'{work}/gold.json')); z = np.load(f'{work}/emb.npz'); ids = [str(i) for i in z['ids']]; E = z['E']
    if os.path.exists(f'{work}/gold_cluster.json') and os.path.exists(f'{work}/emb_cands.npz'):
        for k, v in json.load(open(f'{work}/gold_cluster.json')).items(): gold.setdefault(k, v)
        zc = np.load(f'{work}/emb_cands.npz'); ids = ids + [str(i) for i in zc['ids']]; E = np.concatenate([E, zc['E']])
    ix = {i: n for n, i in enumerate(ids)}
    cnt = collections.Counter(v['char'] for k, v in gold.items() if k in ix)
    classes = [c for c in spec['chars'] if cnt.get(c, 0) >= spec['min_train'] and c not in spec['abstain']]
    other = [c for c in spec['chars'] if c not in classes]
    X, y, fold, allid = [], [], [], []
    for k, v in gold.items():
        if k not in ix: continue
        X.append(E[ix[k]]); y.append(classes.index(v['char']) if v['char'] in classes else len(classes)); fold.append(int(k.split(':')[0]) % 5); allid.append(k)
    if os.path.exists(f'{work}/emb_out.npz'):
        zo = np.load(f'{work}/emb_out.npz')
        for i, e in zip(zo['ids'], zo['E']):
            X.append(e); y.append(len(classes)); fold.append(_out_fold(str(i))); allid.append(str(i))
    X = np.array(X); y = np.array(y); fold = np.array(fold); names = classes + ['他']
    C = float(os.environ.get('LR_C', '16')); P = np.zeros((len(y), len(names)))
    for f in range(5):
        tr = fold != f; te = fold == f
        if not te.any(): continue
        m = LogisticRegression(C=C, max_iter=3000, class_weight='balanced').fit(X[tr], y[tr])
        pp = np.zeros((te.sum(), len(names))); pp[:, m.classes_] = m.predict_proba(te and X[te]) if False else m.predict_proba(X[te]); P[te] = pp
    ev = fold >= 0   # 没册号的他类样本不进留出折，也不进留出统计
    pred = P.argmax(1); conf = P.max(1); wrong = (pred != y) & ev
    # 「错」只算把一个正式类判成另一个正式类；把正式类判成「他」＝弃权，不算错
    hard = wrong & (pred != len(classes))
    lo = lambda p: math.log(p / (1 - p + 1e-12))
    worst = conf[hard].max() if hard.any() else 0
    p_floor = float(spec.get('p_min', 0.98))
    p_min = max(p_floor, 1 / (1 + math.exp(-(lo(min(worst, 1 - 1e-6)) + 1)))) if hard.any() else p_floor
    give = (conf >= p_min) & (pred < len(classes)) & ev
    n_out_novol = int(sum(1 for k in allid if k.startswith('X:') and _out_fold(k) < 0))
    held = {'n': int(ev.sum()), 'out_no_vol': n_out_novol, 'classes': names, 'err_hard': int(hard.sum()), 'give': int(give.sum()), 'give_err': int((give & wrong).sum()), 'p_min': round(p_min, 4),
            'per_class': {c: {'n': int(((y == i) & ev).sum()), 'recall': round(float(((pred == y) & (y == i) & ev).sum() / max(1, ((y == i) & ev).sum())), 3), 'give': int(((y == i) & give).sum())} for i, c in enumerate(names)}}
    with open(f'{work}/heldout.tsv', 'w') as f:
        f.write('格\t标签\t留出预测\t把握\n')
        for i, k in enumerate(allid): f.write(f'{k}\t{names[y[i]]}\t{names[pred[i]]}\t{conf[i]:.3f}\n')
    with open(f'{work}/audit.tsv', 'w') as f:
        f.write('格\t标签\t留出预测\t把握\n')
        for i in np.where(wrong)[0]:
            if not allid[i].startswith('X:'): f.write(f'{allid[i]}\t{names[y[i]]}\t{names[pred[i]]}\t{conf[i]:.3f}\n')
    m = LogisticRegression(C=C, max_iter=3000, class_weight='balanced').fit(X, y)
    W = np.zeros((len(names), X.shape[1])); B = np.zeros(len(names))
    for r, c in enumerate(m.classes_): W[c] = m.coef_[r]; B[c] = m.intercept_[r]
    model = {'schema': 'shape_family/1', 'family': spec['name'], 'classes': names, 'abstain_chars': other, 'sim_model': spec['sim_model'], 'norm_stroke': spec.get('norm_stroke'), 'p_min': round(p_min, 4),
             'held': held, 'w': W.round(5).tolist(), 'b': B.round(5).tolist(), 'n_train': {c: int((y == i).sum()) for i, c in enumerate(names)}}
    json.dump(model, open(f'{work}/model.json', 'w'), ensure_ascii=False)
    print(json.dumps(held, ensure_ascii=False, indent=1))


# ───────────── clf (build_pair_clf) ─────────────
def stage_clf(a, spec):
    ws, work, droot = paths(a, spec)
    gold = json.load(open(f'{work}/gold.json')); chars = spec['chars']
    import itertools
    if os.path.exists(f'{work}/gold_cluster.json') and os.path.exists(f'{work}/emb_cands.npz'):   # 并入聚类标签与候选嵌入
        for k, v in json.load(open(f'{work}/gold_cluster.json')).items(): gold.setdefault(k, v)
        z0 = np.load(f'{work}/emb.npz'); z1 = np.load(f'{work}/emb_cands.npz')
        np.savez(f'{work}/emb_all.npz', ids=np.concatenate([z0['ids'], z1['ids']]), E=np.concatenate([z0['E'], z1['E']]))
        emb_file = 'emb_all.npz'
    else: emb_file = 'emb.npz'
    labels = collections.defaultdict(dict)
    for k, v in gold.items():
        for x, y in itertools.combinations(sorted(chars, key=ord), 2):
            if v['char'] in (x, y): labels[x + y][k] = v['char']
    json.dump(labels, open(f'{work}/pair_labels.json', 'w'), ensure_ascii=False)
    prev = f'{droot}/config/groups/pair_clf.json'
    cmd = [sys.executable, f'{a.cv}/scripts/build_pair_clf.py', '--labels', f'{work}/pair_labels.json', '--emb', f'{work}/{emb_file}',
           '--out', f'{work}/pair_clf.new.json', '--context', *spec['pair_clf_context'], '--sim-model', spec['sim_model']]
    if os.path.exists(prev): cmd += ['--prev', prev, '--keep-prev-on-regress']  # 只用本族 gold 重建会让样本更少的对退档，退步的沿用旧版
    print(' '.join(cmd)); subprocess.run(cmd, check=True)


def stage_ingest(a, spec):
    """聚类定名页结果 → 格标签。--picks picks.json（{类: 字|都不是|混杂|看不清}）＋cl_map.json（格→类）＋可选 --outs out.json（点红剔除的格）。
    产出 gold_cluster.json（格→{char,u,batch}，只含选了本族字的类）、remix.json（混杂类的格，下一轮拆开重聚）。
    train 会自动并入 gold_cluster.json；留出审标签：聚类标签与留出预测相反的格进 audit.tsv，先看图再写事件。"""
    ws, work, droot = paths(a, spec)
    picks = json.load(open(a.picks)); cl = json.load(open(f'{work}/cl_map.json')); outs = set(json.load(open(a.outs))) if a.outs else set()
    gc, remix, skipped = {}, [], collections.Counter()
    for k, c in cl.items():
        p = picks.get(c)
        if k in outs: remix.append(k); continue
        if p in spec['chars']: gc[k] = {'char': spec['merge'].get(p, p), 'u': None, 'batch': 'cluster-' + datetime.date.today().strftime('%Y%m%d'), 'cluster': c}
        elif p == '混杂': remix.append(k)
        else: skipped[p] += 1
    json.dump(gc, open(f'{work}/gold_cluster.json', 'w'), ensure_ascii=False); json.dump(remix, open(f'{work}/remix.json', 'w'))
    print('聚类标签', len(gc), dict(collections.Counter(v['char'] for v in gc.values())), '混杂/剔除', len(remix), '非本族/看不清', dict(skipped))


def stage_report(a, spec):
    ws, work, droot = paths(a, spec)
    m = json.load(open(f'{work}/model.json')); h = m['held']
    lines = [f'# {spec["name"]} 字族报告 {datetime.date.today()}\n', f'留出 {h["n"]} 格（含他类；其中 {h.get("out_no_vol", 0)} 个他类样本没来源册号，不进留出折、全进训练），正式类间硬错 {h["err_hard"]}，给字 {h["give"]}（错 {h["give_err"]}），门槛 {h["p_min"]}\n', '| 类 | 格数 | 召回 | 给字 |', '|---|---|---|---|']
    for c, v in h['per_class'].items(): lines.append(f'| {c} | {v["n"]} | {v["recall"]} | {v["give"]} |')
    low = [c for c in spec['chars'] if c not in m['classes'][:-1]]
    if low: lines.append(f'\n弃权类（样本不足，需补样本到 ≥{spec["min_train"]} 才升正式类）：{"、".join(low)}')
    open(f'{work}/report.md', 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines))


def stage_emit(a, spec):
    ws, work, droot = paths(a, spec)
    gold = json.load(open(f'{work}/gold.json'))
    if a.cluster:   # 并入聚类定名页的标签（人在页上点名的类；留出审标签有分歧的格不写，进 hold.json 先看图）
        from guji_manager.cell_ref import cell_ref
        hold = {l.split('\t')[0] for l in open(f'{work}/audit.tsv').read().splitlines()[1:]}
        hl = {}
        for k, v in json.load(open(f'{work}/gold_cluster.json')).items():
            if k in gold: continue
            if k in hold: hl[k] = v; continue
            u = cell_ref(k, root=f'{droot}/feedback/uid'); v = dict(v, u=u if isinstance(u, int) else None); gold[k] = v
        json.dump(hl, open(f'{work}/hold.json', 'w'), ensure_ascii=False); print('留出分歧暂扣', len(hl))
        gold = {k: v for k, v in gold.items() if v.get('batch', '').startswith('cluster')}
    ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    batch = a.batch or f'H-{a.by}-qtw-{spec["name"]}-{datetime.date.today():%Y%m%d}'
    n = 0
    with open(f'{work}/events.jsonl', 'w') as f:
        for k, v in gold.items():
            if not v.get('u'): continue
            n += 1; b, pg, col, sl = k.split(':'); sub = not sl.isdigit()   # 夹注 a/b 格：col/page/slot 写 null（同 AI-qtw-audit 批）
            f.write(json.dumps({'actor': 'user', 'batch': batch, 'id': f'evt_{batch}_{n:06d}', 'kind': 'confirm',
                                'payload': {'by': a.by, 'channel': 'console', 'level': 'human', 'shape': v['char'], 'source': 'family_flow_gold', 'v': 'confirm', 'why': a.why or f'{spec["name"]} 族金标（family_flow gold 重发）'},
                                'reviewer': a.by, 'seq': n, 'source_format': None,
                                'target': {'anchor': {'u': v['u']}, 'book': b, 'col': None if sub else int(col), 'key': k, 'page': None if sub else int(pg), 'slot': None if sub else int(sl), 'step': 'seed_admit', 'unit': 'cell'}, 'ts': ts}, ensure_ascii=False) + '\n')
    print('events', n, '→', f'{work}/events.jsonl（批 {batch}，未落库；已在库的金标不必重发）')


_RANK = {'context': -1, 'borrowed': 0}


def _rank(t):
    return _RANK[t] if t in _RANK else int(t)


def family_keys(chars):
    """本族字两两对的键（与 stage_clf 同序：按码位排好的 a+b）。"""
    cs = sorted(set(chars), key=ord)
    return {a + b for i, a in enumerate(cs) for b in cs[i + 1:]}


def family_regress(new, old, chars):
    """本族键集合内：现行有而新版缺，或新版 tier 比现行低，都算退档。"""
    o, n = old.get('pairs', {}), new.get('pairs', {})
    return sorted(k for k in family_keys(chars) if k in o and (k not in n or _rank(n[k]['tier']) < _rank(o[k]['tier'])))


def merge_pair_clf(new, old, chars, context=()):
    """把新版里本族的 C(n,2) 个键并进现行 pair_clf：其余对、snapshot、别的顶层段保持；context 取现行∪新版∪spec；version＝现行+1。
    pair_clf.new.json 只用本族 gold 建，直接覆盖会丢整本书其余的对（CV3 12-06）。"""
    if not old:
        return new
    out = dict(old)
    pairs = dict(old.get('pairs', {}))
    for k in family_keys(chars):
        if k in new.get('pairs', {}):
            pairs[k] = new['pairs'][k]
    out['pairs'] = pairs
    ctx = set(old.get('context') or []) | set(new.get('context') or []) | set(context or [])
    ctx -= {k for k in family_keys(chars) if str(new.get('pairs', {}).get(k, {}).get('tier')) in '0123'}   # 新版已有数字档的本族对不再算人定归文意
    out['context'] = sorted(ctx)
    out['version'] = int(old.get('version', 0)) + 1
    return out


def stage_register(a, spec):
    ws, work, droot = paths(a, spec)
    dst = f'{droot}/config/groups'
    new_clf = f'{work}/pair_clf.new.json'; old_clf = f'{dst}/pair_clf.json'
    chars = spec['chars']; merged = None
    if os.path.exists(new_clf):
        new = json.load(open(new_clf, encoding='utf-8')); old = json.load(open(old_clf, encoding='utf-8')) if os.path.exists(old_clf) else None
        if old:
            osm, nsm = str(old.get('sim_model') or '').lower(), str(new.get('sim_model') or spec.get('sim_model') or '').lower()
            if osm and nsm and not (osm.startswith(nsm) or nsm.startswith(osm)):
                print(f'✗ 现行 pair_clf 的 sim_model={osm} 与新版 {nsm} 不一致（cv #1852 起不一致拒跑），不登记', file=sys.stderr); sys.exit(2)
            bad = family_regress(new, old, chars)
            if bad and not a.force:
                print('拒绝登记 pair_clf：本族这些对比现行版退档或缺失（样本比现行少，多半是 gold 没带齐旧刻例）:', bad, '——补齐标签后重建，或 --force', file=sys.stderr)
                sys.exit(1)   # 非零退出，不拷任何文件（GM2 12-06：guji family register 靠它判退档）
        merged = merge_pair_clf(new, old, chars, spec.get('pair_clf_context'))
    if getattr(a, 'dry_run', False):
        print('[dry-run] 无退档；会写', old_clf, '（本族', len(family_keys(chars)), '个键并入现行，其余对不动）' + ('；另 family/' + spec['name'] + '.json' if a.with_family else '')); return
    if merged is not None:
        os.makedirs(dst, exist_ok=True)
        open(old_clf, 'w', encoding='utf-8').write(json.dumps(merged, ensure_ascii=False, separators=(',', ':'))); print('merged pair_clf.json（版本', merged.get('version'), '）')
    if a.with_family and os.path.exists(f'{work}/model.json'):
        name = f'family/{spec["name"]}.json'; os.makedirs(os.path.dirname(f'{dst}/{name}'), exist_ok=True); shutil.copy(f'{work}/model.json', f'{dst}/{name}'); print('copied', name)
    print(f'下一步（人手/总览）：cd {ws} && guji db pull --force -w . && guji db push --dry-run -w . --only config/groups/{spec["name"]} ... 确认只增不删后推，推后再 dry-run 读回 0 改动')


STAGES = {'gold': stage_gold, 'ingest': stage_ingest, 'scan': stage_scan, 'cluster': stage_cluster, 'crops': stage_crops, 'outsiders': stage_outsiders, 'train': stage_train, 'clf': stage_clf, 'report': stage_report, 'emit': stage_emit, 'register': stage_register}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stage', choices=list(STAGES)); ap.add_argument('spec')
    ap.add_argument('--ws', default=os.environ.get('GUJI_WORKSPACE', '.')); ap.add_argument('--wsid', default='995ejelvk0'); ap.add_argument('--text', default=None, help='文本 id（与 guji feedback 各命令同义；缺省同 --wsid），用在打印的出页命令里')
    ap.add_argument('--work'); ap.add_argument('--cv', default=os.environ.get('GUJI_CV_ROOT', '/home/user/open-guji-cv'))
    ap.add_argument('--why'); ap.add_argument('--remix', action='store_true'); ap.add_argument('--cluster', action='store_true'); ap.add_argument('--picks'); ap.add_argument('--outs'); ap.add_argument('--force', action='store_true'); ap.add_argument('--dry-run', action='store_true', help='register：只做检查，不写文件'); ap.add_argument('--with-family', action='store_true', help='register 同时登记 K 类模型（cv 还没有读它的口子，缺省不拷）'); ap.add_argument('--by', default='sheldon'); ap.add_argument('--batch')
    a = ap.parse_args(); STAGES[a.stage](a, load_spec(a.spec))
