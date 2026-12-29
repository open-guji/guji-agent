#!/usr/bin/env python3
"""形近字组与模型总表：哪些字组、在哪级定义、哪级有看图模型、怎么分 → `knowledge/形近字组/` 下的 md 与 tsv。

    python3 near_group_table.py --write     # 重新生成两份文件
    python3 near_group_table.py --check     # 只核对；和现行登记表、中心库配置对不上返回 1，并列出差别
    python3 near_group_table.py --write --cache DIR   # 用 DIR 里已拉好的各书配置，不再联网

要 open-guji-cv 与 guji-manager 能 import、`GUJI_DATA_TOKEN` 是中心库只读令牌（只读，不写库）。
字组、关系、模型档位、各书开关都从登记表、中心库现算；下面几张小表是代码里算不出来的说明文字，
出现没见过的模型文件时会报「没说明」，补上一行再生成。
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

OUT = Path(__file__).resolve().parents[1] / "knowledge" / "形近字组"
MD, TSV = OUT / "字组与模型总表.md", OUT / "字组总表.tsv"

#: 要看的书：库里的工作区号 → 书名。新书开工就加一行
BOOKS = {"988g89tszv": "漢書", "988g25ri0x": "後漢書", "988g44mdch": "三國志", "988g3f0wsu": "史記", "988g14m9dw": "宋書",
         "988g02jb4n": "晉書", "988g2xjmdl": "新唐書", "96mid1ogzk": "殿本", "988mhdsvsz": "康熙", "995ejelvk0": "全唐文",
         "99k3i35yww": "脉經", "98y4ks162q": "全上古文", "98y6h42f41": "朱楓林集"}
SERIES = "文渊阁系列"
#: 不训练、写在代码里的看图规则（cv `groups/`）
RULES = {"ts": "横画长短", "wm": "横画长短", "ss": "横画长短", "yr": "横画长短", "ry": "字框宽高比", "rr": "入人八随机森林", "zy": "千干于 笔画走向"}
#: 单本书里一组一个的模型：文件 → （字组，叫法）
SINGLE = {"995ejelvk0": {"rr_shape.json": ("rr", "入人八 刻形模型"), "wu_shape.json": ("wu", "嗚鳴 刻形模型"), "hou_shape.json": ("hou", "候𠋫 刻形模型"),
                         "pair_shape_dt.json": ("dt", "大太 刻形模型"), "pair_shape_wyu.json": ("wyu", "王玉 刻形模型"),
                         "pair_shape_yh.json": ("yh", "還遺 刻形模型"), "stroke_veto.json": ("zy", "千干 笔画反对票")}}
#: 殿本这个小网络的权重随 cv 仓走，不在书的 config/groups 里
SINGLE_CV = {"96mid1ogzk": {"guan": "宫官 图像小网络"}}
#: 不是看图模型的文件（频率、词表、提示词、护栏）
NOT_MODEL = {"pair_shape_zhy.json",                    # 史記：旧模型，书配置没有引用
             "pair_clf.json", "near_knn.json", "book_prompt.json", "char_cov_profile.json", "pair_attribution.yaml", "freq.json"}
HEAD = ["字", "关系", "在哪级定义", "看图模型在哪级", "怎么分", "全局模型", "文渊阁系列模型", "单本书模型", "文意怎么判", "系列或单本书的改写",
        "暂时统一成（到期日）", "组号", "类别", "哪些书开着这组的专门判法"]
ORDER = ["全局", "全局＋文渊阁系列", "全局＋单本书", "全局＋文渊阁系列＋单本书", "文渊阁系列", "文渊阁系列＋单本书", "单本书", "不看图：只按文意",
         "不看图：只按文意（宽高比把关）", "不用模型：只统一码位", "没有看图模型：靠本书字频", "没有看图模型：靠文意", "没有模型"]


def extract(ws: str, cache: Path) -> None:
    """一本书在中心库的现行配置 → cache/<ws>.json（跑在子进程里：解析器按环境变量认工作区，一进程只看一本）。"""
    from guji_manager import near_policy as NP
    home = cache / f"home_{ws}"
    home.mkdir(parents=True, exist_ok=True)
    vol = NP.central_snapshot(ws, home)
    with NP.book_env(home, ws):
        bv = NP.BookView(ws, vol)
        clf, find = bv.clf(), lambda sub, g: NP.find_file(f"config/groups/{sub}/{g}.json")[0]
        base = home / "main" / ws / "config/groups"
        files = [p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()]
        out = {"vol": vol, "files": sorted(files), "family": {
            p.name: json.loads(p.read_text(encoding="utf-8")).get("classes") or [] for p in (base / "family").glob("*.json")}, "groups": {},
               "clf": clf and {"src": clf["src"], "path": clf["model_path"], "final": clf["final"], "final_pairs": sorted(clf["final_pairs"]), "pairs": clf["pairs"], "context": sorted(clf["context"])},
               "off": sorted(set(NP._show(NP.origin(bv.layers, NP.ADMIT, "group_flow_exclude")[0]) or []))}
        for g in bv.reg.by_type("near", "variant"):
            if g.registered:
                out["groups"][g.id] = {"flow": g.id in bv.admit.group_flow, "ctx": NP._context_model(bv, g.id), "ids": find("ids", g.id),
                                       "knn": find("book_knn", g.id)}
    (cache / f"{ws}.json").write_text(json.dumps(out, ensure_ascii=False, default=str), encoding="utf-8")


def pull(cache: Path) -> None:
    def one(ws):
        return ws, subprocess.run([sys.executable, __file__, "--extract", ws, "--cache", str(cache)], capture_output=True, text=True)
    with cf.ThreadPoolExecutor(5) as ex:
        bad = [f"{BOOKS[ws]}：{r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.returncode}" for ws, r in ex.map(one, BOOKS) if r.returncode]
    if bad:
        raise SystemExit("✗ 这些书的配置没读到，不生成：\n  " + "\n  ".join(bad))


def build(cache: Path):
    """→ (明细行, 模型清单行, 提醒)。"""
    import open_guji_cv
    from open_guji_cv.groups import near_registry as NR
    cv = Path(open_guji_cv.__file__).resolve().parents[1]
    load = lambda p: json.loads((cv / p).read_text(encoding="utf-8"))
    reg, G = NR.load(), load("config/near_groups/v2.json")["groups"]
    PE, WE = load("config/provisional_expiry.json")["groups"], load("config/near_groups/wenyi.json")["groups"]
    B = {w: json.loads((cache / f"{w}.json").read_text(encoding="utf-8")) for w in BOOKS}
    key = lambda s: "".join(sorted(s))
    warn: list[str] = []

    series: dict[str, int] = {}
    ctx_only: set[str] = set()
    own: dict[str, dict[str, int]] = {}
    own_final: dict[str, bool | set] = {}         # 书里准不准这份分类器直接定字：全部准、全不准、只准这几对
    users: list[str] = []
    for w, n in BOOKS.items():
        c = B[w]["clf"]
        if not c:
            continue
        ctx_only |= {key(x) for x in c["context"]}
        d = {key(p): t for p, t in c["pairs"].items()}
        if c["path"].startswith("config/groups/"):
            own[n], own_final[n] = d, {key(x) for x in c["final_pairs"]} or c["final"]
        else:
            series = d
            users.append(n)
    ctx_only |= {key("己已"), key("己巳"), key("已巳")}

    single, idle = collections.defaultdict(list), collections.defaultdict(list)
    for w, n in BOOKS.items():
        for f in B[w]["files"]:
            top, _, rest = f.partition("/")
            if rest or f in NOT_MODEL or f.endswith(".calib.json"):
                continue
            elif f in SINGLE.get(w, {}):
                g, what = SINGLE[w][f]
                single[g].append(f"{n}：{what}")
            else:
                warn.append(f"{n}：{f} 没说明（脚本 SINGLE）")
        for cs in B[w]["family"].values():
            for g, x in G.items():
                if set(x["chars"]) <= set(cs):
                    idle[g].append(n)
        for g, what in SINGLE_CV.get(w, {}).items():
            single[g].append(f"{n}：{what}")

    def pairs(g):
        cs = list(reg.groups[g].chars)
        return [key(a + b) for i, a in enumerate(cs) for b in cs[i + 1:] if reg.groups[g].pair_type(a, b)]
    join = "、".join
    rows, known = [], set()
    for g, x in G.items():
        r, h, ms, ps, we = x.get("registry"), x["handling"], x.get("methods") or [], pairs(g), WE.get(g)
        known |= set(ps)
        per = {n: B[w]["groups"].get(g, {}) if r else {} for w, n in BOOKS.items()}
        mixed = bool(we and we["wenyi_kind"] == "mixed" and we["layer"] == "global")
        rel = {"near": "不同的字", "variant": "同字异体"}[x["type"]]
        if len({reg.groups[g].pair_type(*p) for p in ps}) > 1:
            rel = "不同的字，个别是异体"
        if mixed:
            rel = "不同的字，刻本混用"
        # 全局
        d = cv / r["config_dir"] if r and r.get("config_dir") else None
        gl = [n for f, n in (("ids_bank.json", "部件模板"), ("whole_bank.json", "整字模板"), ("unet.npz", "切部件小网络")) if d and (d / f).exists()]
        gl += [RULES[g]] if g in RULES else []
        is_img = bool(gl) and g not in ("zheng", "ry")
        # 系列
        t = collections.Counter(series[p] for p in ps if p in series)
        nw, s = sum(t.values()), ""
        if nw:
            s = "按对分类器" + ("" if len(ps) == 1 else f"（{nw}／{len(ps)} 对）") + "：" + (
                "可直接定字" if t[3] == nw else "只作证据" if not t[3] else f"{t[3]} 对可直接定字")
        # 单本书
        b = []
        for n, D in own.items():
            k = [p for p in ps if D.get(p) not in (None, 0, "context")]
            if k:
                sure = [p for p in k if D[p] == 3 and own_final[n] and (own_final[n] is True or p in own_final[n])]
                b.append(f"{n}：按对分类器" + ("" if len(ps) == 1 else f"（{len(k)}／{len(ps)} 对）") + ("，可直接定字" if len(sure) == len(k) else
                         f"，{len(sure)} 对可直接定字" if sure else "，只作证据"))
        b += single[g]
        if ib := [n for n, v in per.items() if v.get("ids") == "书"]:
            b.append(f"{join(ib)}：本书部件模板")
        if kb := [n for n, v in per.items() if v.get("knn") == "书"]:
            b.append(f"{join(kb)}：本书刻例近邻")
        dead = [f"{join(idle[g])}：多字分类器（文件在，没有代码在读）"] if idle[g] else []
        # 文意
        c = ""
        if "ctx" in ms:
            sm = [n for w, n in BOOKS.items() if f"l2model/{g}.json" in B[w]["files"]]
            tb = [n for w, n in BOOKS.items() if f"l2/{g}.json" in B[w]["files"]]
            c = "全局规则" + (f"→小模型（{join(sm)}）" if sm else "") + "→大模型" * any((v.get("ctx") or {}).get("llm") for v in per.values())
            c += f"；{join(tb)}另有词语对照表" if tb else ""
        elif h.get("context"):
            c = "只出证据，由通用文意判字核对"
        if mixed:
            c = (c + "；" if "ctx" in ms else "") + "只按文意定，不看图"
        # 归到哪一级、怎么分
        lv = [n for n, f in (("全局", is_img), (SERIES, nw), ("单本书", b)) if f]
        if g == "ry":
            look = "不看图：只按文意（宽高比把关）"
        elif lv:
            look = "＋".join(lv)
        elif ms == ["codepoint"]:
            look = "不用模型：只统一码位"
        elif mixed or not h["methods"]:
            look = "不看图：只按文意"
        else:
            look = "没有看图模型：靠文意" if "ctx" in ms else "没有看图模型：靠本书字频" if "freq" in ms else "没有模型"
        bt, how = "；".join(b), []
        if g == "ry":
            how = ["文意判", "用字框宽高比把关"]
        elif ms == ["codepoint"]:
            how = ["同一个字的不同编码，直接统一成标准写法"]
        else:
            how += ["先按本书字频"] if "freq" in ms else []
            how += (["拿部件和刻例模板比"] + ([f"再看{RULES[g]}"] if g in RULES else []) if "部件模板" in gl else ["量笔画或字框"]) if is_img else []
            how += ["两字各取刻例训一个二选一分类器"] if nw or "按对分类器" in bt else []
            how += ["找本书最像的刻例"] if "近邻" in bt else []
            how += ["单书专用图像模型"] if any(q in bt for q in ("刻形模型", "小网络", "反对票")) else []
            how += ["文意判"] if "ctx" in ms else []
            if not how:
                how = ["只按文意判，不看图"] if look.startswith("不看图") else [
                    "只登记为易混字，没有专门判法；靠字形库、整理本" + ("、文意" if h.get("context") else "") + "，拿不准待审"]
        if g == "zheng":
            gl = ["部件模板（文件在，没有启用）"]
        ov = [f"组内再拆 {len(x['subgroups'])} 个小组"] if x.get("subgroups") else []
        offs = [n for w, n in BOOKS.items() if g in B[w]["off"]]
        ov += [f"{join(offs)}：关掉本组第四步判法"] if offs else []
        fl = [n for n, v in per.items() if v.get("flow")]
        f = "" if not r else f"{len(BOOKS)} 部都开" if len(fl) == len(BOOKS) else "都没开" if not fl else (
            f"除 {join(n for n in BOOKS.values() if n not in fl)} 外都开" if len(fl) > 7 else join(fl))
        pe = PE.get(g)
        rows.append(["".join(x["chars"]), rel, "全局登记表", look, "；".join(how), "、".join(gl) if g != "ry" else "字框宽高比（只把关）", s,
                     "；".join(b + dead), c, "；".join(ov), f"{pe['to']}（到 {pe['expires']}）" if pe else "", g if r else "",
                     "字组（有专门判法）" if r else "单对", f])
    loose: dict[str, list[str]] = collections.defaultdict(list)
    for n, D in ((SERIES, series), *own.items()):
        for p, t in D.items():
            if p not in known and p not in ctx_only:
                loose[p].append(n)
    for p, ns in sorted(loose.items()):
        lv = ([SERIES] if SERIES in ns else []) + (["单本书"] if set(ns) - {SERIES} else [])
        rows.append([p, "未登记，关系没定", "未登记，只在分类器里", "＋".join(lv), "两字各取刻例训一个二选一分类器", "", "", "、".join(ns), "", "", "", "", "单对", ""])
        warn.append(f"「{p}」在{join(ns)}的分类器里，但没进全局登记表")
    if miss := {r[3] for r in rows} - set(ORDER):
        warn.append(f"总表归类出现新情况：{miss}（脚本 ORDER）")
    rows.sort(key=lambda r: (r[2] != "全局登记表", r[12] == "单对", ORDER.index(r[3]) if r[3] in ORDER else 99, r[0]))

    # 模型清单
    has = lambda col, w: [r for r in rows if w in r[col] and "没有启用" not in r[col]]
    ex = lambda rs, n=6: "、".join(r[0][:4] for r in rs[:n]) + (f" 等 {len(rs)} 组" if len(rs) > n else "")
    fin = sum(1 for p, t in series.items() if t == 3)
    M = [["全局", "部件模板", f"{len(has(5, '部件模板'))} 组", "切出有差别的部件，和殿本刻例的模板比谁更像"],
         ["全局", "整字模板", ex(has(5, "整字模板")), "整字和模板比，要与部件模板判得一样才给字"],
         ["全局", "切部件小网络", ex(has(5, "切部件小网络")), "先用小网络把部件切准，再和模板比"],
         ["全局", "入人八随机森林", "入人八", "看笔画形状三选一，用殿本刻例训"],
         ["全局", "笔画和字框规则", ex([r for r in rows if r[11] in RULES and r[11] != "rr"]), "量横画长短、笔画走向或字框宽高比，不是训练出来的"],
         ["全局", "文意规则和大模型提问", f"{len(has(8, '全局规则'))} 组", "先查固定词语规则，再问大模型；不看图"],
         [SERIES, "按对分类器", f"{len(series)} 对", f"每对字各取刻例训一个二选一分类器；{fin} 对可直接定字，{len(series) - fin} 对只作证据。在用：{join(users)}"]]
    BM = []
    for n, D in own.items():
        BM.append([n, "按对分类器", f"{sum(1 for t in D.values() if t not in (0, 'context'))} 对",
                   "同系列的做法，用本书刻例训；" + ("书里设成只作证据" if not own_final[n] else "书里准它对有把握的字直接定字")])
    for w, n in BOOKS.items():
        for col, what, how in (("ids", "本书部件模板", "同全局部件模板，换成本书刻例"), ("knn", "本书刻例近邻", "找本书里最像的几个刻例，看它们是什么字")):
            if gs := [g for g, v in B[w]["groups"].items() if v[col] == "书"]:
                BM.append([n, what, ex([["".join(G[g]["chars"])] for g in gs]), how])
        if ss := [q.split("：")[1] for v in single.values() for q in v if q.startswith(n + "：")]:
            BM.append([n, "单组图像模型", join(ss), "每组单独训练或单独写的规则"])
        if fs := [f[8:-5] for f in B[w]["files"] if f.startswith("l2model/")]:
            BM.append([n, "文意小模型", join("".join(G[g]["chars"]) for g in fs if g in G), "按上下文给每个字打分"])
        if k := sum(f.startswith("family/") for f in B[w]["files"]):
            BM.append([n, "多字分类器", f"{k} 个文件", "文件在，没有代码在读"])
    same = collections.defaultdict(list)
    for n, *rest in BM:
        same[tuple(rest)].append(n)
    M += sorted([f"单本书：{join(ns)}", *rest] for rest, ns in same.items())
    return rows, M, sorted(set(warn))


def render(rows, M, cv_ver: str) -> tuple[str, str]:
    """→ (md, tsv)。"""
    cell = lambda v: str(v).replace("|", "\\|") or "—"
    tab = lambda head, body: "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(cell, r)) + " |" for r in body])
    kinds = ["字组（有专门判法）", "单对"]
    n = collections.Counter((r[3], r[12]) for r in rows)
    looks = [k for k in ORDER if any(n[k, c] for c in kinds)]
    tot = [[k] + [n[k, c] for c in kinds] + [sum(n[k, c] for c in kinds)] for k in looks]
    tot.append(["合计"] + [sum(r[i] for r in tot) for i in (1, 2, 3)])
    rel = collections.Counter(r[1] for r in rows)
    lvl = {k: sum(k in r[3].split("＋") for r in rows) for k in ("全局", SERIES, "单本书")}
    now = dt.datetime.now(ZoneInfo("America/Los_Angeles"))
    out = f"""---
