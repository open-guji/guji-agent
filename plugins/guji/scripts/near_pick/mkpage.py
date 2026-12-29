"""第 9 步：生成选字页 page_<tag>/index.html（再用 artifacts 发布，`declare_capabilities` 声明 db、owner 读写）。

    python mkpage.py --tag p6 --title "整行选字：N 组形近字" [--intro 说明.html] [--sung <全字庫正宋體 ttf 目录>]

页面库：集合 `r`（id＝行号，to 写法或「混着」，x 点出不对的第几张，从 0 起；只有改过的行才有文档）
和 `group`（id＝组序号，done、rows 快照）。没改的行以预选写法为准。另写 page_<tag>/行到格对照.tsv。
字体：全字庫正宋體（TW-Sung，Debian 包 fonts-cns11643-sung，OGDL-TW 授权，页上注出处），缺字退回 Jigmo。用户不要日式字形。
"""
import argparse, base64, csv, json, re, subprocess, sys, tempfile
from pathlib import Path
from fontTools.ttLib import TTFont
from common import BOOKS, CV, D2, HERE, SHORT, WORK
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--title", required=True)
ap.add_argument("--intro"); ap.add_argument("--sung", default="/usr/share/fonts/truetype/cns11643")
ap.add_argument("--inline-images", action="store_true", help="把 s/*.jpg 内嵌成 base64，便于 review_host.py 单文件发布到 R2")
a = ap.parse_args()
P = json.load(open(D2 / f"{a.tag}_rows.json"))
D = [dict(p=x["p"], i=x["i"], n=x["n"], s=[dict(id=s["id"], n=s["n"], k=len(s["t"]), to=s["to"],
         v=x["v"][:8] + ([s["to"]] if s["to"] and s["to"] != "混着" and s["to"] not in x["v"][:8] else []),
         b="、".join(f"{SHORT.get(b, b)} {n}" for b, n in sorted(s["bk"].items(), key=lambda t: -t[1]))) for s in x["s"]]) for x in P]
intro = open(a.intro).read() if a.intro else ("<p><b>每行已经替你选好了，对的不用点。</b>看完不用点「这组看完了」，按看过算。</p>"
         "<p>个别格不对就点那一格；整行都不对就改点别的字；分不出就点「混着」。随时可以停下，下次接着看。看完的图拿去训练，选中的字不会直接写进书。</p>")
s = (HERE / "template.html").read_text().replace("/*DATA*/", json.dumps(D, ensure_ascii=False)).replace("/*TITLE*/", a.title).replace("/*INTRO*/", intro)
pg = WORK / f"page_{a.tag}"
if a.inline_images:
    sprites = {x["i"]: base64.b64encode((pg / "s" / f"{x['i']}.jpg").read_bytes()).decode("ascii") for x in P}
    s = s.replace("q.style.backgroundImage='url(s/'+c.i+'.jpg)';", "q.style.backgroundImage='url(data:image/jpeg;base64,'+IMG[c.i]+')';")
    s = s.replace("const D=", f"const IMG={json.dumps(sprites)};\nconst D=", 1)
ch = {c for x in D for c in x["p"]} | {c for x in D for r in x["s"] for c in "".join(r["v"]) + (r["to"] or "")}
left = {c for c in ch if ord(c) > 0x2E80}; css = ""
FS = [("T0", f"{a.sung}/TW-Sung-98_1.ttf"), ("T1", f"{a.sung}/TW-Sung-Ext-B-98_1.ttf"), ("T2", f"{a.sung}/TW-Sung-Plus-98_1.ttf"),
      ("J0", CV / "fonts/jigmo/Jigmo.ttf"), ("J1", CV / "fonts/jigmo/Jigmo2.ttf"), ("J2", CV / "fonts/jigmo/Jigmo3.ttf")]
with tempfile.TemporaryDirectory() as td:
    for n, p in FS:
        if not Path(p).exists(): print("缺字体", p); continue
        cm = TTFont(p, lazy=True).getBestCmap(); t = {c for c in left if ord(c) in cm} or {"一"}; left -= t
        Path(td, "t.txt").write_text("".join(sorted(t)))
        subprocess.run([sys.executable, "-m", "fontTools.subset", str(p), f"--text-file={td}/t.txt", "--flavor=woff", f"--output-file={td}/f.woff", "--layout-features="], check=True, capture_output=True)
        css += "@font-face{font-family:%s;src:url(data:font/woff;base64,%s)}" % (n, base64.b64encode(Path(td, "f.woff").read_bytes()).decode())
s = s.replace("<style>", "<style>" + css, 1)
(pg / "index.html").write_text(s)
with open(pg / "行到格对照.tsv", "w") as fh:
    w = csv.writer(fh, delimiter="\t"); w.writerow(["行号", "组", "类别", "预选写法", "页上第几张", "来源", "书", "册", "格", "u", "单号", "首选", "整理本"]); cache = {}
    for x in P:
        O = cache.setdefault(x["src"], json.load(open(D2 / f"{x['src']}.json")))
        for r in x["s"]:
            sh = {c: i + 1 for i, c in enumerate(r["t"])}
            for c in r["cells"]: o = O[c]; w.writerow([r["id"], x["p"], x["t"], r["to"], sh.get(c, ""), x["src"], BOOKS[o["w"]], o["v"], o["cell"], o["u"], o["id"], o["c"], o["ref"] or ""])
print(len(D), "组", sum(len(x["s"]) for x in D), "行", sum(x["n"] for x in D), "格；缺字", "".join(left) or "无", "→", pg / "index.html")
