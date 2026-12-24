"""出页前的格对位自动核：页上每格的 u，对书文（book-text）现行 cord 的现址框。
规矩（CV0 12-24 定）：一律以书文里该 u 的现址框为准，不从包里自己取框（主切列、备选列都不直接用）。
- u→现址格号：中心库 feedback/uid 台账（本机 $GUJI_DATA_HOME 数据目录，默认 /root/.guji-data/main/<ws>/feedback/uid/<册>.jsonl）；
- 现址框：book-text 的 Book/**/<ws>/default/<册>.cord.json 里 a=页:列:格 的 box（克隆在 $GUJI_BOOK_TEXT，默认 ~/book-text，需 git fetch 过）。
结果四类：对上 / 重裁（有 box 列且中心差≥半格宽，给出新框）/ 格号已变（键与现址不同，图可能仍对，按新号标）/ 查不到（台账或书文里没有该 u）。
格表有 box 列（页上裁图用的框，"x,y,w,h" 或 JSON）才算核到图；没有就退用台账里该 u 的框，只能证明台账与书文一致，证不了图。台账的格号可能落后书文（备选列），不当真，只拿它的框。
只要有 重裁 或 查不到，build.py 拒绝出页（--skip-align 放行，须在交页说明里写明）。"""
import collections, csv, json, os, pathlib, subprocess

BT = pathlib.Path(os.environ.get("GUJI_BOOK_TEXT") or next((p for p in ("/home/user/book-text", os.path.expanduser("~/book-text")) if os.path.isdir(p)), "book-text"))
DATA = pathlib.Path(os.environ.get("GUJI_DATA_ROOT", "/root/.guji-data/main"))


def _vols(v):
    v = str(v)
    return dict.fromkeys([v, v.lstrip("0") or "0", v.zfill(2), v.zfill(3)])


def _tree():
    return subprocess.run(["git", "-C", str(BT), "ls-tree", "-r", "--name-only", "origin/HEAD"],
                          capture_output=True, text=True).stdout.split("\n")


def _cord(tree, ws, vol):
    for v in _vols(vol):
        for p in tree:
            if f"/{ws}/default/{v}.cord.json" in p:
                s = subprocess.run(["git", "-C", str(BT), "show", "origin/HEAD:" + p], capture_output=True, text=True).stdout
                return {pg["page"]: {c["a"]: c["box"] for c in pg["cells"]} for pg in json.loads(s)["pages"]}
    return None


def _ledger(ws, vol):
    """u -> (台账格号, 台账框)。台账的格号可能落后书文（备选列），所以只拿它的框当 u 的位置，不拿号当真。"""
    for v in _vols(vol):
        f = DATA / ws / "feedback" / "uid" / f"{v}.jsonl"
        if f.exists():
            best = {}
            for l in open(f, encoding="utf-8"):
                x = json.loads(l)
                if x.get("map") and (x["page"] not in best or x["ts"] >= best[x["page"]]["ts"]):
                    best[x["page"]] = x
            return {int(u): (k, (x.get("boxes") or {}).get(k)) for x in best.values() for k, u in x["map"].items()}
    return None


def _box(s):
    s = (s or "").strip()
    if not s:
        return None
    return json.loads(s) if s.startswith("[") else [float(t) for t in s.split(",")]


def _hit(box, cell):
    return abs(box[0] + box[2] / 2 - cell[0] - cell[2] / 2) < min(box[2], cell[2]) / 2 and \
           abs(box[1] + box[3] / 2 - cell[1] - cell[3] / 2) < min(box[3], cell[3]) / 2


def check(rows):
    """rows: 格表各行 dict（ws vol key u [box]）。位置取格表 box 列（页上裁图用的框）；没有就退用台账里该 u 的框（只能证明台账与书文一致，证不了图）。
    判法：先看书文里同号格的框对不对得上；对不上就在同页找中心对得上的格（图对、号变了）；都没有算重裁。
    返回 (计数, 问题清单, {(ws,vol,u): (书文现号, 书文框)})。"""
    tree = _tree()
    cache, cnt, bad, fix = {}, collections.Counter(), [], {}
    for r in rows:
        ws, vol, u, key = r["ws"], r["vol"], int(r["u"]), r["key"]
        if (ws, vol) not in cache:
            cache[(ws, vol)] = (_ledger(ws, vol), _cord(tree, ws, vol))
        L, C = cache[(ws, vol)]
        if C is None:
            cnt["查不到"] += 1; bad.append((key, u, "没有书文 cord（git fetch book-text）")); continue
        box, src = _box(r.get("box")), "格表框"
        if not box:
            if L is None or not L.get(u) or not L[u][1]:
                cnt["查不到"] += 1; bad.append((key, u, "格表无 box 列，台账里也查不到该 u 的框")); continue
            box, src = L[u][1], "台账框"
        pg = int(key.split(":")[-3])
        cells = C.get(pg, {})
        a = ":".join(key.split(":")[-3:])
        if a in cells and _hit(box, cells[a]):
            cnt["对上(" + src + ")"] += 1; continue
        near = [(k, b) for k, b in cells.items() if _hit(box, b)]
        if near:
            cnt["格号已变(图对)"] += 1; fix[(ws, vol, u)] = near[0]
        else:
            cnt["重裁"] += 1; bad.append((key, u, f"{src} {box} 在书文同页没有对得上的格"))
    return cnt, bad, fix


def main():
    import sys
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig"), delimiter="\t"))
    cnt, bad, fix = check(rows)
    print(len(rows), dict(cnt))
    for b in bad:
        print(" ", b)


if __name__ == "__main__":
    main()
