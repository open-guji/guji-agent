#!/usr/bin/env python3
"""两阶段（机检旗＋抽查）col_exact 下界：旗列全人看，未旗列按比例抽查。
  N 样本列；F 旗列数（全部人看，坏 bad_f）；U＝N−F 未旗列；抽查 n_s 列，坏 bad_s。
  未旗列坏率上界＝Wilson 单侧近似上界 u（95%）；总坏列上界＝bad_f + ceil(U·u)；col_exact 下界＝1−总坏列上界/N。
  用法：python report_strat.py --N 100 --flagged 20 --bad-flagged 2 --spot 40 --bad-spot 0
说明：这是「样本 N 列」内的下界；样本到全册还要再套一层 Wilson（把这里的坏列上界当 k，N 当 n，用 report.py 的 wilson_lower）。
注意：未旗列里的坏列只有靠抽查才看得见；机检召回率不是 100%（cellq_v2+seam_mask 在史記/汉书/殿本/朱楓林集已知坏格上 73%–100%，纯规则 13/77、6/49），所以不能把「没旗」当「对」。"""
import argparse, math, json

def wilson_upper(k, n, z=1.96):
    if n == 0: return 1.0
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (c + r) / d

ap = argparse.ArgumentParser(); ap.add_argument("--N", type=int, required=True); ap.add_argument("--flagged", type=int, required=True)
ap.add_argument("--bad-flagged", type=int, required=True); ap.add_argument("--spot", type=int, required=True); ap.add_argument("--bad-spot", type=int, default=0)
a = ap.parse_args(); U = a.N - a.flagged; u = wilson_upper(a.bad_spot, a.spot)
bad_hi = a.bad_flagged + math.ceil(U * u) if a.spot < U else a.bad_flagged + a.bad_spot
if a.spot >= U: bad_hi = a.bad_flagged + a.bad_spot
print(json.dumps(dict(N=a.N, flagged=a.flagged, unflagged=U, spot=a.spot, unflagged_miss_upper=round(u, 3), bad_upper=bad_hi, col_exact_lower=round(1 - bad_hi / a.N, 4)), ensure_ascii=False))
