#!/usr/bin/env python3
"""形近字组放行查准率：分层抽样（只读中心库，不写任何东西）。

量的是：机器／AI 放行的形近组字，「放的字对不对」。每类每月累计 300 格 0 错可证错误率 ≤1%（3/n）。
金标只收 level=human（人看 ≥1 倍原图判）；AI 预判只作银标，不进 test。

框（frame）：中心库 events 里 stream=events、kind=confirm、level∈(ai,machine)、带 u、
  选定字 payload.shape 属某形近组（cv config/near_groups/v2.json）、且该格没有 level=human 的 confirm。
层（stratum）＝ 组类型（wenyi 文意 / near 形近异义 / variant 异体）× 放行通道（ref=match_ref，rare=rare_ref，
  w3=witness3，ai=level ai 的 llm/vision/script，other）。一个字属多组时取 wenyi > near > variant。
抽法：固定种子；按 sha1(seed|ws|book|u) 取最小的 k 个，所以同种子同框结果逐位相同；
  已抽过的格（--ledger 里的 ws,book,u）不再抽。每批默认 80 格（约 15 分钟）。

用法（令牌走环境变量 GUJI_DATA_TOKEN_READ，见 gsecrets；不打印）：
  python3 release_sample.py count  --cv <open-guji-cv 根>                    # 只出各层框大小
  python3 release_sample.py sample --cv <cv 根> --seed 20261207 --n 80 \
      --ledger ledger.tsv --out out/    # 出 sample.tsv、items.json；成功后把 sample.tsv 追加进 ledger
"""
import argparse, collections, hashlib, json, os, sys, urllib.request, urllib.error
from pathlib import Path

BASE = "https://data.open-guji.com/v1/sql?branch=main"
CH = {"match_ref": "ref", "rare_ref": "rare", "witness3": "w3"}


def q(sql, params=None):
    toks = [os.environ.get(k) for k in ("GUJI_DATA_TOKEN_READ", "GUJI_DATA_TOKEN") if os.environ.get(k)]
    if not toks:
        sys.exit("要读令牌 GUJI_DATA_TOKEN_READ（先 eval gsecrets export）")
    err = None
    for t in toks:
        req = urllib.request.Request(BASE, data=json.dumps({"query": {"sql": sql, "params": params or []}}).encode(),
                                     headers={"authorization": "Bearer " + t, "content-type": "application/json",
                                              "user-agent": "guji-manager-d1"})
        try:
            j = json.loads(urllib.request.urlopen(req, timeout=180).read())
            return j["columns"], j["rows"]
        except urllib.error.HTTPError as e:
            err = e.read()[:300]
    sys.exit(f"中心库读失败：{err}")


def chgroup(ch, level):
    if level == "ai":
        return "ai"
    return CH.get(ch, "other")


def load_types(cv):
    d = Path(cv) / "config" / "near_groups"
    v2 = json.load(open(d / "v2.json"))["groups"]
    wy = set()
    for g in json.load(open(d / "wenyi.json"))["groups"].values():
        wy |= set(g["chars"])
    rank = {"wenyi": 0, "near": 1, "variant": 2}
    t = {}
    for g in v2.values():
        for c in g["chars"]:
            if g["type"] in rank and rank[g["type"]] < rank.get(t.get(c), 9):
                t[c] = g["type"]
    for c in wy:
        t[c] = "wenyi"
    return t


BASE_WHERE = ("stream='events' AND kind='confirm' AND level IN ('ai','machine') AND u IS NOT NULL "
              "AND NOT EXISTS (SELECT 1 FROM events h WHERE h.ws=e.ws AND h.book=e.book AND h.u=e.u "
              "AND h.level='human' AND h.kind='confirm')")


def frame_counts(types):
    cols, rows = q("SELECT ws, level, json_extract(payload,'$.channel') ch, json_extract(payload,'$.shape') s, "
                   f"count(DISTINCT book||':'||u) n FROM events e WHERE {BASE_WHERE} GROUP BY ws,level,ch,s")
    c = collections.Counter()
    for ws, lv, ch, s, n in rows:
        if s in types:
            c[(ws, types[s], chgroup(ch, lv))] += n
    return c


