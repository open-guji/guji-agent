#!/usr/bin/env python3
"""挑错方法统计（任意一本书）：台账 -> 每方法准确率/相对召回 -> 分层抽样校正的真召回 -> scada TVQ jsonl。
用法：find_stats.py --ledger 台账.tsv --book-id <工作区/书id> --window batch:find-<日期> --out-dir 输出目录 \
        [--overrides overrides.json] [--codes codes.json] [--strata strata.json]
台账列（制表符）：方法 册 格号 u 类(err/ok/unk) 真值级(user/ai2/ai1/none) 用户裁(err/ok/空)
overrides.json：{"方法名前缀": {"checked": n, "err": k} 或 {"no_precision": true}} 覆盖该方法的已核/真错（例：只抽样核的）
codes.json：{"方法名前缀": "M1_REF_DIFF", ...} scada 标签用的方法码；缺省用 M<序号>
strata.json：{"sens":[点,下,上], "fpr":x, "known_by_stratum":{"S1":n,...}, "strata":{"S1":{"pop":N,"n":抽样数,"hits":确认错数}, ...},
              "top_stratum":"S4"}  top_stratum 命中太少时只报上限，不给点值
输出：统计结果.tsv/.json、find_tvq.jsonl（放进 ai-team domain/<线>/metrics/ 即被 scada 读）"""
import csv, sys, math, json, argparse, collections, datetime, os
ap = argparse.ArgumentParser()
for a in ('--ledger', '--book-id', '--window', '--out-dir'): ap.add_argument(a, required=True)
for a in ('--overrides', '--codes', '--strata'): ap.add_argument(a)
ap.add_argument('--src', default='find_stats_tvq@v2')
A = ap.parse_args(); os.makedirs(A.out_dir, exist_ok=True)
ov = json.load(open(A.overrides)) if A.overrides else {}
codes = json.load(open(A.codes)) if A.codes else {}
def wil(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); a = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return (max(0, (c-a)/d), (c+a)/d)
def pref(d, m):
    for k, v in d.items():
        if m.startswith(k): return v
led = list(csv.DictReader(open(A.ledger, encoding='utf-8'), delimiter='\t'))
by = collections.defaultdict(list); cell = collections.defaultdict(set)
for r in led: by[r['方法']].append(r); cell[(r['册'], r['格号'])].add(r['方法'])
rank = {'user': 3, 'ai2': 2, 'ai1': 1, 'none': 0}; final = {}
for r in led:
    k = (r['册'], r['格号']); cur = final.get(k)
    if r['用户裁'] == 'err': final[k] = (9, 'err', 'user'); continue
    if r['用户裁'] == 'ok' and (cur is None or cur[0] < 9): final[k] = (9, 'ok', 'user'); continue
    if r['类'] == 'unk': final.setdefault(k, (0, 'unk', 'none')); continue
    if cur is None or rank[r['真值级']] > cur[0] or (rank[r['真值级']] == cur[0] and r['类'] == 'err'):
        final[k] = (rank[r['真值级']], r['类'], r['真值级'])
errs = [k for k, v in final.items() if v[1] == 'err']; KN = len(errs)
methods = {}; out = []
for i, (m, rs) in enumerate(sorted(by.items()), 1):
    N = len(rs); ev = [r for r in rs if r['类'] != 'unk']; err = [r for r in ev if r['类'] == 'err']
    k, n = len(err), len(ev); o = pref(ov, m) or {}
    if 'checked' in o: n, k = o['checked'], o['err']
    if o.get('no_precision'): n = k = 0
    lo, hi = wil(k, n)
    ue = [r for r in rs if r['用户裁']]; uk = sum(1 for r in ue if r['用户裁'] == 'err')
    ownset = {(r['册'], r['格号']) for r in err}; hitset = {(r['册'], r['格号']) for r in rs if final[(r['册'], r['格号'])][1] == 'err'}
    methods[m] = {'code': pref(codes, m) or f'M{i}', 'flagged': N, 'checked': n, 'err': k,
        'prec_ci': f'{lo:.3f}–{hi:.3f}' if n and lo is not None else '', 'uniq': sum(1 for r in rs if len(cell[(r['册'], r['格号'])]) == 1),
        'uniq_err': sum(1 for r in err if len(cell[(r['册'], r['格号'])]) == 1), 'user_n': len(ue), 'user_err': uk,
        'final_err': sum(1 for r in rs if final[(r['册'], r['格号'])][1] == 'err'),
        'share_known': len(ownset) / KN if KN else 0, 'flag_known': len(hitset), 'flag_known_share': len(hitset) / KN if KN else 0}
summary = {'known_err_dedup': KN, 'tiers': {t: sum(1 for k in errs if final[k][2] == t) for t in ('user', 'ai2', 'ai1')}, 'flagged_dedup': len(final)}
# ---- 分层抽样校正
est = None
if A.strata:
    S = json.load(open(A.strata)); sens = S['sens']; top = S.get('top_stratum'); rows = {}
    tl = tp = th = 0
    for s, v in S['strata'].items():
        lo, hi = wil(v['hits'], v['n'])
        if s == top:
            rows[s] = {'upper': hi / sens[1] * v['pop'], 'hits': v['hits'], 'n': v['n']}; continue
        pt, l, h = v['hits'] / v['n'] / sens[0] * v['pop'], lo / sens[2] * v['pop'], hi / sens[1] * v['pop']
        rows[s] = {'point': pt, 'low': l, 'high': h, 'hits': v['hits'], 'n': v['n']}; tp += pt; tl += l; th += h
    kb = S['known_by_stratum']; kf = sum(v for s, v in kb.items() if s != top)
    up = rows[top]['upper'] if top else 0
    est = {'strata': rows, 'front_missed': [tp, tl, th], 'front_known': kf, 'front_recall': [kf/(kf+tp), kf/(kf+th), kf/(kf+tl)],
           'total_err_range': [KN + tl, KN + th + up], 'all_recall_range': [KN/(KN+th+up), KN/(KN+tl)]}
