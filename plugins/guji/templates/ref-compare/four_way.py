#!/usr/bin/env python3
"""四方对照：书文／管线参照本／独立第二参照本／字形库首位，挑出疑似错字。

用法（各书收尾 4d，换包或大批改字之后也要重跑）：
  python3 four_way.py --text <book-text 的 default 目录> \
      --ref-a '<管线参照本 *.md>' --ref-b '<独立参照本 *.md>' \
      --glyph '<包目录>/{vol}/glyph_match/p*.json' --out 目录

产出（TSV）：
  疑错.tsv       字形首位＝独立参照本，且都≠书文。先看这份
  两边同错.tsv   书文＝参照本＝首位，但独立参照本不同、首位与第二名分差小（形近字，交文意）
  列末少笔.tsv   每列最末一格，书文比独立参照本少一笔（十/士、一/二、木/本……）
  摘要.json      覆盖率、两份参照本相同率（接近 1 说明同源，只能算一票）
装了 open_guji_cv 就按它的异体表去掉同字异体；没装会提示，要自己再过 varfilter.py。
只读，不改任何数据。候选不是结论：还要盲看图＋文意，再由人点定。
依赖 opencc-python-reimplemented。
"""
import argparse, bisect, collections, csv, difflib, functools, glob, json, os, re
from multiprocessing import Pool
import opencc

HAN = re.compile(r'[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff\ue000-\uf8ff□■〓]')
BLANK = set('□■〓')
CC = opencc.OpenCC('t2s')
# 折叠只为对位和比较，不写回；各书可在这里补自己的俗写
EXTRA = dict(zip('巻𡚁𠮓㸃葢𩔖竒埀𣭣畧旣衆靣岀觧蘓厯凢㝎峯冨髙', '卷弊变点盖类奇垂收略既众面出解苏历凡定峰富高'))
SHORT = {'十士', '十土', '一二', '一三', '二三', '卜上', '卜下', '丁工', '日旦', '木本', '大立', '士主', '千壬'}
N = 8


def fold(s):
    r = CC.convert(s)
    if len(r) != len(s):
        r = ''.join((CC.convert(c) or c)[0] for c in s)
    return ''.join(EXTRA.get(c, c) for c in r)


def load_ref(pattern):
    out = []
    for f in sorted(glob.glob(pattern)):
        t = open(f, encoding='utf8').read()
        if t.startswith('---'):
            t = t.split('---', 2)[-1]
        out += HAN.findall(re.sub(r'\{\{[^{}]*\}\}|&\w+;', '', t))
    if not out:
        raise SystemExit(f'参照本没读到字：{pattern}')
    return ''.join(out)


def index(f):
    d = {}
    for i in range(len(f) - N + 1):
        g = f[i:i + N]
        d[g] = -1 if g in d else i
    return d


def align(f, r, idx):
    """8 字唯一锚＋最长递增链＋difflib 填缝。返回每个书文字对应的参照本下标。"""
    A = [(i, idx[f[i:i + N]]) for i in range(len(f) - N + 1) if idx.get(f[i:i + N], -1) >= 0]
    tails, tb, prev = [], [], [-1] * len(A)
    for n, (_, j) in enumerate(A):
        p = bisect.bisect_left(tails, j)
        if p == len(tails):
            tails.append(j); tb.append(n)
        else:
            tails[p] = j; tb[p] = n
        prev[n] = tb[p - 1] if p else -1
    m, n = [None] * len(f), tb[-1] if tb else -1
    while n >= 0:
        i, j = A[n]
        for t in range(N):
            m[i + t] = j + t
        n = prev[n]
    i = 0
    while i < len(m):
        if m[i] is not None:
            i += 1
            continue
        e = i
        while e < len(m) and m[e] is None:
            e += 1
        if 0 < i and e < len(m):
            a, b = m[i - 1] + 1, m[e]
            if 0 <= b - a <= 3 * (e - i) + 60 and e - i < 4000:
                if b - a == e - i:
                    for t in range(e - i):
                        m[i + t] = a + t
                else:
                    sm = difflib.SequenceMatcher(None, f[i:e], r[a:b], autojunk=False)
                    for tag, x1, x2, y1, y2 in sm.get_opcodes():
                        if tag == 'equal' or (tag == 'replace' and x2 - x1 == y2 - y1):
                            for t in range(x2 - x1):
                                m[i + x1 + t] = a + y1 + t
        i = e
    return m


