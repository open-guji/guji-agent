#!/usr/bin/env python3
"""速审页闸门：无金标切分验收过线 → 直接出速审页（再由会话发布）；没过线 → 列坏列交 A/B 重修。

不等人点卡（sheldon 12-09：流程内的事按流程做）。闸线：随机列抽样 Wilson 95% 下界 ≥ --threshold（缺省 0.95）。

    python review_gate.py --good 80 --total 80 --ws <速审工作区> --book 03 --out v03-unadm.html \
        [--bad-cols 66:5,66:7] [--manager <guji_manager 所在目录>]

过线：调 `guji_manager.review_pages.char_review sheet <ws> <book> <out> --unadmitted --per-char 3` 出页，
打印「下一步：publish_files 发布 <out>，把链接回报」；会话照做（artifact 起初只有自己可见，发布可撤）。
没过线：退出码 1，打印坏列清单；会话拿它进 A/B 沙箱查因、修完重验收再跑本脚本。
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys


def wilson_lower(good: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    p = good / total
    d = 1 + z * z / total
    c = p + z * z / (2 * total)
    m = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (c - m) / d


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--good", type=int, required=True, help="抽样列里切对的列数")
    ap.add_argument("--total", type=int, required=True, help="抽样列总数")
    ap.add_argument("--threshold", type=float, default=0.95)
    ap.add_argument("--ws", required=True, help="速审工作区（products/cache 软链到验收用的产物）")
    ap.add_argument("--book", required=True)
    ap.add_argument("--out", required=True, help="速审页 html 路径")
    ap.add_argument("--bad-cols", default="", help="坏列，逗号分隔（页:列），没过线时原样列出")
    ap.add_argument("--ai-prejudge", default="", help="AI 按 1 倍图＋上下文预判的结果文件（json/tsv，含 u 与 level=ai 的判定、拿不准清单）。出页前必须先做（sheldon 12-04）；速审页只放拿不准的格")
    ap.add_argument("--manager", default="", help="另用某份 guji_manager（如旧口径出页的检出），加进 PYTHONPATH 最前")
    a = ap.parse_args()
    lb = wilson_lower(a.good, a.total)
    print(f"验收 {a.good}/{a.total}，Wilson 95% 下界 {lb:.3f}（闸线 {a.threshold}）")
    if lb < a.threshold:
        bad = [c for c in a.bad_cols.split(",") if c]
        print("✗ 没过线，不出页。坏列：" + ("、".join(bad) if bad else "（没给 --bad-cols）"))
        print("下一步：坏列进 A/B 沙箱查因（钉法／书层参数／自己改 cv），修完重跑验收，再跑本脚本。")
        return 1
    if not a.ai_prejudge or not os.path.isfile(a.ai_prejudge):
        print("✗ 没做 AI 预判，不出页：先让 AI 按 1 倍图＋上下文把全部格预判（记 level=ai），把拿不准的格清单存成文件，用 --ai-prejudge 传入；只把拿不准的格给 sheldon（12-04 规矩）。")
        return 2
    print(f"AI 预判文件：{a.ai_prejudge}（出页只应含其中拿不准的格；出页前核格数）")
    env = dict(os.environ)
    if a.manager:
        env["PYTHONPATH"] = a.manager + os.pathsep + env.get("PYTHONPATH", "")
    code = ("from guji_manager.review_pages.char_review import main; "
            f"main(['sheet', {a.ws!r}, {a.book!r}, {a.out!r}, '--unadmitted', '--per-char', '3'])")
    r = subprocess.run([sys.executable, "-c", code], env=env)
    if r.returncode:
        print("✗ 出页失败，见上面的报错")
        return r.returncode
    print(f"✓ 过线，已出页 {a.out}")
    print("下一步：用 publish_files 把它发布成 artifact（private），把链接回报给 sheldon 和总管；不用先问。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
