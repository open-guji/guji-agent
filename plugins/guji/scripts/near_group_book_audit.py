#!/usr/bin/env python3
"""形近字组缺口清单（只读）：一本书对 cv 登记表每个组，默认做法是否有料可用。

用法：python3 near_group_book_audit.py --cv <open-guji-cv> --book-dir <数据目录/<书id>> [--cls cls.tsv] --out gap.tsv
- 登记表组（cv config/near_groups/v2.json）＝global；书的接线＝book-dir/config/book_defaults.yaml 的 params；模型＝book-dir/config/groups。
- 每组按 handling.methods 查：pair_clf 覆盖了组里几对；ids 模板（书 config/groups/ids/<组>.json 或 cv config/groups/<组>/ids_bank.json）；
  3b 专用方法（rr_shape 等）有没有在书 glyph_near 里接线且模型文件在；组在不在 group_flow（缺省是 cv 的通用组）。
- 结论列「默认做法」：文意组→只按文意；其余→有料的方法照用，缺的标 缺项→补模型前由人点/文意。
"""
import argparse, csv, json, os, re, sys
import yaml

SPECIAL3B = {"rr_shape", "wu_shape", "hou_shape", "pair_shape", "book_knn", "part_shape", "stroke_veto", "cnn_small", "family_clf"}
IDS_M = {"flow_shape", "flow_solver.ids", "flow_solver.rr_img", "flow_solver.yr_bars", "flow_solver.ss_bars", "flow_solver.bars"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", required=True); ap.add_argument("--book-dir", required=True)
    ap.add_argument("--cls"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    v2 = json.load(open(f"{a.cv}/config/near_groups/v2.json", encoding="utf-8"))["groups"]
    wy = json.load(open(f"{a.cv}/config/near_groups/wenyi.json", encoding="utf-8"))
    wg = wy["groups"]; wyids = set(wg) if isinstance(wg, dict) else {x["id"] for x in wg}
    cfgd = f"{a.book_dir}/config"
    p = {}
    f = f"{cfgd}/book_defaults.yaml"
    if os.path.exists(f):
        y = yaml.safe_load(open(f, encoding="utf-8")) or {}
        p = y.get("params", y)
    near = (p.get("glyph_near") or {}).get("groups", {})
    gflow = {**(p.get("seed_admit") or {}), **(p.get("char_decide") or {})}.get("group_flow")      # 旧键、新键都认
    pc_file = None
    for k in ("config/groups/pair_clf.json",):
        if os.path.exists(f"{a.book_dir}/{k}"):
            pc_file = k
    pcs = set()
    if pc_file and os.path.exists(f"{a.book_dir}/{pc_file}"):
        pcs = set(json.load(open(f"{a.book_dir}/{pc_file}", encoding="utf-8")).get("pairs", {}))
    pending = {}
    if a.cls:
        for r in list(csv.reader(open(a.cls, encoding="utf-8"), delimiter="\t"))[1:]:
            pending[r[0]] = (int(r[2]), r[4])
    rows = []
    for g, d in v2.items():
        if g.startswith("p:") and g not in pending:
            continue
        h = d.get("handling", {}); ms = h.get("methods") or []
        chars = d.get("chars", [])
        pairs = [x for x in d.get("pairs", {})]
        miss = []
        pc_cov = (sum(1 for x in pairs if x in pcs or x[::-1] in pcs), len(pairs))
        if "pair_clf" in ms and pc_cov[0] < pc_cov[1] and pc_cov[1]:
            miss.append(f"pair_clf缺{pc_cov[1]-pc_cov[0]}/{pc_cov[1]}对")
        ids_ok = os.path.exists(f"{cfgd}/groups/ids/{g}.json") or os.path.exists(f"{a.cv}/config/groups/{g}/ids_bank.json")
        if any(m in IDS_M for m in ms) and not ids_ok:
            miss.append("缺ids模板")
        for m in ms:
            if m in SPECIAL3B:
                wired = any(m in (x.get("methods") or {}) and x.get("ref", k) == g for k, x in near.items())
                if not wired:
                    miss.append(f"3b未接{m}")
        if gflow is not None and g in v2 and not g.startswith("p:") and g not in gflow:
            miss.append("不在group_flow")
        if g in wyids:
            default = "文意（只按文意）"
        elif h.get("methods") == []:
            default = "文意/不做字形区分"
        else:
            default = "缺项部分→补模型前由人点/文意" if miss else "按登记方法全跑"
        n, cl = pending.get(g, ("", ""))
        rows.append([g, d.get("name", ""), d.get("type", ""), n, cl, ",".join(ms), "|".join(miss), default])
    rows.sort(key=lambda r: -(r[3] if isinstance(r[3], int) else -1))
    with open(a.out, "w", encoding="utf-8", newline="") as fo:
        w = csv.writer(fo, delimiter="\t")
        w.writerow(["组", "名", "类型", "现网待审格", "12-14分类", "登记方法", "缺项", "默认做法"])
        w.writerows(rows)
    n_skip = sum(1 for r in rows if r[7].startswith("缺项"))
    print(f"{len(rows)} 组，默认做法有缺项 {n_skip}；group_flow={'缺省' if gflow is None else len(gflow)}，书 3b 接线 {len(near)} 组，pair_clf {len(pcs)} 对")


main()
