#!/usr/bin/env python3
"""形近字组「设置与模型齐不齐」体检（只读中心库，不写）。2026-12-11 Agent。

为什么要有：字组的模型文件（数据目录 `config/groups/*`）和按对分类器的挂法（`glyph_match.stages.pair`）缺了不报错，
只是静默不跑：没有 book_prompt.json 又用不上自动取书名（cv ≥0.12.53 由 book_title 拼）→ 文意 L3 整组跳过；没写 stages.pair → pair_clf 文件在也不用。

按 cv 现行读法算「生效」的那一份（`core/book_config.py` 的 `data_roots`／`merge`），书层、组层都看：
- 文件：先找本书数据目录，没有同名文件再回落到所属配置组 `group-<组>`；整个文件盖过，不逐键合并。
- 参数：组配置 `config/group/vN.yaml`（N＝书 `groups.config` 钉的版本）垫底，书层逐键叠上去，写 null＝删键。
- 分类器文件：以生效的 `stages.pair.model` 为准；指向 `models/…` 的是 cv 仓里登记、按 sha 取回的共用模型，不要求数据目录里有。
- `group_decision.handling.*.methods` 仍只许写在书层（组层禁写）。
表里 ✓书／✓组／✓仓 表示这一项来自哪层（仓＝cv 仓 `models/`）。本脚本不查书钉的 cv 版本取不取得到那个模型文件。

用法：
  python3 near_groups_readiness.py --group wenyuange            # 该组全部书
  python3 near_groups_readiness.py --ws 988g89tszv 988g25ri0x    # 指定书
  python3 near_groups_readiness.py --group wenyuange --ref 988g3f0wsu --tsv out.tsv
退出码：0 全齐；1 有书缺「必备」项（见 REQUIRED）；2 连不上库。

要 PyYAML。令牌：GUJI_DATA_TOKEN_READ（或 GUJI_DATA_TOKEN）；地址 GUJI_DATA_URL（缺省 https://data.open-guji.com）。只发 SELECT。
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import ssl
import sys
import urllib.request

# 必备：缺了就是「这本书的字组没处理」。其余项只报。
REQUIRED = ("book_prompt", "l2_jys", "pair_clf", "stages_pair")
PAIR_CLF = "config/groups/pair_clf.json"      # stages.pair 没写 model 时 cv 的缺省路径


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


def _yaml(raw: str) -> dict:
    try:
        import yaml
    except ImportError:
        sys.exit("缺 PyYAML：pip install pyyaml")
    d = yaml.safe_load(raw or "") or {}
    return d if isinstance(d, dict) else {}


def merge(base: dict, over: dict) -> dict:
    """`params` 的叠法，同 cv `core/book_config.merge`：映射逐键递归，列表与标量整个替换，None 删键。"""
    out = dict(base or {})
    for k, v in (over or {}).items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out


def group_ref(defaults: dict) -> tuple[str, int] | None:
    """书层 `groups: {config: <组>@N}` → (组, N)；没入组或写法不对返回 None。"""
    g = defaults.get("groups")
    m = re.fullmatch(r"([a-z][a-z0-9_]*)@v?(\d+)", str((g or {}).get("config") or "").strip()) if isinstance(g, dict) else None
    return (m[1], int(m[2])) if m else None


def title_fallback(cv_pins: list | None) -> bool:
    """每一册钉的 cv 都会由书名自动填提示词（≥0.12.53）。没有册、没钉的按不会算。"""
    vs = [re.match(r"v?(\d+)\.(\d+)\.(\d+)", str(v or "")) for v in cv_pins or []]
    return bool(vs) and all(m and tuple(map(int, m.groups())) >= (0, 12, 53) for m in vs)


def evaluate(files: dict, defaults: dict, gfiles: dict | None = None, gconf: dict | None = None, vols_pair: int = 0,
             cv_pins: list | None = None) -> dict:
    """一本书生效的字组设置（纯计算，不联网）。`files`／`gfiles`＝书、组数据目录的 {路径: 内容}；`defaults`／`gconf`＝书层、组层配置。"""
    gfiles, gconf = gfiles or {}, gconf or {}
    eff = {**gfiles, **files}
    where = lambda p: "书" if p in files else ("组" if p in gfiles else "")  # noqa: E731
    bp, gp = defaults.get("params") or {}, gconf.get("params") or {}
    params = merge(gp, bp)
    out: dict = {"book_prompt": where("config/groups/book_prompt.json") or ("书名" if defaults.get("book_title") and title_fallback(cv_pins) else "")}
    for g in ("jys", "rm", "ry"):
        out[f"l2_{g}"] = where(f"config/groups/l2model/{g}.json")

    def pair_of(p):
        return (((p or {}).get("glyph_match") or {}).get("stages") or {}).get("pair")
    pair = pair_of(params)
    out["stages_pair"] = ("书" if pair_of(bp) else "组") if pair else (f"册{vols_pair}" if vols_pair else "")
    out["pair_final"] = bool(pair.get("final")) if isinstance(pair, dict) else False
    model = str((pair.get("model") if isinstance(pair, dict) else "") or PAIR_CLF)
    out["pair_model"] = model if pair else ""
    out["pair_clf"] = "仓" if pair and model.startswith("models/") else where(model)
    out["pairs"], out["sim"], out["n_pairs"] = "", "", 0
    if eff.get(model):
        try:
            d = json.loads(eff[model])
            out["n_pairs"] = len(d.get("pairs") or {})
            out["pairs"] = "".join(sorted(d.get("pairs") or {}, key=str))[:60] or "(空)"
            out["sim"] = d.get("sim_model") or ""
        except ValueError:
            out["pairs"] = "(读不了)"
    if out["pair_clf"] == "仓":
        out["sim"] = model            # 共用模型：同一路径即同一套嵌入
    out["near_mount"] = bool((params.get("glyph_near") or {}).get("groups"))
    out["family"] = sum(1 for k in eff if k.startswith("config/groups/family/"))
    out["attribution"] = where("config/groups/pair_attribution.yaml")
    out["n_files"], out["n_group_files"] = len(files), len(gfiles)
    out["missing"] = [k for k in REQUIRED if not out.get(k)]
    return out


def _groups_files(ws: str) -> dict:
    return {r[0]: r[1] for r in _q("select src_path, raw from files where ws=? and src_path like 'config/groups/%'", [ws])}


@functools.lru_cache(maxsize=None)
def _group_layer(name: str, ver: int) -> tuple[dict, dict, bool]:
    """→ (组数据目录里的 config/groups/*, 组配置 vN, 该版本在不在)。同组各书共用，只取一次。"""
    raw = _q("select raw from files where ws=? and src_path=?", [f"group-{name}", f"config/group/v{ver}.yaml"])
    conf, files = _yaml(raw[0][0]) if raw else {}, _groups_files(f"group-{name}")
    if conf.get("shared_models"):            # 组配置自带的那一套组共用模型：盖过组目录里的同名文件，仍低于书
        pre = f"config/group/models/v{conf['shared_models']}/"
        files.update({r[0][len(pre):]: r[1] for r in _q("select src_path, raw from files where ws=? and src_path like ?", [f"group-{name}", pre + "%"])})
    return files, conf, bool(raw)


def check(ws: str) -> dict:
    bd = (_q("select raw from files where ws=? and src_path='config/book_defaults.yaml'", [ws]) or [[""]])[0][0] or ""
    defaults = _yaml(bd)
    ref = group_ref(defaults)
    gfiles, gconf, found = _group_layer(*ref) if ref else ({}, {}, True)
    vols_pair = _q("select count(*) from books where ws=? and raw like '%stages%' and raw like '%pair%'", [ws])[0][0]
    out = {"ws": ws, "title": str(defaults.get("book_title") or ws)[:16], "group": f"{ref[0]}@{ref[1]}" if ref else ""}
    if not found:
        out["group"] += "(库里没有这版)"
    pins = [r[0] for r in _q("select substr(raw, instr(raw, 'cv_version:') + 11, 24) from books where ws=?", [ws])]
    pins = [(re.search(r"\d+\.\d+\.\d+", str(x or "").split("\n")[0]) or [""])[0] for x in pins]
    out.update(evaluate(_groups_files(ws), defaults, gfiles, gconf, vols_pair, pins))
    vols_near = _q("select count(*) from books where ws=? and raw like '%methods%' and raw like '%config/groups/%'", [ws])[0][0]
    out["near_mount"] = out["near_mount"] or vols_near > 0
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
    yn = lambda b: f"✓{b}" if isinstance(b, str) and b else ("✓" if b else "✗")  # noqa: E731
    print("ws\t书\t组\t文件数(书+组)\tbook_prompt\tl2(jys/rm/ry)\tpair_clf(对数)\tstages.pair\t3b挂方法\tfamily\t归属表" + ("\t嵌入同参照" if a.ref else ""))
    bad = 0
    for r in res:
        bad += bool(r["missing"])
        l2 = "/".join(yn(r[f"l2_{g}"]) for g in ("jys", "rm", "ry"))
        n = "—" if r["pair_clf"] == "仓" else r["n_pairs"]
        pair = yn(r["stages_pair"]) + ("·终判" if r["pair_final"] else "")
        line = [r["ws"], r["title"], r["group"] or "—", f"{r['n_files']}+{r['n_group_files']}", yn(r["book_prompt"]), l2,
                f"{yn(r['pair_clf'])}({n})", pair, yn(r["near_mount"]), str(r["family"]), yn(r["attribution"])]
        if a.ref:
            line.append("—" if not r["sim"] else yn(r["sim"] == ref_sim))
        print("\t".join(line))
    print(f"\n缺必备项（{'、'.join(REQUIRED)}）的书：{bad}/{len(res)}")
    if a.tsv:
        with open(a.tsv, "w", encoding="utf-8") as f:
            keys = ["ws", "title", "group", "n_files", "n_group_files", "book_prompt", "l2_jys", "l2_rm", "l2_ry", "pair_clf", "n_pairs", "sim",
                    "stages_pair", "pair_final", "pair_model", "near_mount", "family", "attribution", "pairs", "missing"]
            f.write("\t".join(keys) + "\n")
            for r in res:
                f.write("\t".join(str(r.get(k, "")) if k != "missing" else ",".join(r[k]) for k in keys) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
