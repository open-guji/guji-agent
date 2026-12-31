#!/usr/bin/env python3
"""通用：分析任意一本书（<ws>）的待审格形近字分布、定义/配置漂移、门槛曲线与候标清单。

纯标准库实现，不写死书号、不读/不打印任何密钥。配合 SKILL.md 使用：

    python3 audit_pending_near_groups.py \
      --ws <书id> \
      --pending-json live_cards.json \
      --book-text-dir /path/to/Book/.../<ws>/default \
      --near-steps /path/to/near_steps.json \
      --pair-clf /path/to/pair_clf.json \
      --wenyi /path/to/wenyi.json \
      --out-dir ./audit_out

也支持 `--fetch-live`（低并发 + 重试，从 www.kaiyuanguji.com 拉取实时待审卡）。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def fetch_live_pending(ws: str, site_base: str = "https://www.kaiyuanguji.com", workers: int = 2) -> list[dict[str, Any]]:
    idx_url = f"{site_base.rstrip('/')}/api/pending-index?book={ws}"
    idx = json.loads(urllib.request.urlopen(urllib.request.Request(idx_url, headers={"User-Agent": "guji-ng-audit"}), timeout=25).read().decode("utf-8"))
    counts = idx.get("counts") or {}
    vols = sorted(k for k, v in counts.items() if v and int(v) > 0)

    def one(vol: str) -> list[dict[str, Any]]:
        url = f"{site_base.rstrip('/')}/api/pending?book={ws}&vol={vol}"
        for att in range(4):
            try:
                d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "guji-ng-audit"}), timeout=25).read().decode("utf-8"))
                items = d.get("cells") or d.get("items") or d.get("pending") or []
                for it in items:
                    it.setdefault("_vol", vol)
                return items
            except Exception:
                if att == 3:
                    raise
                time.sleep(1.5 * (att + 1))
        return []

    out: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for batch in ex.map(one, vols):
            out.extend(batch)
    return out


def load_book_text_index(
    bt_dirs: list[Path],
    wanted_u: dict[str, set[int]],
    wanted_a: dict[str, set[str]],
    ctx_win: int = 10,
) -> tuple[dict[tuple[str, int], tuple[str, str, str]], dict[tuple[str, str], tuple[str, str, str]]]:
    """仅解析待审涉及的册，且仅对命中格拼上下文；返回 by_u[(vol, u)] 与 by_cell[(vol, a)]。"""
    by_u: dict[tuple[str, int], tuple[str, str, str]] = {}
    by_cell: dict[tuple[str, str], tuple[str, str, str]] = {}
    wanted_vols = set(wanted_u) | set(wanted_a)
    for d in bt_dirs:
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.char.json")):
            vol = p.name.split(".")[0]
            if wanted_vols and vol not in wanted_vols:
                continue
            doc = json.loads(p.read_text(encoding="utf-8"))
            flat: list[tuple[str, int | None, str]] = []
            wu = wanted_u.get(vol) or set()
            wa = wanted_a.get(vol) or set()
            hits: list[int] = []
            for pg in doc.get("pages") or []:
                for col in pg.get("columns") or []:
                    for cell in col.get("cells") or []:
                        if not isinstance(cell, dict):
                            continue
                        a = str(cell.get("a") or "")
                        u_raw = cell.get("u")
                        u = int(u_raw) if isinstance(u_raw, int) else None
                        c = str(cell.get("c") or "")
                        idx = len(flat)
                        flat.append((a, u, c))
                        if (u is not None and u in wu) or (a and a in wa):
                            hits.append(idx)
            for i in hits:
                a, u, c = flat[i]
                left = "".join(x[2] for x in flat[max(0, i - ctx_win):i])
                right = "".join(x[2] for x in flat[i + 1:min(len(flat), i + 1 + ctx_win)])
                ctx = f"{left}【{c}】{right}"
                if a:
                    by_cell[(vol, a)] = (a, c, ctx)
                if u is not None:
                    by_u[(vol, u)] = (a, c, ctx)
    return by_u, by_cell


def pair_of_card(card: dict[str, Any]) -> str:
    lst = (card.get("cands") or {}).get("list") or []
    chars: list[str] = []
    for x in lst:
        ch = x.get("c") if isinstance(x, dict) else (x[0] if isinstance(x, list) and x else str(x))
        if ch and ch not in chars:
            chars.append(ch)
    if len(chars) >= 2:
        return "".join(sorted(chars[:2]))
    if len(chars) == 1:
        return f"solo:{chars[0]}"
    return ""


def norm_pair(p: str) -> str:
    return "".join(sorted(p))


def curve_stats_at(cv: list[list[int]], bins: list[float], thr: float) -> tuple[int, int, int, float | None]:
    start = sum(thr >= b for b in bins)
    ok = sum(cv[0][start:])
    bad = sum(cv[1][start:])
    unv = sum(cv[2][start:])
    tot = ok + bad
    acc = (100.0 * ok / tot) if tot else None
    return ok, bad, unv, acc


def write_tsv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(x if x is not None else "").replace("\t", " ").replace("\n", " ") for x in r))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="通用待审格形近字专项诊断脚本（纯标准库）")
    ap.add_argument("--ws", required=True, help="工作区/书 id（如 995ejelvk0）")
    ap.add_argument("--pending-json", default="", help="离线待审卡 JSON（列表，每条含 _vol/vol/cell/u/cands/pending_reason）")
    ap.add_argument("--fetch-live", action="store_true", help="从 kaiyuanguji.com 实时拉取待审卡")
    ap.add_argument("--site-base", default="https://www.kaiyuanguji.com")
    ap.add_argument("--book-text-dir", action="append", default=[], help="book-text default/ 目录（可传多个）")
    ap.add_argument("--near-steps", default="", help="guji-scada near_steps.json 路径")
    ap.add_argument("--pair-clf", default="", help="书/组 pair_clf.json 路径")
    ap.add_argument("--wenyi", default="", help="open-guji-cv config/near_groups/wenyi.json 路径")
    ap.add_argument("--out-dir", required=True, help="输出目录")
    ap.add_argument("--ctx-win", type=int, default=10, help="上下文左右各取字数")
    ap.add_argument("--min-pair-count", type=int, default=5, help="候标清单最小待审出现次数")
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Load live pending cards
    cards: list[dict[str, Any]] = []
    if args.pending_json:
        cards = json.loads(Path(args.pending_json).read_text(encoding="utf-8"))
    elif args.fetch_live:
        cards = fetch_live_pending(args.ws, args.site_base)
    else:
        raise SystemExit("必须提供 --pending-json 或 --fetch-live")

    wanted_u: dict[str, set[int]] = defaultdict(set)
    wanted_a: dict[str, set[str]] = defaultdict(set)
    for c in cards:
        vol = str(c.get("_vol") or c.get("vol") or "")
        if not vol:
            continue
        if isinstance(c.get("u"), int):
            wanted_u[vol].add(c["u"])
        if c.get("cell"):
            wanted_a[vol].add(str(c["cell"]))
    by_u, by_cell = load_book_text_index([Path(d) for d in args.book_text_dir], wanted_u, wanted_a, ctx_win=args.ctx_win) if args.book_text_dir else ({}, {})
    matched_bt = 0
    for c in cards:
        vol = str(c.get("_vol") or c.get("vol") or "")
        u = c.get("u")
        cell = str(c.get("cell") or "")
        hit = None
        if isinstance(u, int) and (vol, u) in by_u:
            hit = by_u[(vol, u)]
        elif (vol, cell) in by_cell:
            hit = by_cell[(vol, cell)]
        if hit:
            c["_bt_a"], c["_bt_char"], c["_bt_ctx"] = hit
            matched_bt += 1
        else:
            c["_bt_a"], c["_bt_char"], c["_bt_ctx"] = "", "", ""
        c["_pair"] = pair_of_card(c)

    reason_cnt = Counter(str(c.get("pending_reason") or "<none>") for c in cards)
    origin_cnt = Counter(str(c.get("recheck_origin") or "<none>") for c in cards)
    pair_cnt = Counter(c["_pair"] for c in cards if c["_pair"] and not c["_pair"].startswith("solo:"))
    solo_cnt = Counter(c["_pair"] for c in cards if c["_pair"].startswith("solo:"))

    # 2. Optional pair_clf + wenyi drift audit
    pc = json.loads(Path(args.pair_clf).read_text(encoding="utf-8")) if args.pair_clf else None
    wenyi = json.loads(Path(args.wenyi).read_text(encoding="utf-8")) if args.wenyi else None
    ns = json.loads(Path(args.near_steps).read_text(encoding="utf-8")) if args.near_steps else None

    drift: dict[str, Any] = {"missing_in_context": [], "mixed_still_in_pairs": [], "small_sample_pairs": [], "dead_tier_pairs": []}
    pc_pairs: dict[str, Any] = {}
    pc_ctx_norm: set[str] = set()
    if pc:
        pc_pairs = {norm_pair(k): (k, v) for k, v in (pc.get("pairs") or {}).items()}
        pc_ctx_norm = {norm_pair(p) for p in (pc.get("context") or [])}
        for raw_k, v in (pc.get("pairs") or {}).items():
            t = v.get("tier")
            n = v.get("n")
            if t in (0, 1):
                drift["dead_tier_pairs"].append({"pair": raw_k, "tier": t, "n": n})
            elif isinstance(n, list) and len(n) == 2 and min(n) < 20:
                drift["small_sample_pairs"].append({"pair": raw_k, "tier": t, "n": n, "p_min": v.get("p_min")})
        drift["small_sample_pairs"].sort(key=lambda x: min(x["n"]))
    if wenyi and pc:
        for g, info in sorted((wenyi.get("groups") or {}).items()):
            if info.get("wenyi_kind") == "mixed" and info.get("layer") == "global":
                chars = list(info.get("chars") or [])
                for i in range(len(chars)):
                    for j in range(i + 1, len(chars)):
                        np = norm_pair(chars[i] + chars[j])
                        if np not in pc_ctx_norm:
                            drift["missing_in_context"].append({"group": g, "pair": "".join(sorted((chars[i], chars[j])))})
                        if np in pc_pairs:
                            drift["mixed_still_in_pairs"].append({"group": g, "pair": pc_pairs[np][0], "tier": pc_pairs[np][1].get("tier"), "n": pc_pairs[np][1].get("n")})

    # 3. Optional near_steps SCADA diagnosis (triage: threshold-tunable vs dirty/retrain vs cross-talk)
    scada_summary: dict[str, Any] = {"available": bool(ns)}
    variant_pairs_norm: set[str] = set()
    if ns:
        flds = ns["fields"]
        mflds = ["book", "group", "method", "version", *ns["model_fields"]]
        bins = ns.get("curve_bins") or []
        gmeta = dict(ns["groups"]) if isinstance(ns.get("groups"), list) else (ns.get("groups") or {})
        rows = [dict(zip(["book", "group", *flds], r)) for r in ns["rows"] if r[0] == args.ws and not r[1].startswith("@")]
        mrows = [dict(zip(mflds, m)) for m in ns["models"] if m[0] == args.ws]
        curves = {k: v for k, v in (ns.get("curves") or {}).items() if k.startswith(f"{args.ws}|")}
        conf = {k: v for k, v in (ns.get("conf") or {}).items() if k.startswith(f"{args.ws}|")}

        for g, meta in gmeta.items():
            chars = meta.get("chars") or ""
            if meta.get("cls") == "异体" and len(chars) == 2:
                variant_pairs_norm.add(norm_pair(chars))

        # True admit errors
        admit_errs = []
        for r in sorted(rows, key=lambda x: -(x["admit_wi"] + x["admit_wo"])):
            if r["admit_wi"] + r["admit_wo"] == 0:
                continue
            g = r["group"]
            m = gmeta.get(g) or {}
            admit_errs.append({
                "group": g, "chars": m.get("chars", g), "cls": m.get("cls", "?"),
                "open": r["st_open"], "admit_ok": r["admit_ok"], "admit_wi": r["admit_wi"], "admit_wo": r["admit_wo"],
                "conf": conf.get(f"{args.ws}|{g}|admit", []),
            })

        # Multi-char group cross-talk detection
        crosstalk = []
        for r in rows:
            g = r["group"]
            m = gmeta.get(g) or {}
            chars = m.get("chars") or ""
            admit_bad = r["admit_wi"] + r["admit_wo"]
            for mr in mrows:
                if mr["group"] == g and mr["method"] == "pair_clf" and (mr["wi"] + mr["wo"]) >= 20 and admit_bad <= 5:
                    crosstalk.append({
                        "group": g, "chars": chars, "model": mr["version"],
                        "pair_wi": mr["wi"], "pair_wo": mr["wo"], "admit_bad": admit_bad,
                        "note": "多字组或组外字串扰可能（需结合 conf 区分真错与统计假象）",
                    })

        # Curve-based threshold classification
        tunable, degraded = [], []
        if bins and pc_pairs:
            for k, cv in sorted(curves.items()):
                parts = k.split("|", 3)
                if len(parts) != 4 or parts[2] != "pair_clf":
                    continue
                _, g, _, ver = parts
                pk_raw = ver.replace("3a/", "")
                np = norm_pair(pk_raw)
                if np not in pc_pairs:
                    continue
                pinfo = pc_pairs[np][1]
                p_cur = float(pinfo.get("p_min") or 0.98)
                ok, bad, _, acc = curve_stats_at(cv, bins, p_cur)
                if bad < 3:
                    continue
                o99, b99, _, a99 = curve_stats_at(cv, bins, 0.99)
                o995, b995, _, a995 = curve_stats_at(cv, bins, 0.995)
                item = {
                    "group": g, "pair": pk_raw, "cls": (gmeta.get(g) or {}).get("cls", "?"),
                    "tier": pinfo.get("tier"), "p_cur": p_cur,
                    "cur": {"ok": ok, "bad": bad, "acc": round(acc, 2) if acc is not None else None},
                    "at_0.99": {"ok": o99, "bad": b99, "acc": round(a99, 2) if a99 is not None else None},
                    "at_0.995": {"ok": o995, "bad": b995, "acc": round(a995, 2) if a995 is not None else None},
                }
                if a995 is not None and acc is not None and a995 >= max(99.5, acc + 0.1) and b995 < bad:
                    tunable.append(item)
                elif a99 is not None and acc is not None and a99 >= 99.9 and b99 < bad:
                    tunable.append(item)
                else:
                    degraded.append(item)

        top_open_groups = []
        for r in sorted(rows, key=lambda x: -x["st_open"])[:25]:
            if r["st_open"] == 0:
                break
            g = r["group"]
            m = gmeta.get(g) or {}
            chars = m.get("chars", "")
            has_pc = any(set(k) <= set(chars) for k in pc_pairs) if (pc and chars) else None
            in_ctx = any(set(k) <= set(chars) for k in pc_ctx_norm) if (pc and chars) else None
            top_open_groups.append({
                "group": g, "chars": chars, "cls": m.get("cls", "?"), "open": r["st_open"],
                "admit_wi": r["admit_wi"], "admit_wo": r["admit_wo"],
                "has_pair_clf": has_pc, "in_context": in_ctx,
            })

        scada_summary.update({
            "generated_at": ns.get("generated_at"),
            "book_info": (ns.get("books") or {}).get(args.ws),
            "admit_errs_top": admit_errs[:25],
            "crosstalk_suspects": sorted(crosstalk, key=lambda x: -(x["pair_wi"] + x["pair_wo"]))[:15],
            "threshold_tunable": sorted(tunable, key=lambda x: -x["cur"]["bad"]),
            "degraded_or_dirty": sorted(degraded, key=lambda x: -x["cur"]["bad"]),
            "top_open_groups": top_open_groups,
        })

    # 4. Build P1 labeling manifests (split heterosemantic vs variant user-click-only!)
    mixed_norm: set[str] = set()
    if wenyi:
        for info in (wenyi.get("groups") or {}).values():
            if info.get("wenyi_kind") == "mixed" and info.get("layer") == "global":
                cs = list(info.get("chars") or [])
                for i in range(len(cs)):
                    for j in range(i + 1, len(cs)):
                        mixed_norm.add(norm_pair(cs[i] + cs[j]))

    # Include known variant pairs if pair_clf or near_steps flagged them as 异体
    het_rows: list[list[Any]] = []
    var_rows: list[list[Any]] = []
    for c in cards:
        p = c["_pair"]
        if not p or p.startswith("solo:"):
            continue
        if pair_cnt[p] < args.min_pair_count:
            continue
        if p in mixed_norm:
            continue  # 混用字走 3a 文意，不进看图选字页
        vol = str(c.get("_vol") or c.get("vol") or "")
        row = [
            p, vol, c.get("cell", ""), c.get("u", ""),
            c.get("_bt_char", ""), c.get("_bt_ctx", ""),
            c.get("pending_reason", ""), c.get("recheck_origin", ""),
            "true" if c.get("recheck") else "false",
            str(c.get("img") or ""),
            str(c.get("note") or "")[:120],
        ]
        if p in variant_pairs_norm:
            var_rows.append(row)
        else:
            het_rows.append(row)

    hdr = ["pair", "vol", "cell", "u", "bt_char", "bt_ctx", "pending_reason", "recheck_origin", "recheck", "img", "note"]
    het_rows.sort(key=lambda r: (-pair_cnt[r[0]], r[0], r[1], r[2]))
    var_rows.sort(key=lambda r: (-pair_cnt[r[0]], r[0], r[1], r[2]))
    write_tsv(out_dir / "p1_heterosemantic.tsv", hdr, het_rows)
    write_tsv(out_dir / "p1_variant_user_click_only.tsv", hdr, var_rows)

    audit = {
        "ws": args.ws,
        "pending_cards": len(cards),
        "matched_book_text": matched_bt,
        "by_reason": dict(reason_cnt.most_common()),
        "by_recheck_origin": dict(origin_cnt.most_common()),
        "top_pairs": pair_cnt.most_common(30),
        "top_solo": solo_cnt.most_common(15),
        "drift": drift,
        "scada": scada_summary,
        "labeling_p1": {
            "heterosemantic_rows": len(het_rows),
            "variant_user_click_only_rows": len(var_rows),
            "min_pair_count": args.min_pair_count,
        },
    }
    (out_dir / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 5. Render concise markdown report
    md = [
        f"# 形近字待审诊断报告：`{args.ws}`",
        "",
        f"- 现网待审卡：**`{len(cards)}`**（关联 `book-text`：**`{matched_bt}/{len(cards)}`**）",
        f"- 候标清单：异义 `{len(het_rows)}` 行（`p1_heterosemantic.tsv`）、异体 `{len(var_rows)}` 行（`p1_variant_user_click_only.tsv`，只用用户整行点选）",
    ]
    if scada_summary.get("generated_at"):
        md.append(f"- SCADA 快照：`{scada_summary['generated_at']}`")
    if pc:
        md.append(f"- 现行 `pair_clf.json`：`v{pc.get('version')}`，`sim_model={pc.get('sim_model')}`，`pairs={len(pc.get('pairs') or {})}`，`context={pc.get('context')}`")

    md += ["", "## 1. 定义与配置漂移"]
    md.append(f"- `wenyi.json` 混用组漏进 `context`：`{len(drift['missing_in_context'])}` → {drift['missing_in_context']}")
    md.append(f"- 混用对仍留在 `pairs`：`{len(drift['mixed_still_in_pairs'])}` → {drift['mixed_still_in_pairs']}")
    md.append(f"- `tier=0/1` 死对/极小对：`{len(drift['dead_tier_pairs'])}`；`min(n)<20` 小样本对：`{len(drift['small_sample_pairs'])}`")

    if scada_summary.get("available"):
        md += ["", "## 2. 真实放行错组 Top（`admit_wi + admit_wo`）"]
        for e in scada_summary["admit_errs_top"][:15]:
            md.append(f"- `{e['group']}` ({e['chars']}, {e['cls']})：`wi={e['admit_wi']}`, `wo={e['admit_wo']}`, `open={e['open']}`, `conf={e['conf']}`")

        md += ["", "## 3. 门槛曲线分桶：可仅靠收紧 `p_min` 止损的对"]
        for t in scada_summary["threshold_tunable"][:15]:
            md.append(f"- `{t['group']}` `{t['pair']}` (T{t['tier']}, `p_cur={t['p_cur']}`)：`cur={t['cur']}` → `@0.99={t['at_0.99']}` → `@0.995={t['at_0.995']}`")

        md += ["", "## 4. 曲线高分档退化 / 疑似脏标或难分对（需清洗/补标/改文意）"]
        for t in scada_summary["degraded_or_dirty"][:15]:
            md.append(f"- `{t['group']}` `{t['pair']}` (T{t['tier']}, `p_cur={t['p_cur']}`)：`cur={t['cur']}` → `@0.99={t['at_0.99']}` → `@0.995={t['at_0.995']}`")

        md += ["", "## 5. 多字组 / 组外字串扰嫌疑（先排统计假象，勿盲目重训）"]
        for c in scada_summary["crosstalk_suspects"][:10]:
            md.append(f"- `{c['group']}` `{c['model']}`：`pair_wi={c['pair_wi']}`, `pair_wo={c['pair_wo']}`, `admit_bad={c['admit_bad']}`")

    md += ["", "## 6. 现网待审高频字对 Top 20"]
    for p, n in pair_cnt.most_common(20):
        tag = "混用(3a)" if p in mixed_norm else ("异体(只点选)" if p in variant_pairs_norm else "待定/异义")
        has_m = "有" if p in pc_pairs else ("ctx" if p in pc_ctx_norm else "无")
        md.append(f"- `{p}`：`{n}` 格 [{tag}，pair_clf={has_m}]")

    md += ["", "> 提醒：修改 `book-text` 前必查 D1 `text_decision` 是否存在冲突的旧 `human` 裁定，否则会被 `收单`/`land-web` 静默回滚。"]
    (out_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote audit report & manifests to {out_dir} (cards={len(cards)}, bt_matched={matched_bt}, het={len(het_rows)}, var={len(var_rows)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
