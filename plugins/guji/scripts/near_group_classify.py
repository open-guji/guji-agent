#!/usr/bin/env python3
"""形近字组自动分类：异义（不能归一）／异体（可暂归一）／要训练。

用户 2026-12-14 定的策略：
  1. 用 hanzi 关系库判组里每对字是异义还是异体；
  2. 异义不能真归一也不能暂归一；
  3. 异体族里字形特别像、字数不多的，直接定暂归一，不训练分类器；将来再拆；不回溯，只管现在还待审的。

只读：cv 的 config/near_groups/v2.json、hanzi 仓的核心包（边表）、cv 的字体（渲染算相似度），
不写任何配置。输出 TSV 供人看、定阈值后再落 cv 登记表。

    python near_group_classify.py --cv ~/open-guji-cv --hanzi ~/open-guji/hanzi \
        --pending-dir /tmp/pend --out out.tsv [--max-size 4 --min-sim 0.8]

--pending-dir 里放 /api/pending 按册存的 json（文件名 <书id>-<册>.json），用来数每组现网待审格数；不给就列 v2 全部组。
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path


def render_sim_factory(cv: Path):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    fonts = [cv / "fonts" / "iming" / "I.Ming-8.10.ttf", cv / "fonts" / "jigmo" / "Jigmo.ttf",
             cv / "fonts" / "jigmo" / "Jigmo2.ttf", cv / "fonts" / "jigmo" / "Jigmo3.ttf"]
    fonts = [ImageFont.truetype(str(p), 96) for p in fonts if p.exists()]
    cache: dict[str, "np.ndarray | None"] = {}

    def has(font, ch):
        try:
            return font.getmask(ch).getbbox() is not None and font.getmask("\U0010ffff").getbbox() != font.getmask(ch).getbbox()
        except Exception:
            return False

    def vec(ch):
        if ch in cache:
            return cache[ch]
        for f in fonts:
            if not has(f, ch):
                continue
            im = Image.new("L", (160, 160), 0)
            ImageDraw.Draw(im).text((20, 10), ch, font=f, fill=255)
            bb = im.getbbox()
            if not bb:
                continue
            im = im.crop(bb).resize((56, 56))
            a = np.asarray(im, dtype="float32") / 255.0
            a = a - a.mean()
            n = np.linalg.norm(a)
            cache[ch] = a.ravel() / n if n else None
            return cache[ch]
        cache[ch] = None
        return None

    def sim(a, b):
        va, vb = vec(a), vec(b)
        if va is None or vb is None:
            return None
        return float((va * vb).sum())
    return sim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True)
    ap.add_argument("--hanzi", required=True)
    ap.add_argument("--pending-dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-size", type=int, default=4, help="异体族字数不超过它才考虑暂归一")
    ap.add_argument("--min-sim", type=float, default=0.80, help="族内两两字形相似度（字体渲染相关）的最小值")
    a = ap.parse_args()
    cv, hz = Path(a.cv), Path(a.hanzi)
    sys.path.insert(0, str(hz))
    from guji_hanzi.families import pair_evidence, confirmed

    v2 = json.load(open(cv / "config/near_groups/v2.json", encoding="utf-8"))["groups"]
    wenyi = json.load(open(cv / "config/near_groups/wenyi.json", encoding="utf-8"))["groups"]
    cnt: dict[str, Counter] = defaultdict(Counter)
    if a.pending_dir:
        for f in glob.glob(f"{a.pending_dir}/*.json"):
            d = json.load(open(f, encoding="utf-8"))
            if not d.get("found"):
                continue
            b = "QTW" if Path(f).name.startswith("995") else "汉书"
            for c in d["cells"]:
                if c.get("grp"):
                    cnt[c["grp"]][b] += 1
        gids = sorted(cnt, key=lambda g: -sum(cnt[g].values()))
    else:
        gids = sorted(v2)
    pk = {}
    for line in open(hz / "config/dicts/variants.pairkind.tsv", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        c = line.rstrip("\n").split("\t")
        pk[frozenset((c[0], c[1]))] = c[2]
    pairs = {frozenset(p) for g in gids if g in v2 for p in combinations(v2[g]["chars"], 2)}
    ev = pair_evidence(pairs, hz / "config/hanzi/core/edges.tsv")
    sim = render_sim_factory(cv)

    dirc: Counter = Counter()
    allp = {frozenset(p) for g in gids if g in v2 for p in combinations(v2[g]['chars'], 2)}
    for line in open(hz / 'config/hanzi/core/edges.tsv', encoding='utf-8'):
        c = line.rstrip('\n').split('\t')
        if len(c) > 4 and c[2] == 'variant' and c[3] == '1' and frozenset((c[0], c[1])) in allp:
            dirc[(c[0], c[1])] += 1

    def suggest_canon(comp):
        score = {c: sum(n for (x, y), n in dirc.items() if x == c and y in comp) for c in comp}
        top = sorted(comp, key=lambda c: (-score[c], c))
        return top[0] if score[top[0]] > 0 else ''

    def pair_kind(x, y):
        k = frozenset((x, y))
        e = ev.get(k)
        h = pk.get(k)
        if (e and e.distinct) or h == "C":
            return "异义", "人定/负边不同字"
        if h == "V":
            return "异体", "人定同字"
        if e and confirmed(e.fams):
            return "异体", f"{len(e.fams)}家字典:{'+'.join(e.fams)}"
        if e and e.fams:
            return "弱", f"仅1家:{e.fams[0]}"
        if e and ({"simp", "borrow", "spoof"} & set(e.other)):
            return "异义", "关系:" + "+".join(sorted(set(e.other) & {"simp", "borrow", "spoof"}))
        if e and "variant?" in e.other:
            return "弱", "仅非字典异体边"
        return "异义", "无异体关系（只是形近）"

    rows = []
    for g in gids:
        v = v2.get(g)
        if not v:
            continue
        chars = v["chars"]
        n = sum(cnt[g].values())
        sub = [e for e in wenyi.values() if set(e["chars"]) <= set(chars)]
        wy = g in wenyi or any(set(e["chars"]) == set(chars) for e in sub) or (not v.get("fold") and sub and len(chars) <= 6)
        wy_chars = {c for e in sub for c in e["chars"]}
        if wy:
            rows.append([g, "".join(chars), n, dict(cnt[g]), "文意组", "含已登记混用字组（只按文意判，不归一）", "", ""])
            continue
        if wy_chars:
            chars = [c for c in chars if c not in wy_chars]
        # 并查集：只用「异体」对连族
        par = {c: c for c in chars}

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        kinds = {}
        for x, y in combinations(chars, 2):
            k, why = pair_kind(x, y)
            kinds[(x, y)] = (k, why)
            if k == "异体":
                par[find(x)] = find(y)
        comps = defaultdict(list)
        for c in chars:
            comps[find(c)].append(c)
        multi = [c for c in comps.values() if len(c) >= 2]
        weak = [(x, y, w) for (x, y), (k, w) in kinds.items() if k == "弱"]
        if not multi:
            kind = "异义（不归一）"
            note = "组内没有字典确证的异体对" + (f"；{len(weak)} 对只有1家说异体，保守当异义" if weak else "")
            rows.append([g, "".join(chars), n, dict(cnt[g]), kind, note, "", ""])
            continue
        for comp in multi:
            sims = [sim(x, y) for x, y in combinations(comp, 2)]
            known = [s for s in sims if s is not None]
            msim = min(known) if known else None
            fold = v.get("fold") or {}
            fold_c = [fold[c] for c in comp if c in fold and fold[c] in comp]
            reg_canon = (v.get("canon") if v.get("canon") in comp else "") or (fold_c[0] if fold_c else "")
            sug = reg_canon or suggest_canon(comp)
            fam = ";".join(f"{x}{y}:{pair_kind(x, y)[1]}" for x, y in combinations(comp, 2))
            if reg_canon:
                kind = "已是暂归一（登记表）" if v.get("canon") in comp else "已有归并（fold）"
            elif len(comp) <= a.max_size and msim is not None and msim >= a.min_sim and len(known) == len(sims):
                kind = "异体·暂归一"
            elif len(comp) > a.max_size:
                kind = "异体·族太大要分类"
            else:
                kind = "异体·字形不够像要分类"
            other = [c for c in chars if c not in comp]
            note = f"族{''.join(comp)}（{len(comp)}字）最小相似{msim if msim is None else round(msim,3)}"
            if other:
                note += f"；组内另有异义字 {''.join(other)} 不并"
            rows.append([g, "".join(chars), n, dict(cnt[g]), kind, note, "".join(comp), reg_canon, sug, fam])
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["组", "成员", "现网待审格", "分书", "分类", "说明", "异体族", "登记表已有归一字", "建议归一字", "异体依据"])
        w.writerows(rows)
    print(Counter(r[4] for r in rows))


if __name__ == "__main__":
    main()
