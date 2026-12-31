#!/usr/bin/env python3
"""形近字组待审格 → 三路文意多数票 → 放行事件：流水线的取数、出材料、汇总三段（只读现网接口，不写库）。

背景见 knowledge/形近字组/总览.md。判字本身（三路盲判）由三个独立子会话做，写入器是 manager 的
`python -m guji_manager.feedback.majority`。
注（2026-12-30 起，2e 迁至 3d）：未出 v0.1 新册请直接使用 manager 内置命令 `guji text near-wenyi scan --from-pack <产物根>`
与 `prep --staging <暂存目录> --pre-launch`（不查 D1 待审单）；本脚本保留给已上线老册按现网接口使用：

  scan  <书id> --vols 1-120 --vol-width 3 --cv <cv 仓> --out <目录>
        取 Worker /v1/web/pending-doc（要 GUJI_DATA_TOKEN_READ，12-24 起不再打网站 /api/pending），把「该走文意」的格挑出来写 <目录>/cells.json 并打印分类统计。
        两类格：①页面带 grp（待审原因 group_*）；②**不带 grp 但库首位与整理本字（或库第二位）同在 v2 登记表一个异义组里**
        （待审原因是 near_form_guard／ref_ocr_diff／lib_sparse_dissent／variant_pair…，看板统计不到，必须反查）。
        异体型（type=variant）的组不挑——它们走归一字事件或留待审；切分类、缺字、符号、乱码等原因也不挑。
  prep  --dir <目录> --book-text <书的 book-text 目录> --ws <书 id> [--products <产物根>] [--skip-groups wm]
        每组一个子目录 run/<组>/，调 `guji text wenyi-batch prep` 出 blindA／blindB，再自己出 blindC（乱序）与 mapC.json。
        book-text 目录要先含这些册的 <册>.char.json（稀疏克隆，见 skill guji-step3a-judge 的 references/wenyi-batch.md）。
  agg   --dir <目录> --models <A 路模型>,<B 路模型>,<C 路模型>
        读各组 outA／outB／outC（子会话写的），C 路映回原编号，写 majority_in.jsonl（直接喂 manager 写入器）并打印统计。
        三路至少两个不同模型。人名地名、两读都通、含中低把握、三路不同字的格也写进去：写入器不放，只记备注。

中间的三路盲判：每路一个子会话，只读自己那份 blind*.txt、写同目录 out*.json，不读别路的输出（互相独立）。
最后：
  GUJI_WORKSPACE=<书工作区> GUJI_ACTOR=<署名> python -m guji_manager.feedback.majority <目录>/majority_in.jsonl \\
      --groups <授权组> --batch R-<书>-<主题>-<月日> [--ws <书 id> --products <产物根> --apply]       # 缺省干跑；缺省按放行写（--low-conf 才写旧低置信档）
  guji db sync -w <工作区> --only feedback/events/<批>.jsonl feedback/notes/<册>.jsonl …
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import json
import os
import random
import subprocess
import sys
from pathlib import Path

API = "https://data.open-guji.com/v1/web/pending-doc?book={book}&vol={vol}"
#: 这些待审原因不是形近字问题（切分、缺字、符号、乱码、复查），不挑
SKIP_REASONS = ("seg_", "symbol_cell", "garble_gate", "manual_cells_remapped", "recheck", "ref_lacuna", "lib_missing",
                "occluded_no_ref", "variant_tie", "iron_near_pair")


def _vols(spec: str, width: int) -> list[str]:
    out: list[str] = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        out += [str(i).zfill(width) for i in range(int(a), int(b or a) + 1)]
    return out


def _fetch(book: str, vol: str):
    for _ in range(3):
        r = subprocess.run(["curl", "-s", "--max-time", "120", "-A", "guji-agent-majority_pipeline", "-H", "Authorization: Bearer " + os.environ["GUJI_DATA_TOKEN_READ"],
                            "-H", "x-guji-src: " + os.environ.get("GUJI_ACTOR", "GM4") + "/majority_pipeline", API.format(book=book, vol=vol)], capture_output=True, text=True)
        try:
            return vol, json.loads(r.stdout)
        except Exception:
            continue
    return vol, None


def _lib_top(c: dict) -> list[str]:
    return [x["c"] if isinstance(x, dict) else x[0] for x in (c.get("lib_top") or [])]


def cmd_scan(a):
    v2 = json.load(open(Path(a.cv) / "config/near_groups/v2.json", encoding="utf-8"))["groups"]
    in_group = collections.defaultdict(set)
    for g, d in v2.items():
        for ch in d["chars"]:
            in_group[ch].add(g)
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    vols = _vols(a.vols, a.vol_width)
    cells, stat, failed = [], collections.Counter(), []
    with cf.ThreadPoolExecutor(12) as ex:
        for vol, d in ex.map(lambda v: _fetch(a.book, v), vols):
            if d is None:
                failed.append(vol)
                continue
            for c in d.get("cells", []):                  # found:false 的册没有 cells
                stat["待审总数"] += 1
                if c.get("u") is None:                    # 没盖 u 的格（册没做 uid advance／anchor-fill）写不了事件，先跳过并点名
                    stat[f"无 u（跳过，册 {vol}）"] += 1
                    continue
                r = c.get("pending_reason") or "?"
                g = c.get("grp")
                g = g.get("id") if isinstance(g, dict) else g
                lt = _lib_top(c)
                rec = {"vol": vol, "cell": f"{vol}:{c['cell']}", "u": c["u"], "machine": lt[0] if lt else "", "ref": c.get("refc") or "",
                       "cur": "", "reason": r, "ai": "", "lt": lt}
                # 真实卡片：网站把 variant_tie 归进 variant_pair、iron_near_pair 归进 near_form_guard，原码不在 pending_reason 里；
                # 靠卡片上的 variant_tie／iron_near_pair 键（evidence 标记）识别，命中不送判（near_form_guard 整类不拦）
                _ev = c.get("evidence") if isinstance(c.get("evidence"), dict) else {}
                _flag = next((k for k in ("variant_tie", "iron_near_pair") if c.get(k) or _ev.get(k) or r.startswith(k)), "")
                if _flag:
                    stat[f"带{_flag}标记（硬拦，不送判）"] += 1
                    continue
                if g:
                    if r.startswith(SKIP_REASONS):
                        stat[f"带组但原因是{r}（不挑）"] += 1
                        continue
                    if v2.get(g, {}).get("type") == "variant":
                        stat["带组·异体型（不挑，走归一字或留审）"] += 1
                        continue
                    cells.append({**rec, "group": g, "src": "grp"})
                    stat["带组·异义型"] += 1
                    continue
                if r.startswith(SKIP_REASONS) or not lt:
                    continue
                other = [rec["ref"]] if rec["ref"] and rec["ref"] != lt[0] else lt[1:2]
                hit = None
                for b in other:
                    hs = sorted(x for x in in_group[lt[0]] & in_group[b] if v2[x]["type"] == "near")
                    if hs:
                        hit = (hs[0], lt[0] + b)
                        break
                if hit:
                    cells.append({**rec, "group": hit[0], "pair": hit[1], "src": "反查"})
                    stat["不带组·反查命中异义字对"] += 1
                else:
                    any_variant = any(v2[x]["type"] == "variant" for b in other for x in in_group[lt[0]] & in_group[b])
                    if any_variant:
                        stat["不带组·命中异体对（只登记不处理）"] += 1
    (out_dir / "cells.json").write_text(json.dumps(cells, ensure_ascii=False), encoding="utf-8")
    print(f"册 {len(vols)}（取失败 {len(failed)} {failed[:5]}）")
    for k, v in stat.items():
        print(f"  {k}：{v}")
    print(f"→ {out_dir}/cells.json：{len(cells)} 格，按组 {collections.Counter(x['group'] for x in cells).most_common(12)}")


def cmd_prep(a):
    d = Path(a.dir)
    cells = json.load(open(d / "cells.json", encoding="utf-8"))
    v2 = json.load(open(Path(a.cv) / "config/near_groups/v2.json", encoding="utf-8"))["groups"] if a.cv else {}
    skip = set(a.skip_groups.split(",")) if a.skip_groups else set()
    by = collections.defaultdict(list)
    for x in cells:
        if x["group"] not in skip:
            by[x["group"]].append(x)
    cand = {}
    for g, lst in by.items():
        chars = v2.get(g, {}).get("chars", [])
        s: list[str] = []
        for x in lst:
            for ch in (x.get("pair") or "") or x["lt"][:4] + [x["ref"]]:
                if ch and ch not in s and (not chars or ch in chars):
                    s.append(ch)
        cand[g] = "".join(s)
        sub = g.replace(":", "_")
        (d / "run" / sub).mkdir(parents=True, exist_ok=True)
        # 候选一格一份，只给本格自己的字对（GM3 12-22：全唐文 093 祇祗放揚——整组并集当候选，投票者可越出本格字对）
        def _own(x):
            own: list[str] = []
            for ch in (x.get("pair") or "") or x["lt"][:4] + [x["ref"]]:
                if ch and ch not in own and (not chars or ch in chars):
                    own.append(ch)
            return "".join(own[:3])
        rows = [{k: v for k, v in x.items() if k not in ("lt", "pair", "src", "group")} | {"cand": _own(x)} for x in lst]
        rows = [r for r in rows if len(r["cand"]) >= 2]
        (d / f"cells_{sub}.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        if not rows:                                            # 本组没有一格凑得出两个候选字：不判，留待审
            print(f"  跳过 {g}：没有候选够两个字的格（{len(lst)} 格留待审）")
            cand.pop(g, None)
            continue
        cmd = ["guji", "text", "wenyi-batch", "prep", str(d / "run" / sub), "--cells", str(d / f"cells_{sub}.json"),
               "--book-text", a.book_text, "--cand", "", "--ws", a.ws]
        if a.products:
            cmd += ["--products", a.products]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not (d / "run" / sub / "blindA.txt").exists():      # 出题失败就停，不当「没材料」跳过（12-29：漏带 --ws 时每组都失败，却只印「跳过」）
            sys.exit(f"✗ {g} 组出题失败，停下：\n{(r.stderr or r.stdout).strip()[-1500:]}")
        print(g, cand[g], (r.stdout.strip().splitlines() or [""])[-1][:50])
        L = (d / "run" / sub / "blindA.txt").read_text(encoding="utf-8").split("\n")
        head = [x for x in L if not x[:1].isdigit()]
        body = [x for x in L if x[:1].isdigit()]
        idx = list(range(len(body)))
        random.Random(17).shuffle(idx)
        (d / "run" / sub / "blindC.txt").write_text(
            "\n".join(head).rstrip("\n") + "\n\n" + "\n".join(f"{n}\t" + body[o].split("\t", 1)[1] for n, o in enumerate(idx)) + "\n",
            encoding="utf-8")
        (d / "run" / sub / "mapC.json").write_text(json.dumps(idx), encoding="utf-8")
    (d / "cand.json").write_text(json.dumps(cand, ensure_ascii=False), encoding="utf-8")
    (d / "dirs.txt").write_text("\n".join(sorted(p.name for p in (d / "run").iterdir())), encoding="utf-8")
    print(f"{len(by)} 组；子会话读 {d}/dirs.txt 里每个目录下的 blindA／B／C.txt，各写同目录 outA／B／C.json")


def cmd_agg(a):
    d = Path(a.dir)
    cand = json.load(open(d / "cand.json", encoding="utf-8"))
    rows, stat = [], collections.Counter()
    models = [m.strip() for m in a.models.split(",")]
    if len(models) != 3 or not all(models):
        sys.exit("✗ --models 要按 A,B,C 三路写各自的真实模型名，如 claude-opus-5-6,claude-sonnet-5-6,claude-opus-5-6")
    if len({m.lower() for m in models}) < 2:
        sys.exit("✗ 三路是同一个模型，只算一路文意证据，写入闸会全部拒写；至少有一路换别的模型重判")
    try:                                                       # 老版 manager 的写入器不核「两读都通／人名地名／中把握」，不够格的格不能交给它
        from guji_manager.feedback import majority as _m
        strict_writer = hasattr(_m, "trials_problem")
    except ImportError:
        strict_writer = False
    if not strict_writer:
        print("⚠ 装的 guji-manager 太旧（没有 trials_problem）：不够格的格这里直接剔掉，不会有备注；请升级 manager")
    for g in cand:
        sub = d / "run" / g.replace(":", "_")
        ctx = json.load(open(sub / "ctx.json", encoding="utf-8"))
        mp = json.load(open(sub / "mapC.json"))
        A = {x["idx"]: x for x in json.load(open(sub / "outA.json", encoding="utf-8"))}
        B = {x["idx"]: x for x in json.load(open(sub / "outB.json", encoding="utf-8"))}
        C = {mp[x["idx"]]: x for x in json.load(open(sub / "outC.json", encoding="utf-8"))}
        assert len(A) == len(B) == len(C) == len(ctx), (g, len(A), len(B), len(C), len(ctx))
        for i, c in enumerate(ctx):
            t = [A[i], B[i], C[i]]
            why = ("有一路判人名地名" if any(x.get("isname") for x in t) else "有一路判两读都通" if any(x.get("both") for x in t)
                   else "三路不同字" if len({x["char"] for x in t}) > 1 else "不是全部高把握" if any(x["conf"] != "high" for x in t) else "")
            stat[why or "三路同字且全部高把握"] += 1      # 够不够格由写入器判；新版写入器不放、记备注，所以照样写进输入
            if why and not strict_writer:
                continue
            if sum(1 for ch in (c.get("L", "") + c.get("R", "")) if ch not in "□〓▣") < 4:      # 空上下文不投票不放（QTW 12-22，086:21:9:4a）
                stat["上下文为空或太少（不放，退回待审）"] += 1
                continue
            rows.append({"book": c["vol"], "cell": c["cell"], "u": c["u"], "group": g,
                         "machine": c.get("machine") or "", "ref": c.get("ref") or "", "cand": c.get("cand") or "", "ref_src": c.get("ref_src") or "", "nbr": c.get("nbr") or {}, "book_id": c.get("book_id") or "",   # majority.plan 核看图读法／刻形字对要用（12-22 GM3）
                         "trials": [{"char": x["char"], "conf": x["conf"], "both": int(bool(x.get("both"))), "isname": int(bool(x.get("isname"))),
                                     "why": (x.get("why") or "")[:60], "model": m} for x, m in zip(t, models)],
                         "ctx": {"left": c["L"][-6:], "right": c["R"][:6]}})
    (d / "majority_in.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} 格进写入器输入；{dict(stat)} → {d}/majority_in.jsonl")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("scan")
    s.add_argument("book")
    s.add_argument("--vols", required=True, help="如 1-120 或 1-5,8")
    s.add_argument("--vol-width", type=int, required=True, help="册号补零位数（全唐文 3，前漢書 2）")
    s.add_argument("--cv", required=True, help="open-guji-cv 仓路径")
    s.add_argument("--out", required=True)
    s.set_defaults(f=cmd_scan)
    p = sp.add_parser("prep")
    p.add_argument("--dir", required=True)
    p.add_argument("--book-text", required=True)
    p.add_argument("--ws", required=True, help="中心库名（＝书 id）：出题时读开卡表，卡还开着的邻格按 □ 给判字方")
    p.add_argument("--products", default="", help="产物根：给了就带邻格整理本字，写入器才能核错位")
    p.add_argument("--cv", default="", help="给了就按 v2 组内字限制候选")
    p.add_argument("--skip-groups", default="", help="如 wm（未授权的混用组）")
    p.set_defaults(f=cmd_prep)
    g = sp.add_parser("agg")
    g.add_argument("--dir", required=True)
    g.add_argument("--models", required=True, help="A,B,C 三路各自的真实模型名，逗号分隔，至少两个不同模型")
    g.set_defaults(f=cmd_agg)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    sys.exit(main())
