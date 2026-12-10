#!/usr/bin/env python3
"""把盲标比对＋人工裁决汇成每册（每层）一行结论：col_exact 点估计与 Wilson 95% 下界。

输入
  --result  blind_compare.py --out 的 result.json（rows 含 verdict）
  --adjud   {"页:列": "prod_bad"|"prod_ok"}：所有非 agree 的列（cut_diff／count_diff／seg_diff／unsure／skip）叠线 ≥1 倍看图的裁决；
            没裁决的非 agree 列＝未裁决，报告会列出并拒绝给结论（退出码 2）
  --spot    {"页:列": "ok"|"bad"}：从 agree 列里随机抽的复核（建议 ≥10%，至少 10 列）人看结果
  --label   层名（plain／jiazhu），--out 写 json
结论
  bad＝裁决 prod_bad ＋ 复核 bad；N＝本层样本列数。
  lower_wilson：把 agree 列当全对（只扣已确认的坏列）；
  lower_wilson_conservative：再按复核漏检率外推 agree 列里的漏网坏列（spot_bad/spot_n × agree 数，向上取整）。
  门槛（12-02 硬闸）：下界 ≥0.95 才写「col_exact≥0.95」。N=100：0 坏 0.963、1 坏 0.946；N=150：≤2 坏 ≥0.953。
  盲标员未校准（校准列<30，或字数一致率<98%／下界<0.90）时，结论标 uncalibrated，仅作挑难例，不能单独放行。
"""
import argparse, json, math, sys


def wilson_lower(good, n, z=1.96):
    if n == 0:
        return 0.0
    p = good / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--result", required=True); ap.add_argument("--adjud", default=None)
    ap.add_argument("--spot", default=None); ap.add_argument("--label", default="plain")
    ap.add_argument("--calibrated", action="store_true", help="盲标员已按口径校准（≥30 列、字数一致≥98% 且下界≥0.90）")
    ap.add_argument("--out", default=None); a = ap.parse_args()
    rows = json.load(open(a.result, encoding="utf-8"))["rows"]
    adj = json.load(open(a.adjud, encoding="utf-8")) if a.adjud else {}
    spot = json.load(open(a.spot, encoding="utf-8")) if a.spot else {}
    n = len(rows)
    agree = [r["key"] for r in rows if r["verdict"] == "agree"]
    non = [r["key"] for r in rows if r["verdict"] != "agree"]
    pending = [k for k in non if k not in adj]
    bad_adj = sum(1 for k in non if adj.get(k) == "prod_bad")
    spot_n = sum(1 for k in agree if k in spot); spot_bad = sum(1 for k in agree if spot.get(k) == "bad")
    bad = bad_adj + spot_bad
    miss_est = math.ceil(len(agree) * spot_bad / spot_n) if spot_n else None
    res = dict(label=a.label, N=n, agree=len(agree), non_agree=len(non), adjudicated=len(non) - len(pending),
               pending=pending, prod_bad_confirmed=bad_adj, spot_n=spot_n, spot_bad=spot_bad,
               col_exact=round(1 - bad / n, 4) if n else None,
               lower_wilson=round(wilson_lower(n - bad, n), 4),
               lower_wilson_conservative=(round(wilson_lower(n - bad_adj - max(miss_est or 0, spot_bad), n), 4)
                                          if spot_n else None),
               calibrated=a.calibrated)
    res["status"] = ("pending_adjudication" if pending else
                     ("ok" if (a.calibrated and spot_n >= 10 and res["lower_wilson"] >= 0.95 and
                               (res["lower_wilson_conservative"] or 0) >= 0.95) else
                      "uncalibrated_or_below_gate" if not a.calibrated else "below_gate_or_spot_too_small"))
    print(json.dumps(res, ensure_ascii=False))
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(2 if pending else 0)


if __name__ == "__main__":
    main()
