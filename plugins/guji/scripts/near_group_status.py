#!/usr/bin/env python3
"""形近字组看板：一本书每个字组「已定多少、待审多少、卡在哪、下一步」。只读。

    python near_group_status.py --cv ~/open-guji-cv --book 995ejelvk0 --name 全唐文 --out-dir /tmp/status

数据：
- 待审格：Worker 接口 https://data.open-guji.com/v1/web/pending-doc?book=<书>&vol=<册>（要只读令牌与 x-guji-src；12-24 起不再打网站 /api/pending；含 grp、pending_reason、ai 说明）
- 已定格：中心库 text_decision（level＝human／ai／machine／reader 的 confirm，按终字落进哪个组的字统计；令牌 GUJI_DATA_TOKEN_READ，不打印）
- 组：cv config/near_groups/v2.json（组、类型、归一字）＋wenyi.json（混用字组）
云端：SSL_CERT_FILE=~/.ccr/ca-bundle.crt；一律用 curl（python urllib 会被拦）。
输出：<out-dir>/<书>-组看板.tsv 和 .md。状态：完成（0 待审）／尾巴（≤3）／待审。
"""
import argparse, collections, concurrent.futures as cf, csv, json, os, subprocess, sys

NEXT = {  # 待审原因 → 下一步（只写形近字组相关；其余原因看 待审原因码 页）
    "hard_pair": "混用字对：3a 文意三路盲判，全同且都高把握才放，其余留人点",
    "group_abstain": "字组 3b 看图弃权（差距不够）：补书级模型／借系列层分类器；无则文意或人点",
    "group_demoted": "复核降审：看图人点（或 2d 字形），不放行",
    "group_conflict": "看图与整理本冲突：人点",
    "group_ref_dissent": "整理本不同意：人点",
    "variant_pair": "异体对：按刻形；已暂归一的归，其余留待审由人点（文意不能放）",
    "ref_gap": "参校缺位：异义／混用组交 3a 三路盲判；没进字组的先留网站待审",
    "near_form_guard": "形近护栏：看图人点",
    "seg_defect": "切分缺陷：退 2b-2d，不在本步补",
}


def curl_json(url, headers=None, data=None, timeout=90):
    cmd = ["curl", "-s", "--max-time", str(timeout)]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    if data is not None:
        cmd += ["-X", "POST", "-d", data]
    cmd.append(url)
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    return json.loads(out)


