#!/usr/bin/env python3
"""推库报「会作废 N 格人裁」时的体检：是旧撤库事件被重放，还是真作废（史記 2026-12-09 撤库补记 consumed 一事脚本化）。

只读：在（缺省新建的）干净临时数据目录拉库，跑两次 `guji db sync --dry-run`（带／不带 --no-admit），
对照 events 里的 glyph_audit 事件、consumed 账、字形库 evictions／admissions，出一页 markdown 报告。
不推库、不改中心库；`--fix-plan` 只额外写出补好的 consumed 文件并打印补账命令，推不推由人定。

用法：
  python3 sync_void_check.py --ws <工作区仓根> [--data-home <已有数据目录>] [--out <报告目录>] [--fix-plan]

要求：装好 guji（manager），读令牌在 GUJI_DATA_TOKEN 或 GUJI_DATA_TOKEN_READ（不打印令牌）。
不给 --data-home 时新建临时目录并整库 pull（大书约 1–2 GB，先看磁盘）；给了就在那份上只读演练（它本身要干净：db status 无未推改动）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def first_json(text: str):
    """命令输出里第一段 JSON 对象（后面常跟 ⚠️ 提示行）。"""
    i = text.find("{")
    if i < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[i:])
        return obj
    except ValueError:
        return None


def find_key(obj, key):
    """递归找第一个名为 key 的值。"""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = find_key(v, key)
            if r is not None:
                return r
    return None


def run(cmd: list[str], env: dict) -> tuple[int, str]:
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")


def jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln:
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def ts_of(r: dict) -> str:
    return str(r.get("at") or r.get("admitted_at") or r.get("ts") or "")


def classify(data_dir: Path) -> dict:
    """glyph_audit 事件里没记 consumed 的，按「效果已生效（重放）」「真待落」分。"""
    fb = data_dir / "feedback"
    consumed = {r.get("event") for r in jsonl(fb / "consumed" / "glyph_audit.jsonl")}
    gs = data_dir / "output" / "glyph_store"
    evicted: dict[str, list[dict]] = {}
    for r in jsonl(gs / "evictions.jsonl"):
        evicted.setdefault(r.get("instance_id"), []).append(r)
    admitted: dict[str, list[dict]] = {}
    for r in jsonl(gs / "admissions.jsonl"):
        admitted.setdefault(r.get("instance_id"), []).append(r)
    res = {"replay_void": [], "replay_harmless": [], "genuine": [], "other": [], "batches": {}}
    for f in sorted((fb / "events").glob("*.jsonl")):
        for e in jsonl(f):
            if e.get("kind") != "glyph_audit" or e.get("id") in consumed:
                continue
            pl = e.get("payload") or {}
            iid = pl.get("instance_id") or ((e.get("target") or {}).get("key"))
            b = e.get("batch") or f.stem
            res["batches"][b] = res["batches"].get(b, 0) + 1
            row = {"event": e.get("id"), "batch": b, "instance_id": iid, "v": pl.get("v"), "char": pl.get("char_self")}
            if pl.get("v") != "evict":
                res["other"].append(row)
            elif iid in evicted:
                te = max(ts_of(x) for x in evicted[iid])
                re_adm = [x for x in admitted.get(iid, []) if ts_of(x) > te]
                if re_adm:
                    row["readmitted_at"] = ts_of(re_adm[-1])
                    row["readmit_provenance"] = re_adm[-1].get("provenance")
                    res["replay_void"].append(row)
                else:
                    res["replay_harmless"].append(row)
            else:
                res["genuine"].append(row)
    res["consumed_n"] = len(consumed)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ws", required=True, help="工作区仓根（含 workspace.yaml）")
    ap.add_argument("--data-home", help="已有的干净数据目录（GUJI_DATA_HOME）；缺省新建临时目录并整库 pull")
    ap.add_argument("--branch", default=os.environ.get("GUJI_DATA_BRANCH", "main"))
    ap.add_argument("--out", default="sync-void-check", help="报告目录")
    ap.add_argument("--fix-plan", action="store_true", help="另写出补好的 consumed 文件、打印补账命令（不推库）")
    a = ap.parse_args()

    ws = Path(a.ws).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    if not env.get("GUJI_DATA_TOKEN") and env.get("GUJI_DATA_TOKEN_READ"):
        env["GUJI_DATA_TOKEN"] = env["GUJI_DATA_TOKEN_READ"]          # 只读够用
    for k in ("GUJI_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"):
        env.pop(k, None)

    if a.data_home:
        home = Path(a.data_home).resolve()
    else:
        home = Path(tempfile.mkdtemp(prefix="gdh-voidcheck-"))
        print(f"新建临时数据目录 {home}，整库 pull（只读）…", file=sys.stderr)
        rc, txt = run(["guji", "db", "pull", "-w", str(ws)], {**env, "GUJI_DATA_HOME": str(home)})
        (out / "pull.log").write_text(txt, encoding="utf-8")
        if rc != 0:
            print(f"db pull 失败（退出 {rc}），见 {out/'pull.log'}", file=sys.stderr)
            return 2
    env["GUJI_DATA_HOME"] = str(home)

    runs = {}
    for tag, extra in (("admit", []), ("no_admit", ["--no-admit"])):
        rc, txt = run(["guji", "db", "sync", "-w", str(ws), "--dry-run", *extra], env)
        (out / f"sync-dry-{tag}.log").write_text(txt, encoding="utf-8")
        runs[tag] = {"rc": rc, "json": first_json(txt), "voids_text": [ln for ln in txt.splitlines() if "作废" in ln]}

    j = runs["admit"]["json"] or {}
    ws_id = j.get("ws") or (runs["no_admit"]["json"] or {}).get("ws") or ws.name
    data_dir = home / a.branch / ws_id
    ga = find_key(j, "glyph_audit") or {}
    gd = find_key(j, "glyphdb_admit") or {}
    local = j.get("local_changes") or []
    local_consumed = [p for p in local if str(p).startswith("feedback/consumed/")]
    voids = find_key(j, "voids")
    cls = classify(data_dir)

    replay = cls["replay_void"] + cls["replay_harmless"]
    verdict = ("旧事件被重放" if cls["replay_void"] else "") or ("有真待落的撤库" if cls["genuine"] else "") or "无 glyph_audit 待落"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    md = [f"# 推库作废体检 {ws_id}（{now}）", "",
          f"数据目录：`{home}`（分支 {a.branch}）；只读演练，没有推库。", "",
          "## 现象", "",
          f"- 不带 --no-admit 的 dry-run：glyph_audit 待落 **{ga.get('events', 0)}** 条，glyphdb_admit 待落 {gd.get('events', 0)} 条，退出码 {runs['admit']['rc']}",
          f"- 带 --no-admit 的 dry-run：退出码 {runs['no_admit']['rc']}（只落文本、不碰字形库时应能过）",
          f"- 本地未推改动 {len(local)} 个，其中 consumed 文件 {len(local_consumed)} 个：{', '.join(local_consumed) or '无'}",
          f"- 输出里的作废提示：{len(runs['admit']['voids_text'])} 行；voids 字段：{json.dumps(voids, ensure_ascii=False) if voids else '无'}", "",
          "## 原因", "",
          f"判定：**{verdict}**。consumed/glyph_audit 账现有 {cls['consumed_n']} 行。", "",
          "| 类 | 条数 | 含义 |", "|---|---|---|",
          f"| 已生效、重放会作废人裁 | {len(cls['replay_void'])} | evictions 里早有、之后又按人裁回库；重放会再撤，作废这些人裁 |",
          f"| 已生效、重放无害 | {len(cls['replay_harmless'])} | evictions 里早有、没再回库 |",
          f"| 真待落 | {len(cls['genuine'])} | evictions 里没有：撤库还没生效，按正常流程落，别补账 |",
          f"| 其他 glyph_audit（非 evict） | {len(cls['other'])} | 改标、回库等，逐条看 |", "",
          "按批次：" + ("、".join(f"{b} {n}" for b, n in sorted(cls["batches"].items())) or "无"), ""]
    if cls["replay_void"]:
        md += ["会作废的前 20 例（instance_id／字／再回库时间／来源）：", ""]
        md += [f"- {r['instance_id']} {r.get('char') or ''} {r.get('readmitted_at')} {r.get('readmit_provenance')}" for r in cls["replay_void"][:20]]
        md.append("")
    md += ["## 要补的 consumed 行", "",
           f"- 只补「已生效」两类：**{len(replay)}** 行（真待落、其他类不补）。", "",
           "## 建议", "",
           "- 不要 `--approve-voids`，不要推本地多出来的 consumed 改动。",
           "- 收单急用：干净数据目录＋`--no-admit`（或 `GUJI_AUTO_ADMIT=0`）只落文本。",
           "- 根治：补 consumed 行后只推这一个文件（改中心库账，先请用户点头）；推后读回、再跑本脚本应为「无 glyph_audit 待落」或只剩真待落。",
           "- 下次避免：改字形库一律走事件＋正常消费；手工改了库同一次补 consumed 行；改完跑 dry-run 看 glyph_audit 待落数为 0。"]
    if a.fix_plan and replay:
        src = data_dir / "feedback" / "consumed" / "glyph_audit.jsonl"
        fixed = out / "glyph_audit.consumed.fixed.jsonl"
        lines = src.read_text(encoding="utf-8") if src.exists() else ""
        if lines and not lines.endswith("\n"):
            lines += "\n"
        note = "补记已消费：事件效果早已在 evictions.jsonl 生效，不再重放（sync_void_check）"
        lines += "".join(json.dumps({"event": r["event"], "ts": now, "note": note}, ensure_ascii=False) + "\n" for r in replay)
        fixed.write_text(lines, encoding="utf-8")
        cmds = [f"cp {fixed} <你的数据目录>/{a.branch}/{ws_id}/feedback/consumed/glyph_audit.jsonl",
                f"guji db sync -w {ws} --dry-run          # 核 glyph_audit 待落归零、无作废",
                f"guji db sync -w {ws} --only feedback/consumed/glyph_audit.jsonl --no-admit --no-glyph   # 用户点头后、写令牌、设 GUJI_ACTOR"]
        md += ["", "## 补账计划（--fix-plan，只打印、不执行）", "", f"补好的文件：`{fixed}`（{len(replay)} 行新增）", "", "```", *cmds, "```"]
        print("\n".join(cmds))
    (out / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(cls, open(out / "classes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{verdict}：重放会作废 {len(cls['replay_void'])}、重放无害 {len(cls['replay_harmless'])}、真待落 {len(cls['genuine'])}、其他 {len(cls['other'])}；报告 {out/'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
