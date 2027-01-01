#!/usr/bin/env python3
"""Book-agnostic accuracy comparison report generator for Open-Guji.

Compares `book-text` default/*.char.json against one or more reference corpora
(directory of *.md volume files or a single *.txt file split by volume headings),
classifies single-character substitutions into 4 mutually exclusive categories:
  1. TYPO_OR_TEXT_DIFF (错字候选 / 文意错)
  2. JI_YI_SI          (己 / 已 / 巳 互换)
  3. VARIANT           (Unihan + OpenCC + woodblock + book ledger)
  4. UNICODE_MISSING   (placeholders □/〓/▣, PUA, unmatched Ext B-G)

Optionally runs symmetric 3/4-gram consensus error check when >= 2 refs are given,
and renders a clean, shareable Markdown report from `references/report-template.md`.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# Covers BMP + Ext A-J (through Unicode 17.0 Ext-J U+323B0-U+33479) + PUA + placeholders
CJK_RE = re.compile(r"[\u3400-\u9fff\uF900-\uFAFF\U00020000-\U0003347f\ue000-\uf8ff□〓▣]")
PLACEHOLDERS = {"□", "〓", "▣"}
JI_YI_SI = {"己", "已", "巳"}

# Verified semantic pairs that must NEVER be treated as variants
DEFAULT_NON_VARIANTS = {
    frozenset(("傳", "傅")),
    frozenset(("曰", "日")),
    frozenset(("入", "人")),
    frozenset(("土", "士")),
    frozenset(("末", "未")),
    frozenset(("宮", "官")),
    frozenset(("宫", "官")),
    frozenset(("間", "問")),
    frozenset(("剌", "刺")),
    frozenset(("予", "子")),
    frozenset(("已", "己")),
    frozenset(("已", "巳")),
    frozenset(("己", "巳")),
}

# Common woodblock / CJK compatibility variants often omitted from Unihan
WOODBLOCK_VARIANTS = [
    ("卷", "巻"), ("徴", "徵"), ("㝷", "尋"), ("𡬶", "尋"), ("𡬶", "㝷"),
    ("每", "毎"), ("渉", "涉"), ("會", "㑹"), ("䇿", "策"), ("歩", "步"),
    ("增", "増"), ("鳳", "鳯"), ("濂", "濓"), ("廉", "亷"), ("寇", "冦"),
    ("靑", "青"), ("淸", "清"), ("㕘", "叅"), ("微", "㣲"), ("祖", "袓"),
    ("搜", "捜"), ("䧟", "陷"), ("鄕", "鄉"), ("黃", "黄"), ("寶", "寳"),
    ("別", "别"), ("刊", "刋"), ("晚", "晩"), ("緒", "緖"), ("刪", "删"),
    ("出", "岀"), ("宮", "宫"), ("虛", "虚"), ("橫", "横"), ("類", "𩔖"),
    ("𠮓", "變"), ("𥨥", "竄"), ("𨽾", "𨽻"), ("𨽾", "隷"), ("𢑱", "彛"),
    ("𡚱", "妃"), ("𤰞", "卑"), ("𤼵", "發"), ("𫎇", "䝉"), ("獲", "𫉬"),
]


def is_pua(ch: str) -> bool:
    cp = ord(ch)
    return 0xE000 <= cp <= 0xF8FF or cp >= 0xF0000


def is_ext(ch: str) -> bool:
    return ord(ch) >= 0x20000


def load_opencc() -> list[Any]:
    try:
        from opencc import OpenCC  # type: ignore
    except Exception:
        return []
    out = []
    for cfg in ("t2s", "s2t", "t2tw", "t2hk"):
        try:
            out.append(OpenCC(cfg))
        except Exception:
            pass
    return out


def build_variant_graph(
    unihan_path: Path | None,
    ledger_path: Path | None,
    non_var_path: Path | None,
    extra_var_path: Path | None,
) -> tuple[dict[str, set[str]], set[frozenset[str]]]:
    non_vars = set(DEFAULT_NON_VARIANTS)
    if non_var_path and non_var_path.exists():
        raw = json.loads(non_var_path.read_text(encoding="utf-8"))
        for pair in raw if isinstance(raw, list) else raw.get("pairs", []):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                non_vars.add(frozenset((pair[0], pair[1])))
            elif isinstance(pair, str) and len(pair) == 2:
                non_vars.add(frozenset((pair[0], pair[1])))

    adj: dict[str, set[str]] = defaultdict(set)

    def add_edge(a: str, b: str) -> None:
        if not a or not b or a == b:
            return
        if frozenset((a, b)) in non_vars:
            return
        adj[a].add(b)
        adj[b].add(a)

    for a, b in WOODBLOCK_VARIANTS:
        add_edge(a, b)

    if unihan_path and unihan_path.exists():
        for line in unihan_path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3 or not parts[0].startswith("U+"):
                continue
            a = chr(int(parts[0][2:], 16))
            for tok in parts[2].split():
                cp_s = tok.split("<")[0]
                if cp_s.startswith("U+"):
                    try:
                        b = chr(int(cp_s[2:], 16))
                        add_edge(a, b)
                    except ValueError:
                        pass

    if ledger_path and ledger_path.exists():
        data = json.loads(ledger_path.read_text(encoding="utf-8"))
        groups = data.get("groups", data) if isinstance(data, dict) else data
        if isinstance(groups, dict):
            for k, v in groups.items():
                chars = list(k) if len(k) > 1 else []
                if isinstance(v, dict):
                    for key in ("members", "variants", "forms", "chars"):
                        vals = v.get(key)
                        if isinstance(vals, list):
                            chars.extend(x for x in vals if isinstance(x, str) and len(x) == 1)
                for i in range(len(chars)):
                    for j in range(i + 1, len(chars)):
                        add_edge(chars[i], chars[j])

    if extra_var_path and extra_var_path.exists():
        raw = json.loads(extra_var_path.read_text(encoding="utf-8"))
        for pair in raw if isinstance(raw, list) else raw.get("pairs", []):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                add_edge(pair[0], pair[1])
            elif isinstance(pair, str) and len(pair) == 2:
                add_edge(pair[0], pair[1])

    return adj, non_vars


def are_variants(a: str, b: str, adj: dict[str, set[str]], non_vars: set[frozenset[str]], ccs: list[Any]) -> bool:
    if frozenset((a, b)) in non_vars:
        return False
    if b in adj.get(a, ()):
        return True
    if adj.get(a, set()) & adj.get(b, set()):
        return True
    for cc in ccs:
        ca, cb = cc.convert(a), cc.convert(b)
        if ca == b or cb == a or (ca and ca == cb):
            return True
    return False


def load_book_default(book_dir: Path) -> tuple[dict[str, str], dict[str, list[str]]]:
    vols: dict[str, str] = {}
    addrs: dict[str, list[str]] = {}
    for p in sorted(book_dir.glob("*.char.json")):
        vol = p.stem.split(".")[0].zfill(2)
        d = json.loads(p.read_text(encoding="utf-8"))
        chars: list[str] = []
        vol_addrs: list[str] = []
        for pg in d.get("pages") or []:
            for col in pg.get("columns") or []:
                for c in col.get("cells") or []:
                    ch = c.get("c") or c.get("char") or ""
                    if ch and CJK_RE.fullmatch(ch[0]):
                        chars.append(ch[0])
                        vol_addrs.append(f"{vol}:{c.get('a', '')}")
        vols[vol] = "".join(chars)
        addrs[vol] = vol_addrs
    return vols, addrs


_ADDR_ROW_RE = re.compile(r"^([^:]+:\d+:\d+):(\d+)([ab]?)$")


def detect_skipped_slot(prev_addr: str, next_addr: str) -> str:
    """Detect whether prev_addr and next_addr sit in the same column with a skipped row slot."""
    if not prev_addr or not next_addr:
        return ""
    m1 = _ADDR_ROW_RE.match(prev_addr)
    m2 = _ADDR_ROW_RE.match(next_addr)
    if not m1 or not m2 or m1.group(1) != m2.group(1):
        return ""
    r1, r2 = int(m1.group(2)), int(m2.group(2))
    if r2 - r1 == 2:
        return f"{m1.group(1)}:{r1 + 1}"
    if r2 - r1 > 2:
        return f"{m1.group(1)}:{r1 + 1}..{r2 - 1}"
    return ""


def load_ref_dir(ref_dir: Path, vol_keys: list[str]) -> dict[str, str]:
    md_files = sorted(ref_dir.glob("*.md"))
    by_num: dict[int, Path] = {}
    for p in md_files:
        m = re.search(r"(\d+)", p.stem)
        if m:
            by_num[int(m.group(1))] = p
    vols: dict[str, str] = {}
    for vk in vol_keys:
        p = by_num.get(int(vk))
        if not p:
            continue
        lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if not ln.startswith("## ")]
        vols[vk] = "".join(CJK_RE.findall("\n".join(lines)))
    return vols


def load_ref_txt(ref_file: Path, def_vols: dict[str, str]) -> dict[str, str]:
    """Best-effort split of a single plain-text file by aligning volume headings or prefix anchors."""
    txt = ref_file.read_text(encoding="utf-8")
    clean = "".join(CJK_RE.findall(txt))
    keys = sorted(def_vols.keys(), key=lambda x: int(x))
    vols: dict[str, str] = {}
    pos = 0
    for idx, vk in enumerate(keys):
        dv = def_vols[vk]
        if not dv:
            continue
        anchor = dv[: min(24, len(dv))]
        found = clean.find(anchor, pos)
        if found < 0:
            anchor = dv[min(10, len(dv)) : min(34, len(dv))]
            found = clean.find(anchor, pos)
            if found >= 0:
                found = max(pos, found - 10)
        if found < 0:
            found = pos
        if idx + 1 < len(keys):
            ndv = def_vols[keys[idx + 1]]
            nfound = clean.find(ndv[: min(24, len(ndv))], found + int(len(dv) * 0.90))
            if nfound < 0:
                nfound = found + len(dv)
        else:
            nfound = len(clean)
        vols[vk] = clean[found:nfound]
        pos = nfound
    return vols


def jys_dist(vols: dict[str, str]) -> dict[str, int]:
    c = Counter()
    for t in vols.values():
        for ch in JI_YI_SI:
            c[ch] += t.count(ch)
    return {ch: int(c[ch]) for ch in ("己", "已", "巳")}


def compare_edition(
    name: str,
    def_vols: dict[str, str],
    def_addrs: dict[str, list[str]],
    ref_vols: dict[str, str],
    adj: dict[str, set[str]],
    non_vars: set[frozenset[str]],
    ccs: list[Any],
    max_indel_items: int = 50,
) -> tuple[dict[str, Any], dict[tuple[str, int], tuple[str, str, str]], dict[str, dict[tuple[str, int, int], dict[str, Any]]]]:
    cats = Counter()
    jys_pairs = Counter()
    typo_pairs = Counter()
    var_pairs = Counter()
    uni_pairs = Counter()
    del_1 = ins_1 = multi_rep = del_multi = ins_multi = 0
    equal_total = def_total = ref_total = 0
    diff_map: dict[tuple[str, int], tuple[str, str, str]] = {}
    indel_maps: dict[str, dict[tuple[str, int, int], dict[str, Any]]] = {
        "ins_1": {},
        "del_1": {},
        "multi_rep": {},
    }

    common = sorted(set(def_vols) & set(ref_vols), key=lambda x: int(x))
    for vk in common:
        a, b = def_vols[vk], ref_vols[vk]
        va = def_addrs[vk]
        def_total += len(a)
        ref_total += len(b)
        sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                equal_total += i2 - i1
            elif tag == "delete":
                ln = i2 - i1
                if ln == 1:
                    del_1 += 1
                    addr = va[i1] if i1 < len(va) else ""
                    indel_maps["del_1"][(vk, i1, i2)] = {
                        "vol": vk,
                        "addr": addr,
                        "def_text": a[i1:i2],
                        "ref_text": "",
                        "ctx_def": f"{a[max(0, i1 - 5):i1]}[{a[i1:i2]}]{a[i2:min(len(a), i2 + 5)]}",
                        "ctx_ref": f"{b[max(0, j1 - 5):j1]}[]{b[j2:min(len(b), j2 + 5)]}",
                        "skipped_slot": "",
                    }
                else:
                    del_multi += ln
            elif tag == "insert":
                ln = j2 - j1
                if ln == 1:
                    ins_1 += 1
                    prev_addr = va[i1 - 1] if i1 > 0 else ""
                    next_addr = va[i1] if i1 < len(va) else ""
                    skipped = detect_skipped_slot(prev_addr, next_addr)
                    indel_maps["ins_1"][(vk, i1, i2)] = {
                        "vol": vk,
                        "addr": next_addr or prev_addr,
                        "prev_addr": prev_addr,
                        "next_addr": next_addr,
                        "def_text": "",
                        "ref_text": b[j1:j2],
                        "ctx_def": f"{a[max(0, i1 - 5):i1]}|{a[i1:min(len(a), i1 + 5)]}",
                        "ctx_ref": f"{b[max(0, j1 - 5):j1]}[{b[j1:j2]}]{b[j2:min(len(b), j2 + 5)]}",
                        "skipped_slot": skipped,
                    }
                else:
                    ins_multi += ln
            elif tag == "replace":
                if (i2 - i1) == (j2 - j1):
                    for k in range(i2 - i1):
                        ca, cb = a[i1 + k], b[j1 + k]
                        if ca in JI_YI_SI and cb in JI_YI_SI:
                            cats["JI_YI_SI"] += 1
                            jys_pairs[f"{ca}->{cb}"] += 1
                        elif ca in PLACEHOLDERS or cb in PLACEHOLDERS or is_pua(ca) or is_pua(cb):
                            cats["UNICODE_MISSING"] += 1
                            uni_pairs[f"{ca}->{cb}"] += 1
                        elif are_variants(ca, cb, adj, non_vars, ccs):
                            cats["VARIANT"] += 1
                            var_pairs[f"{ca}->{cb}"] += 1
                        elif is_ext(ca) or is_ext(cb):
                            cats["UNICODE_MISSING"] += 1
                            uni_pairs[f"{ca}->{cb}"] += 1
                        else:
                            cats["TYPO_OR_TEXT_DIFF"] += 1
                            typo_pairs[f"{ca}->{cb}"] += 1
                            diff_map[(vk, i1 + k)] = (ca, cb, a[max(0, i1 + k - 2) : min(len(a), i1 + k + 3)])
                else:
                    multi_rep += 1
                    addr = va[i1] if i1 < len(va) else ""
                    indel_maps["multi_rep"][(vk, i1, i2)] = {
                        "vol": vk,
                        "addr": addr,
                        "def_text": a[i1:i2],
                        "ref_text": b[j1:j2],
                        "ctx_def": f"{a[max(0, i1 - 4):i1]}[{a[i1:i2]}]{a[i2:min(len(a), i2 + 4)]}",
                        "ctx_ref": f"{b[max(0, j1 - 4):j1]}[{b[j1:j2]}]{b[j2:min(len(b), j2 + 4)]}",
                        "skipped_slot": "",
                    }

    # Prioritize skipped-slot ins_1 hits first when storing capped sample lists
    ins_1_sorted = sorted(
        indel_maps["ins_1"].values(),
        key=lambda x: (0 if x["skipped_slot"] else 1, int(x["vol"]), x["addr"]),
    )
    del_1_sorted = list(indel_maps["del_1"].values())
    multi_sorted = list(indel_maps["multi_rep"].values())

    subs = sum(cats.values())
    res = {
        "name": name,
        "vols_compared": len(common),
        "total_def_chars": def_total,
        "total_ref_chars": ref_total,
        "exact_equal_chars": equal_total,
        "exact_match_rate": round(equal_total / def_total, 6) if def_total else 0.0,
        "substitutions_total": subs,
        "categories": dict(cats),
        "jys_dist": jys_dist(ref_vols),
        "del_1": del_1,
        "ins_1": ins_1,
        "multi_rep": multi_rep,
        "del_multi": del_multi,
        "ins_multi": ins_multi,
        "top_ji_yi_si": [{"pair": k, "count": v} for k, v in jys_pairs.most_common(10)],
        "top_variant_pairs": [{"pair": k, "count": v} for k, v in var_pairs.most_common(20)],
        "top_unicode_missing": [{"pair": k, "count": v} for k, v in uni_pairs.most_common(15)],
        "top_typo_pairs": [{"pair": k, "count": v} for k, v in typo_pairs.most_common(20)],
        "ins_1_items": ins_1_sorted[:max_indel_items],
        "del_1_items": del_1_sorted[:max_indel_items],
        "multi_rep_items": multi_sorted[:max_indel_items],
    }
    return res, diff_map, indel_maps


def build_indel_consensus(
    ref_names: list[str],
    indel_maps_list: list[dict[str, dict[tuple[str, int, int], dict[str, Any]]]],
    max_items: int = 50,
) -> dict[str, Any]:
    """Find non-1-to-1 discrepancies (ins_1, del_1, multi_rep) corroborated by >=2 refs,
    plus any single-ref ins_1 items adjacent to a skipped column slot in book-text."""
    out: dict[str, Any] = {}
    for kind in ("ins_1", "del_1", "multi_rep"):
        by_key: dict[tuple[str, int, int], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
        for rname, imap in zip(ref_names, indel_maps_list):
            for key, item in imap[kind].items():
                by_key[key].append((rname, item))

        exact_consensus: list[dict[str, Any]] = []
        same_pos_diff_text: list[dict[str, Any]] = []
        skipped_slot_single: list[dict[str, Any]] = []

        for key, hits in by_key.items():
            first_item = hits[0][1]
            texts = [h[1]["ref_text"] for h in hits]
            refs = [h[0] for h in hits]
            entry = {
                "vol": first_item["vol"],
                "addr": first_item["addr"],
                "skipped_slot": first_item.get("skipped_slot", ""),
                "def_text": first_item["def_text"],
                "ref_texts": dict(zip(refs, texts)),
                "ctx_def": first_item["ctx_def"],
                "ctx_ref": first_item["ctx_ref"],
                "refs_count": len(hits),
            }
            if len(hits) >= 2:
                if len(set(texts)) == 1:
                    exact_consensus.append(entry)
                else:
                    same_pos_diff_text.append(entry)
            elif kind == "ins_1" and first_item.get("skipped_slot"):
                skipped_slot_single.append(entry)

        exact_consensus.sort(key=lambda x: (0 if x["skipped_slot"] else 1, -x["refs_count"], int(x["vol"]), x["addr"]))
        same_pos_diff_text.sort(key=lambda x: (0 if x["skipped_slot"] else 1, int(x["vol"]), x["addr"]))
        skipped_slot_single.sort(key=lambda x: (int(x["vol"]), x["addr"]))

        out[kind] = {
            "exact_consensus_total": len(exact_consensus),
            "exact_consensus_items": exact_consensus[:max_items],
            "same_pos_diff_text_total": len(same_pos_diff_text),
            "same_pos_diff_text_items": same_pos_diff_text[:max_items],
        }
        if kind == "ins_1":
            out[kind]["skipped_slot_single_total"] = len(skipped_slot_single)
            out[kind]["skipped_slot_single_items"] = skipped_slot_single[:max_items]
    return out


def ngram_consensus_check(def_vols: dict[str, str], diff_maps: list[dict[tuple[str, int], tuple[str, str, str]]]) -> dict[str, Any]:
    common_keys = set(diff_maps[0].keys())
    for dm in diff_maps[1:]:
        common_keys &= set(dm.keys())
    consensus = [
        (vk, idx, diff_maps[0][(vk, idx)][0], diff_maps[0][(vk, idx)][1])
        for (vk, idx) in common_keys
        if len({dm[(vk, idx)][1] for dm in diff_maps}) == 1
    ]
    g4 = Counter()
    for t in def_vols.values():
        for i in range(len(t) - 3):
            g4[t[i : i + 4]] += 1

    strict_def = strict_ref = loose_def = loose_ref = 0
    for vk, idx, ca, cb in consensus:
        t = def_vols[vk]
        # Sum 4-grams covering position idx
        def_score = sum(g4[t[s : s + 4]] for s in range(max(0, idx - 3), min(len(t) - 3, idx + 1)))
        alt = t[max(0, idx - 3) : idx] + cb + t[idx + 1 : min(len(t), idx + 4)]
        pos = min(3, idx)
        ref_score = sum(g4[alt[s : s + 4]] for s in range(max(0, pos - 3), min(len(alt) - 3, pos + 1)))
        if def_score <= 6 and ref_score >= 12 and ref_score >= 3.0 * max(1, def_score):
            strict_def += 1
        elif ref_score <= 6 and def_score >= 12 and def_score >= 3.0 * max(1, ref_score):
            strict_ref += 1
        if def_score <= 8 and (ref_score - def_score) >= 5 and ref_score >= 2.0 * max(1, def_score):
            loose_def += 1
        elif ref_score <= 8 and (def_score - ref_score) >= 5 and def_score >= 2.0 * max(1, ref_score):
            loose_ref += 1
    return {
        "consensus_total": len(consensus),
        "strict_def_suspect": strict_def,
        "strict_ref_suspect": strict_ref,
        "loose_def_suspect": loose_def,
        "loose_ref_suspect": loose_ref,
    }


def fmt_pct(num: int, den: int) -> str:
    return f"{num / den * 100:.2f}%" if den else "0.00%"


def _fmt_ref_texts(ref_texts: dict[str, str]) -> str:
    vals = set(ref_texts.values())
    if len(vals) == 1:
        v = next(iter(vals))
        return f"`{v}`" if v else "（空）"
    return " / ".join(f"{k}: `{v}`" for k, v in ref_texts.items())


def render_indel_consensus_md(indel_cons: dict[str, Any] | None, ref_count: int) -> str:
    if ref_count < 2 or not indel_cons:
        return "*（参校本少于 2 份；单本 `ins_1 / del_1 / multi_rep` 明细已写入 JSON 输出 `ins_1_items / del_1_items / multi_rep_items`）*"

    parts: list[str] = []
    ins = indel_cons["ins_1"]
    parts.append(
        f"**参校本单字多出 / 漏字候补（`ins_1`）**：多方同字共识 **`{ins['exact_consensus_total']}` 处**，"
        f"同位不同字 **`{ins['same_pos_diff_text_total']}` 处**，"
        f"单本命中跳空槽位 **`{ins.get('skipped_slot_single_total', 0)}` 处**。\n"
    )
    ins_rows = ins["exact_consensus_items"] + ins["same_pos_diff_text_items"] + ins.get("skipped_slot_single_items", [])
    if ins_rows:
        lines = [
            "| 优先级 | 册:页:列:格（后字） | 跳空槽位 | 参校多出字 | 本版上下文 | 参校上下文 | 命中数 |",
            "|---|---|---|---|---|---|---:|",
        ]
        for x in ins_rows[:30]:
            slot = f"**`{x['skipped_slot']}`**" if x["skipped_slot"] else "—"
            prio = "高（跳空+共识）" if x["skipped_slot"] and x["refs_count"] >= 2 else ("高（跳空）" if x["skipped_slot"] else ("中（多方共识）" if x["refs_count"] >= 2 else "低"))
            lines.append(
                f"| {prio} | `{x['addr']}` | {slot} | {_fmt_ref_texts(x['ref_texts'])} | `{x['ctx_def']}` | `{x['ctx_ref']}` | {x['refs_count']} |"
            )
        parts.append("\n".join(lines))
    else:
        parts.append("- 未发现多方共识 `ins_1` 或跳空槽位漏字候补。")

    dl = indel_cons["del_1"]
    parts.append(
        f"\n**本版单字多出 / 衍字候补（`del_1`）**：多方共识 **`{dl['exact_consensus_total']}` 处**。"
    )
    if dl["exact_consensus_items"]:
        lines = [
            "| 册:页:列:格 | 本版多出字 | 本版上下文 | 参校上下文 | 命中数 |",
            "|---|---|---|---|---:|",
        ]
        for x in dl["exact_consensus_items"][:20]:
            lines.append(f"| `{x['addr']}` | `{x['def_text']}` | `{x['ctx_def']}` | `{x['ctx_ref']}` | {x['refs_count']} |")
        parts.append("\n" + "\n".join(lines))

    mr = indel_cons["multi_rep"]
    parts.append(
        f"\n**多字不等长替换块（`multi_rep`）**：多方同文共识 **`{mr['exact_consensus_total']}` 处**，同位不同文 **`{mr['same_pos_diff_text_total']}` 处**。"
    )
    if mr["exact_consensus_items"]:
        lines = [
            "| 册:页:列:格 | 本版 → 参校 | 本版上下文 | 参校上下文 | 命中数 |",
            "|---|---|---|---|---:|",
        ]
        for x in mr["exact_consensus_items"][:20]:
            lines.append(
                f"| `{x['addr']}` | `{x['def_text']}` → {_fmt_ref_texts(x['ref_texts'])} | `{x['ctx_def']}` | `{x['ctx_ref']}` | {x['refs_count']} |"
            )
        parts.append("\n" + "\n".join(lines))

    return "\n".join(parts)


def render_markdown(
    title: str,
    def_vols: dict[str, str],
    reports: list[dict[str, Any]],
    ngram: dict[str, Any] | None,
    indel_cons: dict[str, Any] | None = None,
) -> str:
    tpl = (Path(__file__).resolve().parent.parent / "references" / "report-template.md").read_text(encoding="utf-8")
    total_chars = sum(len(v) for v in def_vols.values())
    dj = jys_dist(def_vols)

    bullets = "\n".join(
        f"> - 对比**{r['name']}**：**`{r['exact_match_rate'] * 100:.4f}%`**（`{r['exact_equal_chars']:,} / {r['total_def_chars']:,}`）"
        for r in reports
    )
    src_rows = "\n".join(
        f"| **{r['name']}** | **{r['total_ref_chars']:,}** | `{r['jys_dist']['己']:,} / {r['jys_dist']['已']:,} / {r['jys_dist']['巳']:,}` | 对齐 {r['vols_compared']} 册 |"
        for r in reports
    )

    header = "| 指标 / 分类 | " + " | ".join(f"本版 vs **{r['name']}**" for r in reports) + " |"
    sep = "|---|" + "|".join("---:" for _ in reports) + "|"
    def row(label: str, vals: list[str]) -> str:
        return f"| {label} | " + " | ".join(vals) + " |"

    summary_lines = [
        header, sep,
        row("**精确一致率（纯汉字）**", [f"**`{r['exact_match_rate']*100:.4f}%`**（{r['exact_equal_chars']:,}）" for r in reports]),
        row("**单字替换总数**", [f"**{r['substitutions_total']:,}**" for r in reports]),
        row("① **错字候选（文意错）**", [f"{r['categories'].get('TYPO_OR_TEXT_DIFF',0):,}（{fmt_pct(r['categories'].get('TYPO_OR_TEXT_DIFF',0), r['substitutions_total'])}）" for r in reports]),
        row("② **己已巳（参校本混用）**", [f"{r['categories'].get('JI_YI_SI',0):,}（{fmt_pct(r['categories'].get('JI_YI_SI',0), r['substitutions_total'])}）" for r in reports]),
        row("③ **异体字**", [f"{r['categories'].get('VARIANT',0):,}（{fmt_pct(r['categories'].get('VARIANT',0), r['substitutions_total'])}）" for r in reports]),
        row("④ **Unicode 未收字 / 占位符**", [f"{r['categories'].get('UNICODE_MISSING',0):,}（{fmt_pct(r['categories'].get('UNICODE_MISSING',0), r['substitutions_total'])}）" for r in reports]),
    ]

    indel_lines = [
        header, sep,
        row("参校本单字缺漏（`del_1`）", [f"{r['del_1']:,}" for r in reports]),
        row("参校本单字多出（`ins_1`）", [f"{r['ins_1']:,}" for r in reports]),
        row("多字替换块（`multi_rep`）", [f"{r['multi_rep']:,}" for r in reports]),
        row("多字缺漏 / 多出", [f"缺 {r['del_multi']:,} / 多 {r['ins_multi']:,}" for r in reports]),
    ]

    jys_header = "| 方向（本版 → 对方） | " + " | ".join(f"vs {r['name']}" for r in reports) + " |"
    jys_dirs = ["已->巳", "己->已", "己->巳", "已->己", "巳->已", "巳->己"]
    jys_maps = [{x["pair"]: x["count"] for x in r["top_ji_yi_si"]} for r in reports]
    jys_lines = [jys_header, sep]
    for d in jys_dirs:
        jys_lines.append(row(f"`{d.replace('->', ' → ')}`", [f"{m.get(d, 0):,}" for m in jys_maps]))
    jys_lines.append(row("**合计**", [f"**{r['categories'].get('JI_YI_SI',0):,}**" for r in reports]))

    r0 = reports[0]
    var_list = "、".join(f"`{x['pair'].replace('->', '→')} ({x['count']:,})`" for x in r0["top_variant_pairs"][:15])
    uni_list = "、".join(f"`{x['pair'].replace('->', '→')} ({x['count']:,})`" for x in r0["top_unicode_missing"][:12])
    typo_list = "\n".join(f"- `{x['pair'].replace('->', '→')}`：{x['count']:,} 处" for x in r0["top_typo_pairs"][:15])

    if ngram:
        s_ratio = f"{ngram['strict_ref_suspect'] / ngram['strict_def_suspect']:.1f}×" if ngram["strict_def_suspect"] else "—"
        l_ratio = f"{ngram['loose_ref_suspect'] / ngram['loose_def_suspect']:.1f}×" if ngram["loose_def_suspect"] else "—"
        ng_md = (
            f"对参校本共同反对本版的 **`{ngram['consensus_total']:,}` 处**差异做对称 4-gram 检验：\n\n"
            f"| 检验口径 | 本版高度疑似错 | 参校本同时高度疑似错 | 倍数 |\n"
            f"|---|---:|---:|---:|\n"
            f"| 严格阈值 | **{ngram['strict_def_suspect']}** | **{ngram['strict_ref_suspect']}** | **{s_ratio}** |\n"
            f"| 宽松阈值 | **{ngram['loose_def_suspect']}** | **{ngram['loose_ref_suspect']}** | **{l_ratio}** |"
        )
    else:
        ng_md = "*（未开启 `--ngram-check` 或参校本少于 2 份）*"

    indel_cons_md = render_indel_consensus_md(indel_cons, len(reports))

    repls = {
        "{{BOOK_TITLE}}": title,
        "{{VOL_COUNT}}": str(len(def_vols)),
        "{{TOTAL_CHARS}}": f"{total_chars:,}",
        "{{HEADLINE_BULLETS}}": bullets,
        "{{DEF_JYS}}": f"`{dj['己']:,} / {dj['已']:,} / {dj['巳']:,}`（合计 {sum(dj.values()):,}）",
        "{{SOURCE_ROWS}}": src_rows,
        "{{SUMMARY_TABLE}}": "\n".join(summary_lines),
        "{{INDEL_TABLE}}": "\n".join(indel_lines),
        "{{JI_YI_SI_TABLE}}": "\n".join(jys_lines),
        "{{VARIANT_TOP_LIST}}": f"以 **{r0['name']}** 为例：{var_list}",
        "{{UNICODE_MISSING_LIST}}": f"以 **{r0['name']}** 为例：{uni_list}",
        "{{TYPO_TOP_LIST}}": typo_list,
        "{{NGRAM_SECTION}}": ng_md,
        "{{INDEL_CONSENSUS_SECTION}}": indel_cons_md,
    }
    for k, v in repls.items():
        tpl = tpl.replace(k, v)
    return tpl


def main() -> int:
    ap = argparse.ArgumentParser(description="生成古籍与通行电子参校本的准确性对照报告")
    ap.add_argument("--book-title", required=True, help="书名（用于报告标题）")
    ap.add_argument("--book-dir", required=True, help="book-text default 目录（含 *.char.json）")
    ap.add_argument("--ref", action="append", required=True, help="参校本：名称=路径（可重复；支持 *.md 目录或单 *.txt）")
    ap.add_argument("--unihan", help="Unihan_Variants.txt 路径")
    ap.add_argument("--variant-ledger", help="本书异体账 JSON 路径")
    ap.add_argument("--non-variant", help="禁作异体的语义字对 JSON 路径")
    ap.add_argument("--extra-variant", help="补充异体字对 JSON 路径")
    ap.add_argument("--ngram-check", action="store_true", help="对 >=2 份参校本共同差异做对称 4-gram 检验")
    ap.add_argument("--max-indel-items", type=int, default=50, help="JSON 中每类增删/多字替换明细保留上限（默认 50）")
    ap.add_argument("--out-json", required=True, help="输出 JSON 路径")
    ap.add_argument("--out-md", required=True, help="输出 Markdown 报告路径")
    args = ap.parse_args()

    def_vols, def_addrs = load_book_default(Path(args.book_dir))
    assert def_vols, f"No *.char.json found in {args.book_dir}"
    adj, non_vars = build_variant_graph(
        Path(args.unihan) if args.unihan else None,
        Path(args.variant_ledger) if args.variant_ledger else None,
        Path(args.non_variant) if args.non_variant else None,
        Path(args.extra_variant) if args.extra_variant else None,
    )
    ccs = load_opencc()

    reports, diff_maps, indel_maps_list, ref_names = [], [], [], []
    vol_keys = sorted(def_vols.keys(), key=lambda x: int(x))
    for spec in args.ref:
        name, path_s = spec.split("=", 1)
        p = Path(path_s)
        rvols = load_ref_dir(p, vol_keys) if p.is_dir() else load_ref_txt(p, def_vols)
        rep, dm, im = compare_edition(name, def_vols, def_addrs, rvols, adj, non_vars, ccs, max_indel_items=args.max_indel_items)
        reports.append(rep)
        diff_maps.append(dm)
        indel_maps_list.append(im)
        ref_names.append(name)

    ngram = ngram_consensus_check(def_vols, diff_maps) if args.ngram_check and len(diff_maps) >= 2 else None
    indel_cons = build_indel_consensus(ref_names, indel_maps_list, max_items=args.max_indel_items) if len(indel_maps_list) >= 2 else None
    out_obj = {
        "book_title": args.book_title,
        "vols": len(def_vols),
        "reports": reports,
        "ngram_check": ngram,
        "indel_consensus": indel_cons,
    }
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    md = render_markdown(args.book_title, def_vols, reports, ngram, indel_cons)
    Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_md).write_text(md, encoding="utf-8")
    print(f"OK: {len(reports)} refs compared -> {args.out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
