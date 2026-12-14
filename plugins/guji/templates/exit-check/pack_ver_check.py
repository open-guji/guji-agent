#!/usr/bin/env python3
"""底包版本自检：取包后（或 --from 重跑前）看各步最新产物的 cv 版本与 db_rev 是否一致。
用法：pack_ver_check.py --packs <包根(含 <册>/<步>/_manifest.jsonl)> --vols 001,002 [--want-cv 0.10.44]
每册每步取 _manifest.jsonl 每页的最后一条（同页多条＝历史底包+新跑）；输出各步 cv_version／db_rev 的分布。
有步骤的 cv 与 --want-cv（缺省取 row_segment 的众数）不一致，或同册各步 db_rev 差距大，退出码 2。
起因：12-11 SGW 用 --from row_segment 在过期底包上重跑，上游四步仍是 cv0.10.36／旧配置，格数全错，却被误当成 tol 参数的毛病。"""
import argparse, json, collections, sys
from pathlib import Path


def last_entries(p: Path) -> dict:
    d = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            x = json.loads(line); d[x["key"]] = x
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--packs", required=True); ap.add_argument("--vols", required=True); ap.add_argument("--want-cv")
    a = ap.parse_args(); bad = 0
    for v in a.vols.split(","):
        root = Path(a.packs) / v
        steps = sorted(m.parent.name for m in root.glob("*/_manifest.jsonl"))
        info = {s: last_entries(root / s / "_manifest.jsonl") for s in steps}
        ref = a.want_cv or (collections.Counter(x["cv_version"] for x in info.get("row_segment", {}).values()).most_common(1) or [[None]])[0][0]
        revs = {}
        for s, d in info.items():
            cv = collections.Counter(x.get("cv_version") for x in d.values())
            rv = collections.Counter(str(x.get("db_rev")) for x in d.values())
            revs[s] = max((int(r.rsplit(":", 1)[-1]) for r in rv if r.rsplit(":", 1)[-1].isdigit()), default=0)
            flag = "" if set(cv) <= {ref} else "  ← 与 %s 不一致" % ref
            if flag: bad += 1
            print(f"{v} {s:22s} cv {dict(cv)} db_rev {dict(rv)}{flag}")
        if revs and max(revs.values()) - min(revs.values()) > 1000:
            print(f"{v} ⚠ 各步 db_rev 跨度 {min(revs.values())}–{max(revs.values())}：上游配置可能不是同一版"); bad += 1
    sys.exit(2 if bad else 0)


if __name__ == "__main__":
    main()