def glyph_top(pattern):
    """页内格号 -> [(字, 分)…]。"""
    out = {}
    for f in glob.glob(pattern):
        for c in json.load(open(f, encoding='utf8'))['glyph_match'].get('columns') or []:
            for x in c.get('chars') or []:
                # 候选有两种写法：{char, cov} 或 [字, 分]
                out[x['id'].split(':', 1)[1]] = [
                    (k['char'], k.get('cov') or 0) if isinstance(k, dict) else (k[0], k[1] or 0)
                    for k in (x.get('candidates') or [])[:3]]
    return out


def init(args):
    global ARGS, REFS
    ARGS, REFS = args, []
    for p in (args.ref_a, args.ref_b):
        s = load_ref(p)
        f = fold(s)
        REFS.append((s, f, index(f)))


def one(path):
    vol = os.path.basename(path).split('.')[0]
    cells = [(x['u'], x['a'], x['c'] or '□', i == len(c['cells']) - 1)
             for p in json.load(open(path, encoding='utf8'))['pages']
             for c in p['columns'] for i, x in enumerate(c['cells'])]
    f = fold(''.join(x[2][0] for x in cells))
    ref = [[None if q is None else s[q] for q in align(f, rf, idx)] for s, rf, idx in REFS]
    G = glyph_top(ARGS.glyph.format(vol=vol))
    st = collections.Counter(cells=len(cells))
    bad, both, tail = [], [], []
    for n, (u, a, o, last) in enumerate(cells):
        ra, rb, g = ref[0][n], ref[1][n], G.get(a)
        st['ref_a'] += ra is not None
        st['ref_b'] += rb is not None
        if ra and rb:
            st['both'] += 1
            st['a==b'] += ra == rb
        if not rb or rb in BLANK:
            continue
        ctx = ''.join(x[2] for x in cells[max(0, n - 8):n]) + '【' + o + '】' + ''.join(x[2] for x in cells[n + 1:n + 9])
        row = [vol, a, u, o, g[0][0] if g else '', ra or '', rb, f'{g[0][1]:.4f}' if g else '', ctx]
        if last and o + rb in SHORT:
            tail.append(row)
        if not g or not g[0][0]:
            continue
        fo, fg, fb = f[n], fold(g[0][0]), fold(rb)
        if fg == fb != fo:
            bad.append(row)
        elif fg == fo != fb and ra and fold(ra) == fo and len(g) > 1 and g[1][0] and fold(g[1][0]) == fb \
                and g[0][1] - g[1][1] < ARGS.gap:
            both.append(row)
    return st, bad, both, tail


def variant_test():
    """两字是否同字异体（直接登记，或有共同的异体）。"""
    try:
        from open_guji_cv.variants import variant_edge, variants_of
    except ImportError:
        return None

    @functools.lru_cache(None)
    def near(a):
        return {x for x, _ in variants_of(a) if variant_edge(a, x).is_variant}

    @functools.lru_cache(None)
    def same(a, b):
        return variant_edge(a, b).is_variant or b in near(a) or a in near(b) or bool(near(a) & near(b))
    return same


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--text', required=True)
    ap.add_argument('--ref-a', required=True)
    ap.add_argument('--ref-b', required=True)
    ap.add_argument('--glyph', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--gap', type=float, default=0.015, help='首位与第二名分差小于它才进「两边同错」')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.text, '*.char.json')))
    if not files:
        raise SystemExit(f'没有 *.char.json：{a.text}')
    st, L = collections.Counter(), ([], [], [])
    with Pool(a.jobs, init, (a,)) as p:
        for s, *r in p.imap(one, files):
            st.update(s)
            for x, y in zip(L, r):
                x.extend(y)
    same = variant_test()
    if same is None:
        print('没装 open_guji_cv：没有去异体，请再过 varfilter.py')
    else:
        L = tuple([r for r in x if not same(r[3][0], r[6][0])] for x in L)
    for x in L:  # 字对少见的排前面：成片出现的多半是版本习惯
        c = collections.Counter((r[3], r[6]) for r in x)
        for r in x:
            r.append(c[r[3], r[6]])
        x.sort(key=lambda r: r[-1])
    os.makedirs(a.out, exist_ok=True)
    H = ['册', '格号', 'u', '书文', '字形首位', '管线参照本', '独立参照本', '首位分', '上下文', '字对次数']
    for n, x in zip(('疑错', '两边同错', '列末少笔'), L):
        with open(os.path.join(a.out, n + '.tsv'), 'w', encoding='utf8', newline='') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(H)
            w.writerows(x)
        st[n] = len(x)
    s = dict(st, 参照本相同率=round(st['a==b'] / max(1, st['both']), 4))
    json.dump(s, open(os.path.join(a.out, '摘要.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print(json.dumps(s, ensure_ascii=False))


if __name__ == '__main__':
    main()