step: 2d, 3a, 4a
applies_to: all
updated: {now:%Y-%m-%d}
source: 脚本 plugins/guji/scripts/near_group_table.py 按 cv 登记表和中心库各书现行配置生成
---

# 字组与模型总表

> **脚本生成，不要手改。**重新生成：`python3 plugins/guji/scripts/near_group_table.py --write`。
> {STAMP}{now:%Y-%m-%d %H:%M} PST，cv {cv_ver}，看了 {len(BOOKS)} 部书（{"、".join(BOOKS.values())}）在中心库的现行配置。
> 逐条明细（含全部单对）在 [字组总表.tsv](字组总表.tsv)；分层和读法的道理看[总览](总览.md)。

## 汇总

一共 {len(rows):,} 组，全部{"在全局登记表里定义" if all(r[2] == "全局登记表" for r in rows) else "要在全局登记表里定义，有几组还没登记，见 tsv"}：{"；".join(f"{k} {v}" for k, v in rel.most_common())}。
有看图模型的：全局 {lvl["全局"]} 组，{SERIES} {lvl[SERIES]} 组，单本书 {lvl["单本书"]} 组（同一组可以几级都有）。

{tab(["看图模型在哪级", "字组（有专门判法）", "单对", "合计"], tot)}

- **全局**：放在 cv 仓，所有书都用，模板取自殿本刻例。
- **{SERIES}**：由系列配置挂上，系列里的书共用一份。
- **单本书**：只在那一部书的数据里。
- **没有模型**：只登记为易混，靠字形库和整理本（不同的字再加文意），拿不准待审。