def h(seed, ws, book, u):
    return hashlib.sha1(f"{seed}|{ws}|{book}|{u}".encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["count", "sample"])
    ap.add_argument("--cv", required=True)
    ap.add_argument("--seed", default="20261207")
    ap.add_argument("--n", type=int, default=80, help="每批总格数")
    ap.add_argument("--ledger")
    ap.add_argument("--out")
    ap.add_argument("--min-stratum", type=int, default=5, help="框小于它的层不抽（并入报告）")
    a = ap.parse_args()
    types = load_types(a.cv)
    fc = frame_counts(types)
    # 层 ＝ (类型, 通道)，跨书合并；书在抽样时按框比例自然混入
    strata = collections.Counter()
    for (ws, t, ch), n in fc.items():
        strata[(t, ch)] += n
    print("层框大小（类型×通道，格）：")
    for k, n in sorted(strata.items(), key=lambda x: -x[1]):
        print(f"  {k[0]:8s} {k[1]:6s} {n:8d}")
    print("按书：", dict(collections.Counter({ws: sum(n for (w, t, c), n in fc.items() if w == ws) for ws in {k[0] for k in fc}})))
    if a.mode == "count":
        return
    done = set()
    if a.ledger and Path(a.ledger).exists():
        for l in open(a.ledger, encoding="utf8"):
            p = l.rstrip("\n").split("\t")
            if len(p) >= 3:
                done.add((p[0], p[1], p[2]))
    live = [(k, n) for k, n in strata.items() if n >= a.min_stratum]
    # 配额：层等额（每层至少 1，尽量均分），不够的层让给其余；小层不被大层淹没
    per = max(1, a.n // max(1, len(live)))
    quota = {k: min(per, n) for k, n in live}
    left = a.n - sum(quota.values())
    for k, n in sorted(live, key=lambda x: -x[1]):
        if left <= 0:
            break
        add = min(left, n - quota[k])
        quota[k] += add
        left -= add
    picked = []
    for (t, cg), k in quota.items():
        cand = []
        for ws in {w for (w, tt, cc) in fc if tt == t and cc == cg}:
            chars = [c for c, tt in types.items() if tt == t]
            lit = ",".join("'" + c.replace("'", "") + "'" for c in chars)
            chcond = {"ai": "level='ai'", "ref": "level='machine' AND json_extract(payload,'$.channel')='match_ref'",
                      "rare": "level='machine' AND json_extract(payload,'$.channel')='rare_ref'",
                      "w3": "level='machine' AND json_extract(payload,'$.channel')='witness3'",
                      "other": "level='machine' AND ifnull(json_extract(payload,'$.channel'),'') NOT IN ('match_ref','rare_ref','witness3')"}[cg]
            # 取候选：按 u 的整数哈希先砍到约 k×40 条，再在 Python 里按 sha1 取最小
            n_ws = fc[(ws, t, cg)]
            mod = max(1, n_ws // (k * 40))
            cols, rows = q(f"SELECT book, u, json_extract(target,'$.key') key, json_extract(payload,'$.shape') s, "
                           f"level, json_extract(payload,'$.channel') ch, batch FROM events e WHERE {BASE_WHERE} "
                           f"AND ws=? AND {chcond} AND json_extract(payload,'$.shape') IN ({lit}) "
                           f"AND ((u*2654435761) % {mod})=0", [ws])
            for book, u, key, s, lv, ch, batch in rows:
                if (ws, str(book), str(u)) not in done:
                    cand.append((h(a.seed, ws, book, u), ws, book, u, key, s, lv, ch, batch, t, cg))
        seen, out = set(), []
        for r in sorted(cand):
            if (r[1], r[2], r[3]) in seen:
                continue
            seen.add((r[1], r[2], r[3])); out.append(r)
            if len(out) >= k:
                break
        picked += out
        if len(out) < k:
            print(f"  警告：层 {t}/{cg} 只抽到 {len(out)}/{k}")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "sample.tsv", "w", encoding="utf8") as f:
        f.write("ws\tbook\tu\tkey\tshape\tlevel\tchannel\tbatch\ttype\tchgroup\tseed\n")
        for r in picked:
            f.write("\t".join(str(x) for x in (r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], a.seed)) + "\n")
    items = [{"book": r[1], "vol": r[2], "key": r[4], "u": r[3], "shape": r[5], "stratum": f"{r[9]}/{r[10]}"} for r in picked]
    json.dump(items, open(out / "items.json", "w"), ensure_ascii=False, indent=1)
    print(f"抽 {len(picked)} 格 → {out}/sample.tsv、items.json（种子 {a.seed}）")


if __name__ == "__main__":
    main()
