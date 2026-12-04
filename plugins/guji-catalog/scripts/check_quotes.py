#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""引文核对：Work.description.text 里的「…」引文，须能在本条 indexed_by（及 emendated_by、annotated_by）的文字里对上。

用法：python3 check_quotes.py --repo /path/to/book-index --ids-file ids.txt
      python3 check_quotes.py --repo ... --ids d59f9nn0ub5u d59f9nn0ub5w

归一：NFKC → opencc s2t → 去标点。只做繁简与标点归一，不做异体字归并，
所以「爲／為」「録／錄」之類异体字之别会报出来，人看一眼即可放过（报告里写明了对不上的引文）。
没有 opencc 时降级为只去标点（假阳性会多）。
"""
import argparse, glob, json, os, re, unicodedata, sys
sys.stdout.reconfigure(encoding="utf-8")
try:
    from opencc import OpenCC
    _CC = OpenCC("s2t")
except Exception:  # noqa: BLE001
    _CC = None
PUNCT = re.compile(r"[，。、；：？！「」『』《》〈〉（）()\[\]{}<>,.;:?!'\"“”‘’`~—－\-–…‧・\s·　]")
def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    if _CC: s = _CC.convert(s)
    return PUNCT.sub("", s)
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ids", nargs="*", default=[])
    ap.add_argument("--ids-file")
    a = ap.parse_args()
    ids = list(a.ids)
    if a.ids_file: ids += open(a.ids_file, encoding="utf-8").read().split()
    bad = 0
    for wid in ids:
        ps = glob.glob(os.path.join(a.repo, "Work", wid[-3], wid[-2], wid[-1], wid + "-*.json"))
        if not ps: print("找不到", wid); continue
        d = json.load(open(ps[0], encoding="utf-8"))
        blob = norm(" ".join(" ".join(str(v) for v in e.values()) for k in ("indexed_by", "emendated_by", "annotated_by") for e in d.get(k) or []))
        for q in re.findall(r"「([^」]+)」", (d.get("description") or {}).get("text", "")):
            if norm(q) not in blob:
                bad += 1; print(f"{wid}\t{d['title']}\t对不上：{q}")
    print(f"共 {len(ids)} 条，{bad} 处引文对不上（异体字之别可放过）")
if __name__ == "__main__":
    main()