## 模型清单

{tab(["在哪级", "模型", "管哪些字", "怎么分"], M)}

## 有专门判法的字组

{tab(["字", "组号", "关系", "看图模型在哪级", "怎么分", "文意怎么判", "哪些书开着"], [[r[0], r[11], r[1], r[3], r[4], r[8], r[13]] for r in rows if r[12] != "单对"])}
"""
    tsv = "\n".join("\t".join(str(v).replace("\t", " ") for v in r) for r in [HEAD] + rows) + "\n"
    return out, tsv


STAMP = "生成时间："


def body(s: str) -> list[str]:
    return [x for x in s.splitlines() if STAMP not in x and not x.startswith("updated: ")]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cache", type=Path, help="各书配置的缓存目录；已有全部书就不联网")
    ap.add_argument("--extract", metavar="工作区号", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.extract:
        extract(a.extract, a.cache)
        return 0
    if a.write == a.check:
        ap.error("--write 和 --check 选一个")
    with tempfile.TemporaryDirectory() as tmp:
        cache = a.cache or Path(tmp)
        cache.mkdir(parents=True, exist_ok=True)
        if not all((cache / f"{w}.json").exists() for w in BOOKS):
            pull(cache)
        rows, M, warn = build(cache)
    import open_guji_cv
    ver = re.search(r'^version = "(.+?)"', (Path(open_guji_cv.__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1]
    new = render(rows, M, ver + " 之后的开发版" if "[未发版]\n\n-" in (Path(open_guji_cv.__file__).resolve().parents[1] / "CHANGELOG.md").read_text(encoding="utf-8") else ver)
    for w in warn:
        print("提醒：" + w)
    if a.write:
        for p, s in zip((MD, TSV), new):
            p.write_text(s, encoding="utf-8")
        print(f"已写 {MD.name}、{TSV.name}：{len(rows)} 组")
        return 0
    bad = 0
    for p, s in zip((MD, TSV), new):
        old, cur = body(p.read_text(encoding="utf-8")) if p.exists() else [], body(s)
        gone, add = [x for x in old if x not in set(cur)], [x for x in cur if x not in set(old)]
        if gone or add:
            bad = 1
            print(f"✗ {p.name} 过期：{len(gone)} 行不再成立，{len(add)} 行是新的")
            for m, xs in (("-", gone), ("+", add)):
                print("\n".join(f"  {m} {x[:160]}" for x in xs[:15]))
    print("总表与现行登记表、配置一致" if not bad else "重新生成：--write")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
