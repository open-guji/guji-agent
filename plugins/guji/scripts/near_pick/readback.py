"""第 10 步：读回用户点选，合成逐格结果。

先用 artifacts 的 `db_list`（as_file）把集合 `r` 存下来，再：

    python readback.py --tag p6 --dump <db_list 存下的文件> --out <项目文件夹/形近字/整行选字-日期>

用户 12-29 定：没点「这组看完了」的组也按看完算，所以只读 `r`。
每格结果：看过（展示过、没点出不对）／点出不对／没展示／混着或没选。只有「看过」能当训练样本，标签＝这一行用户定的写法。
产出：<out>/点选存档.json、<out>/逐格结果.tsv、d2/<tag>_answers.json（补看页 rows.py --revisit 要用）。
"""
import argparse, csv, json, collections as C
from pathlib import Path
from common import BOOKS, D2
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--dump", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
R = {}
for l in open(a.dump):
    l = l.strip()
    if not l.startswith("{"): continue
    d = json.loads(l).get("data")
    if d and "id" in d: R[d["id"]] = d
P = json.load(open(D2 / f"{a.tag}_rows.json")); o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
json.dump(R, open(D2 / f"{a.tag}_answers.json", "w"), ensure_ascii=False)
json.dump({"rows": R, "note": "没点「这组看完了」也按看完算（用户 12-29）"}, open(o / "点选存档.json", "w"), ensure_ascii=False)
st = C.Counter(); diff = C.Counter(); cache = {}
with open(o / "逐格结果.tsv", "w") as fh:
    w = csv.writer(fh, delimiter="\t"); w.writerow(["行号", "组", "类别", "用户定的写法", "页上第几张", "结果", "来源", "序号", "书", "册", "格", "u", "单号", "首选", "整理本"])
    for x in P:
        O = cache.setdefault(x["src"], json.load(open(D2 / f"{x['src']}.json")))
        for s in x["s"]:
            r = R.get(s["id"]) or {}; to = r.get("to", s["to"]); xs = set(r.get("x", []))
            sh = {c: i for i, c in enumerate(s["t"])}
            for c in s["cells"]:
                q = O[c]; i = sh.get(c)
                k = "混着或没选" if to in (None, "", "混着") else "没展示" if i is None else "点出不对" if i in xs else "看过"
                st[k] += 1
                if k == "看过" and to != q["ref"]: diff[x["p"], to, q["ref"]] += 1
                w.writerow([s["id"], x["p"], x["t"], to, "" if i is None else i + 1, k, x["src"], c, BOOKS[q["w"]], q["v"], q["cell"], q["u"], q["id"], q["c"], q["ref"] or ""])
print(dict(st), "改过的行", len(R)); print("看过、和整理本不同：", diff.most_common(15))
