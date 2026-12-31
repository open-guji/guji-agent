#!/usr/bin/env python3
"""GM2 2b–2d 每步验收（只读，不写任何东西）。

为什么要有：三步原来没有统一的数据验收，切分硬闸只拦快审页、形近字什么都不查，做没做、有没有效看不出来。

判什么（一部书一次）：
- 2b 切分：每册有切分硬闸证据、复核通过（`guji_manager.seg_hardgate.judge`）、量的就是现行 ★main 包。
- 2c 少见字：中心库待审里「本书库 0 例的新字」（`lib_missing`／`all_zero:*`、state=open）为 0。
  只看得到已挂待审的格；还没上站的本批以 2d 出口闸 `guji text launch prepare --gate-only` 的计数为准。
- 2d 形近字：① 设置齐（`near_groups_readiness.py` 的必备项）；② 放得准（guji-scada `near_steps.json`：
  自动放行 ≥99.9%、按图分类 ≥99%、AI ≥99%，已核 ≥30 格才评；没有「放行有错」的组）。快照每周算一次，看日期。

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
TARGET = {"admit": 0.999, "shape": 0.99, "ai": 0.99}
STEP_ZH = {"admit": "自动放行", "shape": "按图分类", "ai": "AI 识别"}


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


def judge_2c(rows: list) -> dict:
    """rows＝[(册, 明细, 格数)]，都是 open 的 lib_missing。"""
    zero, unknown = Counter(), 0
    for vol, detail, n in rows:
        if str(detail or "").startswith("all_zero"):
            zero[vol_key(vol)] += n
        elif not detail:
            unknown += n
    return {"ok": not zero, "all_zero": sum(zero.values()), "by_vol": dict(zero), "no_detail": unknown}


def judge_2d(missing: list, snap: dict | None, book: str) -> dict:
    """missing＝缺的必备设置；snap＝near_steps.json 内容（None＝没给快照）。"""
    out = {"missing_config": list(missing), "steps": {}, "bad_groups": [], "snapshot": None, "measured": False}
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
    out["ok"] = (not out["missing_config"] and out["measured"] and not out["bad_groups"]
                 and all(s["ok"] is not False for s in out["steps"].values()))
    return out


def render(book: str, res: dict, title: str = "") -> str:
    mark = lambda ok: "过" if ok else "不过"  # noqa: E731
    b, c, d = res["2b"], res["2c"], res["2d"]
    lines = [f"GM2 验收 {title or book}（{book}）",
             f"2b 切分：{mark(b['ok'])}。有 ★main 包 {b['vols']} 册，硬闸通过且对得上现行包 {b['passed']} 册"]
    for why, n in Counter(b["failed"].values()).most_common(4):
        vs = [v for v, w in b["failed"].items() if w == why]
        lines.append(f"    {n} 册：{why}（册 {'、'.join(sorted(vs, key=lambda x: (len(x), x))[:8])}{'…' if n > 8 else ''}）")
    lines.append(f"2c 少见字：{mark(c['ok'])}。待审里本书库 0 例的新字 {c['all_zero']} 格"
                 + (f"；另有 {c['no_detail']} 格缺库缺例但没写明细" if c["no_detail"] else ""))
    lines.append(f"2d 形近字：{mark(d['ok'])}。"
                 + (f"设置缺 {'、'.join(d['missing_config'])}" if d["missing_config"] else "必备设置齐"))
    if not d["measured"]:
        lines.append("    没有可评的准确率数据（没给 --near-steps、快照里没这部书，或已核放行格不足 30），不算过")
    for step, s in d["steps"].items():
        verdict = "样本不足不评" if s["ok"] is None else mark(s["ok"])
        lines.append(f"    {STEP_ZH[step]}：准确率 {s['acc_pct']}%（要 ≥{s['target_pct']}%），放行率 {s['pass_pct']}%，"
                     f"已核 {s['checked']} 格、错 {s['wrong']}：{verdict}")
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

    rows = R._q("select vol, json_extract(raw, '$.doc.pending_reason_detail'), count(*) from pending_live "
                "where ws=? and state='open' and json_extract(raw, '$.doc.pending_reason')='lib_missing' group by 1, 2", [a.book])
    try:
        snap = load_near(a.near_steps) if a.near_steps else None
    except (OSError, ValueError, KeyError, ImportError) as e:
        print(f"读不了 near_steps.json：{e}", file=sys.stderr)
        return 2
    near = R.check(a.book)
    res = {"2b": judge_2b(mains, evidence, judge),
           "2c": judge_2c([r for r in rows if keep(vol_key(r[0]))]),
           "2d": judge_2d(near["missing"], snap, a.book)}
    print(render(a.book, res, near["title"]))
    if want:
        print("注：2d 的准确率和组是整本书的，不按 --vols 分。")
    if a.json:
        Path(a.json).write_text(json.dumps({"book": a.book, **res}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if all(res[k]["ok"] for k in ("2b", "2c", "2d")) else 1


if __name__ == "__main__":
    sys.exit(main())