json.dump({'summary': summary, 'methods': methods, 'estimate': est}, open(f'{A.out_dir}/统计结果.json', 'w'), ensure_ascii=False, indent=1)
hdr = ['方法', '被挑格', '已核格', '核出真错', '准确率', '95%区间', '独有格', '独有真错', '用户真值格', '用户真值真错', '全局终判真错']
with open(f'{A.out_dir}/统计结果.tsv', 'w', encoding='utf-8') as f:
    f.write('\t'.join(hdr) + '\n')
    for m, v in methods.items():
        f.write('\t'.join(map(str, [m, v['flagged'], v['checked'], v['err'], f"{v['err']/v['checked']:.3f}" if v['checked'] else '', v['prec_ci'], v['uniq'], v['uniq_err'], v['user_n'], v['user_err'], v['final_err']])) + '\n')
# ---- TVQ
ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'); P = f'BOOK.{A.book_id}.ALL.FIND.'; L = []
def put(tag, v, n, unit, q='GOOD', **d):
    o = {'ts': ts, 'tag': P + tag, 'value': v, 'n': n, 'window': A.window, 'unit': unit, 'quality': q, 'src': A.src}
    if d: o['detail'] = d
    L.append(o)
for m, v in methods.items():
    c = v['code']; put(c + '_FLAGGED_CELLS', v['flagged'], v['flagged'], 'cells'); put(c + '_CHECKED_CELLS', v['checked'], v['flagged'], 'cells'); put(c + '_ERR_CELLS', v['err'], v['checked'], 'cells')
    if v['checked']: put(c + '_PRECISION_RATE', round(v['err']/v['checked'], 4), v['checked'], 'ratio', 'GOOD' if v['checked'] >= 20 else 'UNCERTAIN', ci95=v['prec_ci'])
    else: put(c + '_PRECISION_RATE', None, 0, 'ratio', 'MISSING', reason='没有判错对照，算不出')
    if v['user_n']: put(c + '_USER_PRECISION_RATE', round(v['user_err']/v['user_n'], 4), v['user_n'], 'ratio', 'GOOD' if v['user_n'] >= 20 else 'UNCERTAIN')
    put(c + '_UNIQUE_ERR_CELLS', v['uniq_err'], v['err'], 'cells')
    put(c + '_SHARE_OF_KNOWN_RATE', round(v['share_known'], 4), KN, 'ratio', 'UNCERTAIN', note='相对召回(自核口径)，分母不是全书真错数')
    put(c + '_FLAGGED_KNOWN_ERR_SHARE_RATE', round(v['flag_known_share'], 4), KN, 'ratio', 'UNCERTAIN', note='相对召回(挑中口径)')
    if est: put(c + '_RECALL_LOW', round(v['err']/est['total_err_range'][1], 4), v['err'], 'ratio', 'UNCERTAIN', note='真召回区间，分母为全书真错区间'); put(c + '_RECALL_HIGH', round(v['err']/est['total_err_range'][0], 4), v['err'], 'ratio', 'UNCERTAIN')
put('ALL_FLAGGED_CELLS_DEDUP', len(final), len(final), 'cells'); put('ALL_KNOWN_ERR_CELLS_DEDUP', KN, len(final), 'cells', **summary['tiers'])
if est:
    for s, r in est['strata'].items():
        if 'point' in r: put(f'SAMPLE_{s}_MISSED_EST', round(r['point']), r['n'], 'cells', 'UNCERTAIN', ci95=[round(r['low']), round(r['high'])], hits=r['hits'])
        else: put(f'SAMPLE_{s}_MISSED_EST_UPPER', round(r['upper']), r['n'], 'cells', 'UNCERTAIN', hits=r['hits'], note='命中太少，只报95%上限')
    put('FRONT_RECALL_RATE', round(est['front_recall'][0], 4), est['front_known'], 'ratio', ci95=[round(x, 4) for x in est['front_recall'][1:]])
    put('ALL_RECALL_RATE', None, None, 'ratio', 'MISSING', reason='最大层命中太少，只给区间')
    put('ALL_RECALL_RATE_LOW', round(est['all_recall_range'][0], 4), KN, 'ratio', 'UNCERTAIN'); put('ALL_RECALL_RATE_HIGH', round(est['all_recall_range'][1], 4), KN, 'ratio', 'UNCERTAIN')
else: put('ALL_RECALL_RATE', None, None, 'ratio', 'MISSING', reason='未做分层抽样')
with open(f'{A.out_dir}/find_tvq.jsonl', 'w', encoding='utf-8') as f:
    for o in L: f.write(json.dumps(o, ensure_ascii=False) + '\n')
print('known', KN, 'flagged', len(final), 'tvq', len(L))
if est: print('front recall', [round(x, 3) for x in est['front_recall']], 'front missed', [round(x) for x in est['front_missed']], 'all recall', [round(x, 3) for x in est['all_recall_range']], 'total', [round(x) for x in est['total_err_range']])
