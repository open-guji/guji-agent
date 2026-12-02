#!/usr/bin/env python3
"""字形库复核审阅页（lib_audit）点选结果 → 事件说明（jsonl）。一条命令把 Sheldon 的各种选择落成事件，不手工拼。

用法：
  # 1 读回页上点选（ArtifactData list review_la --out_dir RES，或 guji-manager 的读回命令）
  # 2 生成说明（dry-run，只写文件，不碰库）
  python3 lib_audit_collect.py --items items3.json --results res3/review_la --book 988g3f0wsu \
      --source selfcheck-sj-b3 --out out/b3
  产物（out/ 下）：
    events.jsonl        glyph_audit 事件说明：relabel / evict(review) / near_form / ok（没问题，进台账，下轮自检不再标）
    keep_human.jsonl    撤库保留字（evict_keep）：走 `guji ... keep-human`（manager≥0.7.79，keep_text:true），不写成普通 evict
    summary.json        各类计数
  # 3 追加到批（人裁：actor=user, level=human, by=<审查人>, channel=console）
  python3 lib_audit_collect.py ... --apply --batch SJ-selfcheck-b3-1202 --reviewer Sheldon
  追加后不自己 consume/collect/sync；推库前 `guji db push --dry-run`，撤库/改字要用户批准。

约定：页上没点的格＝没问题（ok）。evict_keep 绝不写成 evict（会作废该格人裁）。
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path


def decide(items, docs):
    shown = {t["id"]: g["char"] for g in items for t in g.get("tiles", [])}
    last = {}
    for d in docs:
        for it in ([d] if d.get("id") and d.get("v") else []) + list(d.get("page_items") or []):
            if it.get("id") in shown and it.get("v"):
                last[it["id"]] = it if it["id"] not in last or it.get("t", 0) >= last[it["id"]].get("t", 0) else last[it["id"]]
    out = []
    for i, cur in shown.items():
        d = last.get(i)
        v = d["v"] if d else "ok"
        to = ((d or {}).get("to") or "").strip()
        if v == "relabel" and not (len(to) == 1 and to != cur):
            v = "ok"
        out.append({"id": i, "cur": cur, "v": v, "to": to})
    return out


def specs(decs, book, source):
    ev, keep = [], []
    for r in decs:
        i, v, cur = r["id"], r["v"], r["cur"]
        base = {"kind": "glyph_audit", "step": "glyph_audit", "key": i, "book": book}
        pl = {"instance_id": i, "source": source, "char_self": cur}
        if v == "relabel":
            ev.append({**base, "payload": {"v": "relabel", "char": r["to"], "instance_id": i, "source": source}})
        elif v == "evict":
            ev.append({**base, "payload": {**pl, "v": "evict", "review": True}})
        elif v == "evict_keep":
            keep.append({"v": "evict", "instance_id": i, "keep_text": True, "old_char": cur,
                         "note": f"{source} 撤库保留字（审阅页点选 evict_keep；只撤刻例，字与人裁保留）"})
        elif v == "near_form":
            p = {**pl, "v": "near_form"}
            if r["to"]:
                p["peer_char"] = r["to"]
            ev.append({**base, "payload": p})
        elif v == "ok":
            ev.append({**base, "payload": {**pl, "v": "ok"}})
    return ev, keep


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--items", required=True); a.add_argument("--results", required=True)
    a.add_argument("--book", required=True); a.add_argument("--source", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--apply", action="store_true"); a.add_argument("--batch"); a.add_argument("--reviewer")
    a = a.parse_args()
    items = json.loads(Path(a.items).read_text(encoding="utf-8"))
    docs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(Path(a.results).rglob("*.json"))]
    decs = decide(items, docs)
    ev, keep = specs(decs, a.book, a.source)
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    (o / "events.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in ev), encoding="utf-8")
    (o / "keep_human.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in keep), encoding="utf-8")
    summ = dict(Counter(r["v"] for r in decs))
    (o / "summary.json").write_text(json.dumps(summ, ensure_ascii=False), encoding="utf-8")
    print(summ)
    if a.apply:
        if not (a.batch and a.reviewer):
            sys.exit("--apply 需要 --batch 与 --reviewer")
        from guji_manager._cv import EventLog, EventTarget, make_event
        from guji_manager.feedback.levels import provenance
        log = EventLog(); base = log.latest_seq(a.batch) + 1
        prov = provenance("human", a.reviewer, "console")
        evs = [make_event(a.batch, base + k, s["kind"], EventTarget(step=s["step"], unit="cell", key=s["key"], book=s["book"]),
                          {**s["payload"], **prov}, actor="user", reviewer=a.reviewer) for k, s in enumerate(ev)]
        print(f"追加 {log.append(evs)} 条到批 {a.batch}；keep_human.jsonl 另交 keep-human（{len(keep)} 条）")


if __name__ == "__main__":
    main()
