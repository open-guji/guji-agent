#!/usr/bin/env python3
"""形近字组「设置与模型齐不齐」体检（只读中心库，不写）。2026-12-11 Agent。

为什么要有：文渊阁 24 部书共用组配置 wenyuange@N，但组层只放参数（config/group/vN.yaml），
**字组的模型文件（数据目录 config/groups/*）和挂法（group_decision 方法、glyph_match.stages.pair）只认书层**：
cv 找 `config/groups/...` 只看本书数据目录／工作区／cv 仓，不看组；`group_decision.handling.*.methods` 组层禁写。
缺了也不报错，只是静默不跑（没有 book_prompt.json → 文意 L3 整组跳过；没写 stages.pair → pair_clf 文件在也不用）。
12-11 实查：24 部文渊阁书里 20 部 config/groups 一个文件都没有；有文件的 3 部（汉书、后汉书、三国志）是手抄的入人八三对，
且三部都没写 stages.pair，分类器其实没在跑；只有史記有 book_prompt.json。

用法：
  python3 near_groups_readiness.py --group wenyuange            # 该组全部书
  python3 near_groups_readiness.py --ws 988g89tszv 988g25ri0x    # 指定书
  python3 near_groups_readiness.py --group wenyuange --ref 988g3f0wsu --tsv out.tsv
退出码：0 全齐；1 有书缺「必备」项（见 REQUIRED）；2 连不上库。

令牌：GUJI_DATA_TOKEN_READ（或 GUJI_DATA_TOKEN）；地址 GUJI_DATA_URL（缺省 https://data.open-guji.com）。只发 SELECT。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import urllib.request

# 必备：缺了就是「这本书的字组没处理」。其余项只报。
REQUIRED = ("book_prompt", "l2_jys", "pair_clf", "stages_pair")


def _q(sql: str, params=None):
    base = (os.environ.get("GUJI_DATA_URL") or "https://data.open-guji.com").rstrip("/")
    tok = os.environ.get("GUJI_DATA_TOKEN_READ") or os.environ.get("GUJI_DATA_TOKEN")
    if not tok:
        sys.exit("缺令牌 GUJI_DATA_TOKEN_READ／GUJI_DATA_TOKEN")
    actor = re.sub(r"[^A-Za-z0-9_.:/-]+", "", os.environ.get("GUJI_ACTOR") or os.environ.get("GUJI_JOBS_WHO") or "guji-agent") or "guji-agent"
    req = urllib.request.Request(f"{base}/v1/sql?branch=main", method="POST",
                                 data=json.dumps({"query": {"sql": sql, "params": params or []}}).encode(),
                                 headers={"authorization": f"Bearer {tok}", "content-type": "application/json",
                                          "user-agent": "guji-agent-readiness",
                                          "x-guji-src": f"{actor}/near_groups_readiness"[:64]})
    ca = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    ctx = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
            return json.loads(r.read())["rows"]
    except Exception as e:  # noqa: BLE001
        print(f"连中心库失败：{e}", file=sys.stderr)
        sys.exit(2)


def books_of_group(group: str) -> list[str]:
    rows = _q("select ws from files where src_path='config/book_defaults.yaml' and raw like ? order by ws",
              [f"%{group}@%"])
    return [r[0] for r in rows]


def check(ws: str) -> dict:
    files = {r[0]: r[1] for r in _q("select src_path, raw from files where ws=? and src_path like 'config/groups/%'", [ws])}
    bd = (_q("select raw from files where ws=? and src_path='config/book_defaults.yaml'", [ws]) or [[""]])[0][0]
    vols_pair = _q("select count(*) from books where ws=? and raw like '%stages%' and raw like '%pair%'", [ws])[0][0]
    title = (re.search(r"book_title:\s*(.+)", bd) or re.search(r"^#\s*(\S+)", bd or "") or [None, ws])[1].strip()
    out = {"ws": ws, "title": title[:16], "n_files": len(files)}
    out["book_prompt"] = "config/groups/book_prompt.json" in files
    for g in ("jys", "rm", "ry"):
        out[f"l2_{g}"] = f"config/groups/l2model/{g}.json" in files
    pc = files.get("config/groups/pair_clf.json")
    out["pair_clf"] = bool(pc)
    out["pairs"], out["sim"] = "", ""
    if pc:
        try:
            d = json.loads(pc)
            out["pairs"] = "".join(sorted(d.get("pairs") or {}, key=str))[:60] or "(空)"
            out["n_pairs"] = len(d.get("pairs") or {})
            out["sim"] = d.get("sim_model") or ""
        except ValueError:
            out["pairs"] = "(读不了)"
    out["stages_pair"] = bool(re.search(r"stages:.*pair|pair:\s*\{\s*model", bd or "")) or vols_pair > 0
    vols_near = _q("select count(*) from books where ws=? and raw like '%methods%' and raw like '%config/groups/%'", [ws])[0][0]
    out["near_mount"] = bool(re.search(r"glyph_near:\s*\n(\s+#.*\n)*\s+groups:", bd or "")) or vols_near > 0
    out["family"] = sum(1 for k in files if k.startswith("config/groups/family/"))
    out["attribution"] = "config/groups/pair_attribution.yaml" in files
    out["missing"] = [k for k in REQUIRED if not out.get(k)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--group", help="组名，如 wenyuange：查 book_defaults 引用该组的全部书")
    ap.add_argument("--ws", nargs="*", default=[], help="书 ws 号")
    ap.add_argument("--ref", help="参照书 ws（如 988g3f0wsu 史記）：报各书 pair_clf 嵌入模型与它是否一致")
    ap.add_argument("--tsv", help="另存明细 tsv")
    a = ap.parse_args()
    ws = list(a.ws) + (books_of_group(a.group) if a.group else [])
    if not ws:
        ap.error("要 --group 或 --ws")
    res = [check(w) for w in dict.fromkeys(ws)]
    ref_sim = next((r["sim"] for r in res if r["ws"] == a.ref), None) if a.ref else None
    if a.ref and ref_sim is None:
        ref_sim = check(a.ref)["sim"]
    yn = lambda b: "✓" if b else "✗"  # noqa: E731
    print("ws\t书\t文件数\tbook_prompt\tl2(jys/rm/ry)\tpair_clf(对数)\tstages.pair\t3b挂方法\tfamily\t归属表" + ("\t嵌入同参照" if a.ref else ""))
    bad = 0
    for r in res:
        bad += bool(r["missing"])
        l2 = "/".join(yn(r[f"l2_{g}"]) for g in ("jys", "rm", "ry"))
        line = [r["ws"], r["title"], str(r["n_files"]), yn(r["book_prompt"]), l2,
                f"{yn(r['pair_clf'])}({r.get('n_pairs', 0)})", yn(r["stages_pair"]), yn(r["near_mount"]), str(r["family"]), yn(r["attribution"])]
        if a.ref:
            line.append("—" if not r["sim"] else yn(r["sim"] == ref_sim))
        print("\t".join(line))
    print(f"\n缺必备项（{'、'.join(REQUIRED)}）的书：{bad}/{len(res)}")
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            keys = ["ws", "title", "n_files", "book_prompt", "l2_jys", "l2_rm", "l2_ry", "pair_clf", "n_pairs", "sim",
                    "stages_pair", "near_mount", "family", "attribution", "pairs", "missing"]
            f.write("\t".join(keys) + "\n")
            for r in res:
                f.write("\t".join(str(r.get(k, "")) if k != "missing" else ",".join(r[k]) for k in keys) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
