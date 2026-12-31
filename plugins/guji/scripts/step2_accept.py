#!/usr/bin/env python3
"""GM2 2b–2d 每步验收（只读，不写任何东西）。

为什么要有：三步原来没有统一的数据验收，切分硬闸只拦快审页、形近字什么都不查，做没做、有没有效看不出来。

判什么（一部书一次）：
- 2b 切分：每册有切分硬闸证据、复核通过（`guji_manager.seg_hardgate.judge`）、量的就是现行 ★main 包。
- 2c 少见字：每册现行 ★main 包在 2d 出口闸里数出的「第一次进库的新字」为 0（读 `<工作区>/reports/<册>/_v01/summary.json`，
  先跑 `guji text launch prepare <册> -w <工作区> --label <★main> --gate-only`；要 manager ≥0.8.229，更早的版本这个数恒为 0，不认）。
  不读中心库待审：待审单比现行包旧（12-31 汉书实测 99 格里 57 格现行包已不在待审）。
- 2d 形近字：① 设置齐（`near_groups_readiness.py` 的必备项）；② 放得准（guji-scada `near_steps.json`：
  自动放行 ≥99.9%、AI ≥99%、每个按图方法 ≥99%，已核 ≥30 格才评；没有「放行有错」的组）。快照每周算一次，看日期。
  `flow_shape` 只作旁证、不放行任何格，只报数不评（12-31：四部书「按图分类 <99%」全是它拉低的）。

用法：
  python3 step2_accept.py 988g25ri0x -w <工作区> --near-steps <guji-scada>/guji_scada/near_steps.json
  可加 --vols 01 02（只判这几册）、--json out.json
退出码：0 三步都过；1 有步不过；2 读不到数据，没法判（缺＝未证明，不算过）。

要装 guji-manager（判硬闸用）与 PyYAML。令牌：GUJI_DATA_TOKEN_READ（或 GUJI_DATA_TOKEN）。只发 SELECT。
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import near_groups_readiness as R  # noqa: E402

MIN_N = 30
TARGET = {"admit": 0.999, "ai": 0.99}
METHOD_TARGET = 0.99
EVIDENCE_ONLY = frozenset({"flow_shape"})      # cv：只当证据、不定字（groups/near_methods/flow_shape.py）
STEP_ZH = {"admit": "自动放行", "ai": "AI 识别"}


def vol_key(v) -> str:
    """册号对齐：`001`／`01`／`1` 是同一册。"""
    s = str(v)
    return str(int(s)) if s.isdigit() else s


def load_near(path: str) -> dict:
    """near_steps.json 两种都收：看板用的汇总版（有 totals），和 guji-scada 仓里的逐组原始版（用同仓代码展开）。"""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if "totals" in d:
        return d
    root = str(Path(path).resolve().parent.parent)
    sys.path.insert(0, root)
    try:
        from guji_scada import near_steps as ns
    finally:
        sys.path.remove(root)
    return ns.get_summary(sqlite3.connect(":memory:"), ns.load_snapshot(Path(path)))


def judge_2b(mains: dict, evidence: dict, judge) -> dict:
    """mains＝{册: ★main 包名}；evidence＝{册: 硬闸证据}；judge(ev, 册) → 未过项。"""
    bad = {}
    for v, label in mains.items():
        ev = evidence.get(v)
        if ev is None:
            bad[v] = "没有硬闸证据"
            continue
        why = judge(ev, v)
        if why:
            bad[v] = why[0]
        elif ev.get("pack") != label:
            bad[v] = "证据量的是旧包，不是现行 ★main"
    return {"ok": bool(mains) and not bad, "vols": len(mains), "passed": len(mains) - len(bad), "failed": bad}


def judge_2c(mains: dict, gates: dict) -> dict:
    """mains＝{册: ★main 包名}；gates＝{册: 2d 出口闸的 summary.json}。没对现行包跑过闸＝没数过，不算过。"""
    zero, chars, unmeasured = {}, set(), []
    for v, label in mains.items():
        g = gates.get(v)
        if not g or g.get("label") != label or not g.get("reasons_reliable"):
            unmeasured.append(v)
        elif g.get("first_entry"):
            zero[v] = g["first_entry"]
            chars |= set(g.get("first_entry_chars") or [])
    return {"ok": bool(mains) and not zero and not unmeasured, "all_zero": sum(zero.values()), "by_vol": zero,
            "chars": "".join(sorted(chars)), "unmeasured": sorted(unmeasured, key=lambda x: (len(x), x))}


def method_stats(snap: dict, book: str) -> dict:
    """快照 `models`（每书每组每方法一行，v＝[进, 放行%, 准确率%, 错, 核不了, …]）按方法合计。"""
    agg: dict = {}
    for m in snap.get("models") or []:
        if m.get("book_id") != book:
            continue
        n_in, pass_pct, _acc, wrong, unv = m["v"][:5]
        a = agg.setdefault(m["method"], [0, 0])
        a[0] += round(n_in * (pass_pct or 0) / 100) - (unv or 0)
        a[1] += wrong or 0
    out = {}
    for meth, (checked, wrong) in sorted(agg.items()):
        acc = 1 - wrong / checked if checked else None
        scored = meth not in EVIDENCE_ONLY and checked >= MIN_N
        out[meth] = {"checked": checked, "wrong": wrong, "acc_pct": None if acc is None else round(acc * 100, 2),
                     "evidence_only": meth in EVIDENCE_ONLY, "ok": acc >= METHOD_TARGET if scored else None}
    return out


def judge_2d(missing: list, snap: dict | None, book: str) -> dict:
    """missing＝缺的必备设置；snap＝near_steps.json 内容（None＝没给快照）。"""
    out = {"missing_config": list(missing), "steps": {}, "methods": {}, "bad_groups": [], "snapshot": None, "measured": False}
    total = None
    if snap:
        out["snapshot"] = snap.get("generated_at")
        total = next((t for t in snap.get("totals") or [] if t.get("book_id") == book and t.get("cls") == "全部"), None)
        out["bad_groups"] = sorted({g["group"] for g in snap.get("groups") or []
                                    if g.get("book_id") == book and g.get("stage") == "放行有错" and not str(g.get("group")).startswith("@")})
    if total:
        cols = snap.get("step_cols") or []
        for step, target in TARGET.items():
            row = dict(zip(cols, total["steps"].get(step) or []))
            checked = round((row.get("in") or 0) * (row.get("pass") or 0) / 100) - (row.get("unchecked") or 0)
            acc = row.get("acc")
            ok = None if acc is None or checked < MIN_N else acc / 100 >= target
            out["steps"][step] = {"pass_pct": row.get("pass"), "acc_pct": acc, "checked": checked, "wrong": row.get("wrong"),
                                  "target_pct": round(target * 100, 1), "ok": ok}
        out["measured"] = out["steps"]["admit"]["ok"] is not None
        out["methods"] = method_stats(snap, book)
    out["ok"] = (not out["missing_config"] and out["measured"] and not out["bad_groups"]
                 and all(s["ok"] is not False for s in out["steps"].values())
                 and all(m["ok"] is not False for m in out["methods"].values()))
    return out


def render(book: str, res: dict, title: str = "") -> str:
    mark = lambda ok: "过" if ok else "不过"  # noqa: E731
    b, c, d = res["2b"], res["2c"], res["2d"]
    lines = [f"GM2 验收 {title or book}（{book}）",
             f"2b 切分：{mark(b['ok'])}。有 ★main 包 {b['vols']} 册，硬闸通过且对得上现行包 {b['passed']} 册"]
    for why, n in Counter(b["failed"].values()).most_common(4):
        vs = [v for v, w in b["failed"].items() if w == why]
        lines.append(f"    {n} 册：{why}（册 {'、'.join(sorted(vs, key=lambda x: (len(x), x))[:8])}{'…' if n > 8 else ''}）")
    if any("旧包" in w for w in b["failed"].values()):
        lines.append("    换过包的册只用复核改过的列：`guji products diff <册> --a <证据包根> --b <★main 包根> --pages …`"
                     "，看 columns.tsv 里 cells／geom 有变的列，再按新包重记证据")
    lines.append(f"2c 少见字：{mark(c['ok'])}。现行包里第一次进库的新字 {c['all_zero']} 格、{len(c['chars'])} 字"
                 + (f"（{c['chars'][:40]}{'…' if len(c['chars']) > 40 else ''}）" if c["chars"] else ""))
    if c["unmeasured"]:
        lines.append(f"    {len(c['unmeasured'])} 册没对现行包跑过出口闸（或 manager 版本太旧），没数过、不算过"
                     f"（册 {'、'.join(c['unmeasured'][:8])}{'…' if len(c['unmeasured']) > 8 else ''}）")
    lines.append(f"2d 形近字：{mark(d['ok'])}。"
                 + (f"设置缺 {'、'.join(d['missing_config'])}" if d["missing_config"] else "必备设置齐"))
    if not d["measured"]:
        lines.append("    没有可评的准确率数据（没给 --near-steps、快照里没这部书，或已核放行格不足 30），不算过")
    for step, s in d["steps"].items():
        verdict = "样本不足不评" if s["ok"] is None else mark(s["ok"])
        lines.append(f"    {STEP_ZH[step]}：准确率 {s['acc_pct']}%（要 ≥{s['target_pct']}%），放行率 {s['pass_pct']}%，"
                     f"已核 {s['checked']} 格、错 {s['wrong']}：{verdict}")
    for meth, m in d["methods"].items():
        verdict = "只作旁证不评" if m["evidence_only"] else ("样本不足不评" if m["ok"] is None else mark(m["ok"]))
        acc = "—" if m["acc_pct"] is None else f"{m['acc_pct']}%"
        lines.append(f"    按图方法 {meth}：准确率 {acc}（要 ≥{METHOD_TARGET * 100:.0f}%），已核 {m['checked']} 格、错 {m['wrong']}：{verdict}")
    if d["bad_groups"]:
        lines.append(f"    放行有错的组 {len(d['bad_groups'])} 个：{'、'.join(d['bad_groups'][:12])}{'…' if len(d['bad_groups']) > 12 else ''}")
    if d["snapshot"]:
        lines.append(f"    快照日期 {d['snapshot']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("book", help="书 ws 号")
    ap.add_argument("-w", "--workspace", required=True, help="这部书的工作区检出（读 seg-hardgate/）")
    ap.add_argument("--near-steps", help="guji-scada 检出里的 guji_scada/near_steps.json")
    ap.add_argument("--vols", nargs="*", help="只判这几册")
    ap.add_argument("--json", help="结果另存 json")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    ws = Path(a.workspace)
    if not ws.is_dir():
        print(f"没有这个工作区目录：{ws}", file=sys.stderr)
        return 2
    try:
        from guji_manager import seg_hardgate
    except ImportError:
        print("判切分硬闸要装 guji-manager（在装了它的环境里跑）", file=sys.stderr)
        return 2

    want = {vol_key(v) for v in a.vols} if a.vols else None
    keep = lambda v: want is None or v in want  # noqa: E731
    mains, names = {}, {}
    for vol, label in R._q("select vol, json_extract(extra, '$.\"a31.main\".label') from progress_volume where book_id=?", [a.book]):
        if label and keep(vol_key(vol)):
            mains[vol_key(vol)] = label
            names[vol_key(vol)] = str(vol)
    if not mains:
        print(f"中心库里 {a.book} 没有带 ★main 包的册，没法判", file=sys.stderr)
        return 2
    evidence, files = {}, {}
    for f in (ws / "seg-hardgate").glob("*.json"):
        if keep(vol_key(f.stem)):
            evidence[vol_key(f.stem)] = json.loads(f.read_text(encoding="utf-8"))
            files[vol_key(f.stem)] = f.stem

    def judge(ev, vol):
        return seg_hardgate.judge(ev, ws, files.get(vol, names[vol]))

    gates = {}
    for vol, name in names.items():
        f = ws / "reports" / name / "_v01" / "summary.json"
        if f.is_file():
            gates[vol] = json.loads(f.read_text(encoding="utf-8"))
    try:
        snap = load_near(a.near_steps) if a.near_steps else None
    except (OSError, ValueError, KeyError, ImportError) as e:
        print(f"读不了 near_steps.json：{e}", file=sys.stderr)
        return 2
    near = R.check(a.book)
    res = {"2b": judge_2b(mains, evidence, judge),
           "2c": judge_2c(mains, gates),
           "2d": judge_2d(near["missing"], snap, a.book)}
    print(render(a.book, res, near["title"]))
    if want:
        print("注：2d 的准确率和组是整本书的，不按 --vols 分。")
    if a.json:
        Path(a.json).write_text(json.dumps({"book": a.book, **res}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if all(res[k]["ok"] for k in ("2b", "2c", "2d")) else 1


if __name__ == "__main__":
    sys.exit(main())
