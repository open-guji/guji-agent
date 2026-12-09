#!/usr/bin/env python3
"""从 dataset cut-bench 金标挑校准列（盲标员校准用）。随机页、纯正文单字列、label_origin∈{human,checked}、status=active、n≥5，
每页最多 2 列，固定种子。输出 JSON：书→{vol, book_id, cols:[页:列], 档(checked_level|human)}。
用法：python pick_calib.py --dataset <open-guji-dataset>/char-segmentation/cut-bench [--per-book 8] [--seed 20261209]"""
import argparse, json, random
from pathlib import Path

PLAN = {"shiji": ("42", "988g3f0wsu"), "maijing": ("1", "99k3i35yww"), "qtw": ("053", "995ejelvk0")}

ap = argparse.ArgumentParser(); ap.add_argument("--dataset", required=True)
ap.add_argument("--per-book", type=int, default=8)
ap.add_argument("--jiazhu", action="store_true", help="挑含雙行小注（jiazhu_a/b）的列，供 segments 口径校准"); ap.add_argument("--seed", type=int, default=20261209)
a = ap.parse_args(); base = Path(a.dataset); rng = random.Random(a.seed); out = {}
for b, (vol, bid) in PLAN.items():
    bench = json.loads((base / b / "bench.json").read_text(encoding="utf-8"))
    pages = sorted(bench["splits"]["random"].get(vol.lstrip("0") or "0", bench["splits"]["random"].get(vol, [])))
    pool = []
    for p in pages:
        for v in {vol, vol.zfill(2), vol.zfill(3)}:
            f = base / b / f"{v}-{p:04d}.jsonl"
            if f.exists():
                break
        else:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            if "cells" not in d or d["label_origin"] not in ("human", "checked") or d["status"] != "active" or d["n"] < 5:
                continue
            has_jz = any(c.get("sub") for c in d["cells"])
            if a.jiazhu == has_jz and (has_jz or all(k == "char" for k in d["kinds"])):
                pool.append((p, d["col"], d.get("checked_level") or d["label_origin"]))
    rng.shuffle(pool); pick, used = [], {}
    for p, c, lv in pool:
        if used.get(p, 0) >= 2:
            continue
        used[p] = used.get(p, 0) + 1; pick.append((p, c, lv))
        if len(pick) >= a.per_book:
            break
    pick.sort()
    out[b] = dict(vol=vol, book_id=bid, cols=[f"{p}:{c}" for p, c, _ in pick], level=[lv for *_, lv in pick])
print(json.dumps(out, ensure_ascii=False, indent=1))