def sql(q, params=()):
    import re
    tok = os.environ["GUJI_DATA_TOKEN_READ"]
    actor = re.sub(r"[^A-Za-z0-9_.:/-]+", "", os.environ.get("GUJI_ACTOR") or os.environ.get("GUJI_JOBS_WHO") or "guji-agent") or "guji-agent"
    r = curl_json("https://data.open-guji.com/v1/sql?branch=main",
                  {"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                   "User-Agent": "guji-agent-status", "x-guji-src": f"{actor}/near_group_status"[:64]},
                  json.dumps({"query": {"sql": q, "params": list(params)}}))
    if "error" in r:
        raise SystemExit(f"sql error: {r}")
    return r["rows"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True); ap.add_argument("--book", required=True)
    ap.add_argument("--name", default=""); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    v2 = json.load(open(f"{a.cv}/config/near_groups/v2.json", encoding="utf-8"))["groups"]
    wy = json.load(open(f"{a.cv}/config/near_groups/wenyi.json", encoding="utf-8"))["groups"]
    wyids = set(wy) if isinstance(wy, dict) else {x["id"] for x in wy}
    vols = [r[0] for r in sql("select distinct vol from pending_items where ws=? order by vol", [a.book])]
    print(f"{a.book} {a.name}: {len(vols)} 册", file=sys.stderr)

    def fetch(v):
        try:
            return v, curl_json(f"https://data.open-guji.com/v1/web/pending-doc?book={a.book}&vol={v}",
                             headers={"Authorization": "Bearer " + os.environ["GUJI_DATA_TOKEN_READ"], "x-guji-src": os.environ.get("GUJI_ACTOR", "GM4") + "/near_group_status", "User-Agent": "guji-agent-near_group_status"})
        except Exception as e:
            return v, {"error": str(e)}
    open_by = collections.defaultdict(lambda: collections.Counter())
    reason = collections.defaultdict(collections.Counter)
    ai_st = collections.defaultdict(collections.Counter)
    vols_by = collections.defaultdict(collections.Counter)
    failed = []
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for v, d in ex.map(fetch, vols):
            if not isinstance(d, dict) or "cells" not in d:
                failed.append(v); continue
            for c in d["cells"]:
                g = c.get("grp")
                if isinstance(g, dict):          # 部分书的 grp 是 {id, m}
                    g = g.get("id")
                if not g:
                    continue
                open_by[g]["open"] += 1
                reason[g][c.get("pending_reason") or "?"] += 1
                ai_st[g][(c.get("ai") or {}).get("st") or "无AI说明"] += 1
                vols_by[g][v] += 1
    rows = sql("select value, level, count(distinct u) from text_decision where ws=? and kind='confirm' and u is not null group by value, level", [a.book])
    per_char = collections.defaultdict(collections.Counter)
    for val, lv, n in rows:
        per_char[val][lv] += n
    out = []
    for g, d in v2.items():
        chars = d.get("chars", [])
        if not chars:
            continue
        dec = collections.Counter()
        for ch in chars:
            dec.update(per_char.get(ch, {}))
        o = open_by[g]["open"] if g in open_by else 0
        if d.get("type") == "variant" and (d.get("canon") or d.get("fold")):
            typ = "已归一"        # 只有异体组算归一；异义组里的 fold 只是把组内某字的异体归到它（侯候俟 的 𠉀𠋫→候），侯候 仍是异义（用户 12-14 PST）
        elif g in wyids:
            typ = "混用字（文意）"
        elif d.get("type") == "variant":
            typ = "异体"
        else:
            typ = "异义"
        total = sum(dec.values()) + o
        if o == 0 and total == 0:
            continue                       # 这本书没出现过
        status = "完成" if o == 0 else ("尾巴" if o <= 3 else "待审")
        top = reason[g].most_common(3)
        nxt = "；".join(f"{r}×{n}：{NEXT.get(r, '看待审原因码页')}" for r, n in top)
        ai = "，".join(f"{k}×{n}" for k, n in ai_st[g].most_common(3))
        out.append([g, d.get("name", ""), typ, status, o, total, dec["human"], dec["ai"], dec["machine"],
                    " ".join(f"{r}×{n}" for r, n in reason[g].most_common(4)), ai, nxt,
                    ",".join(f"{v}({n})" for v, n in vols_by[g].most_common(4))])
    order = {"待审": 0, "尾巴": 1, "完成": 2}
    out.sort(key=lambda r: (order[r[3]], -r[4]))
    hdr = ["组", "名", "类型", "状态", "待审", "出现总格", "人裁", "AI", "机器", "待审原因", "AI说明", "下一步", "待审册(格)"]
    tsv = f"{a.out_dir}/{a.book}-组看板.tsv"
    with open(tsv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t"); w.writerow(hdr); w.writerows(out)
    cnt = collections.Counter(r[3] for r in out); opn = sum(r[4] for r in out)
    md = [f"# {a.name or a.book} 形近字组看板", "", f"- 册数 {len(vols)}（接口失败 {len(failed)}）；有出现的组 {len(out)}：完成 {cnt['完成']}、尾巴 {cnt['尾巴']}、待审 {cnt['待审']}；待审格合计 {opn}",
          "- 已定格＝text_decision 里终字落在该组字内的 confirm（按格去重）；待审＝现网 /api/pending 里 grp 为该组的格", "",
          "| 组 | 名 | 类型 | 状态 | 待审 | 出现总格 | 人裁 | AI | 机器 | 待审原因 | 下一步 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in out:
        if r[3] != "完成":
            md.append("| " + " | ".join(str(x) for x in r[:12]) + " |")
    md += ["", f"完成的组（{cnt['完成']}）：" + "、".join(f"{r[0]}" for r in out if r[3] == "完成")]
    open(f"{a.out_dir}/{a.book}-组看板.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{tsv}\n完成 {cnt['完成']} 尾巴 {cnt['尾巴']} 待审 {cnt['待审']}，待审格 {opn}")


main()
