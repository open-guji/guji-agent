#!/usr/bin/env python3
"""整簇判页读回后、落库前的检查。只读。

用法：python3 check_cluster.py 点选导出.json 页数据.json [决定表目录…] > 可落清单.tsv
  点选导出＝cluster_judge 集合各文档原样导出（列表，每项有 data；或一行一个文档的 jsonl）。
  页数据＝build.py 出的 页数据.json。
规则：
- 只落页上展示过的格（shown_cells）；「只看过」和没点的卡不落。
- 对照格（ctrl）判得不符 → 整簇不落，退回重分。
- 与已有逐格人裁（同 ws＋册＋u，取最新）相反的不覆盖，单列到 stderr。
- 整簇「看不清」（major=__unclear__）和单格「看不清」一样：不当字落；不会把 __unclear__ 当成选的字。
- 「看不清」按字对类型走（用户 12-23：只看文字的 AI 放行只适用于含义不同的形近字，含义相同的异体字只能按字形判）：
  同义异体（type=variant）→ 状态「转待审」；含义不同的形近字（type=near）→ 「交AI按文意」；类型没填 → 按「转待审」。
  类型来源：页数据 group 的 type 字段（格表可选列 type），或命令行 --types 表（TSV：pair<TAB>type，覆盖页数据）。
- 「都不是」状态写 待审；切分错的转切分修。三种都不能记成「非字」。
输出列：ws、册、格键、u、字、状态、gid、备注。
"""
import glob, json, sys


def load(path):
    text = open(path, encoding="utf-8").read().strip()
    if text.startswith("["):
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def human(dirs):
    out = {}
    for d in dirs:
        for f in glob.glob(d + "/*.jsonl"):
            for line in open(f, encoding="utf-8"):
                r = json.loads(line)
                if r.get("unit") == "cell" and r.get("level") == "human" and r.get("kind") == "confirm" and r.get("u"):
                    k = (r["ws"], str(r.get("book")).lstrip("0"), int(r["u"]))
                    if k not in out or r["ts"] > out[k]["ts"]:
                        out[k] = r
    return out


def load_types(path):
    out = {}
    if path:
        for line in open(path, encoding="utf-8-sig"):
            f = line.rstrip("\n").split("\t")
            if len(f) >= 2 and f[0] != "pair":
                out[f[0]] = f[1].strip()
    return out


def unclear_status(group, types):
    t = types.get(group.get("pair")) or group.get("type") or ""
    return "交AI按文意" if t == "near" else "转待审"


def main(export, page, dirs, types=None):
    types = types or {}
    groups = {g["gid"]: g for g in json.load(open(page, encoding="utf-8"))["groups"]}
    old = human(dirs)
    seen = set()
    for doc in load(export):
        d = doc["data"]
        g = groups.get(d.get("gid"))
        if not g:
            continue
        seen.add(g["gid"])
        major = d.get("fill") if d.get("major") == "__fill__" else d.get("major")
        if d.get("status") == "viewed_only" or not major:
            print(f"不落 {g['gid']}：只看过或没判", file=sys.stderr)
            continue
        exc = {x["cell"]: x["pick"] for x in d.get("ex") or []}
        shown = set(d.get("shown_cells") or [])
        picks = [(exc.get(c["k"], major), c) for c in g["cells"] if c["k"] in shown]
        bad = [(c["k"], p, c["ctrl"]) for p, c in picks if c.get("ctrl") and p != c["ctrl"]]
        if bad:
            print(f"拒簇 {g['gid']}：对照不符 {bad}", file=sys.stderr)
            continue
        for p, c in picks:
            if c.get("ctrl"):
                continue
            ws, vol = c["loc"]["ws"], str(c["loc"]["vol"]).lstrip("0")
            if p in ("__none__", "__unclear__"):
                status, p = ("待审" if p == "__none__" else unclear_status(g, types)), ""
            else:
                status = "可落"
                o = old.get((ws, vol, int(c["u"])))
                if o and o["value"] != p:
                    print(f"冲突不覆盖 {ws} {c['k']} u={c['u']}：已有 {o['value']}（{o.get('batch')}），本次 {p}", file=sys.stderr)
                    continue
            print("\t".join([ws, vol, c["k"], str(c["u"]), p, status, g["gid"], f"整簇 {len(shown)}/{len(g['cells'])}"]))
    for gid in groups.keys() - seen:
        print(f"没点 {gid}", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    args = sys.argv[3:]
    tmap = None
    if "--types" in args:
        i = args.index("--types")
        tmap = load_types(args[i + 1])
        del args[i:i + 2]
    main(sys.argv[1], sys.argv[2], args, tmap)
