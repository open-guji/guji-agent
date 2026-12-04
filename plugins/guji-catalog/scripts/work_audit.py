#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Work 内容层批量体检：只读 book-index，按朝代（period）或 id 清单跑一遍，出汇总表和逐条问题 TSV。

用法：
  python3 work_audit.py --repo /path/to/book-index --period qin-han --summary
  python3 work_audit.py --repo ... --ids-file ids.txt --tsv issues.tsv
  python3 work_audit.py --repo ... --ids d59f2mua7w8y d59f2mqifnyb

  --period   按 Work.period 取分母（`"period": "qin-han"`）；有 ripgrep 时秒级，没有就整库扫（慢）
  --ids / --ids-file   直接给分母
  --subtype  只看某 subtype（可多次）；--exclude-subtype 排除（如 article）
  --section  只看 indexed_by 里任一条 section 以此开头的 Work（可多次，如 經部 史部 子部 集部；
             明清等大朝代按部类切线用）
  --summary  打印按问题码的汇总
  --tsv      逐条问题写 TSV：id 题名 严重度 码 说明 证据

设计：
  · 只用标准库；繁简混排检查（D09）要 opencc（pip install opencc-python-reimplemented），没装就跳过并说明。
  · 只报「可据库内数据判定」的问题，不臆断史实。史实层的疑点留给人。
  · 严重度：红＝该修；黄＝宜核；灰＝提示（本身不是缺陷，见下）。
  · 「字段空着」本身不是缺陷：loss_status 空＝今存或未考（schema 明文）、出土单篇无撰人、有意阙载的 period。
    故这类只给灰色提示，不计入「待修」。
  · 判准与假阳性清单见 guji-catalog 的 guji-catalog-refine skill。
  · 本脚本由 overview/scripts/qa/audit_classic.py（先秦收官专项）扩展而来：增加批量与 description 十项机检，
    保留其作者年代、存佚、关联、版本四维；SOLE_RECORD 的字数下限放宽沿用其 2026-09-14 的实测推导。
"""
import argparse
import collections
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8")

try:
    from opencc import OpenCC
    _CC = OpenCC("s2t")
except Exception:  # noqa: BLE001
    _CC = None

PUNCT = re.compile(r"[，。、；：？！「」『』《》〈〉（）()\[\]{}<>,.;:?!'\"`~—－\-–…‧・\s·　]")

# 机械推导之标志语——这类 basis 未经史实判断，对经典而言多不可靠
MECH = ["據 authors[0].dynasty", "據 authors[0]", "以所著錄之志書為時代上限", "朝代「周」有歧義", "規則1",
        "機讀", "自動", "entity_propagation", "catalog_bound", "author_propagation"]
# 传说／託名人物：以其朝代推成书年代必误
LEGEND = ["伏羲", "黃帝", "神農", "倉頡", "風后", "力牧", "容成", "天乙", "大禹", "孔甲", "鬼谷子", "老萊子",
          "務成子", "尹佚", "太公", "呂望", "姜尚"]
# 「惟一志著錄、無可考」类：材料本就单薄，60 字下限对它们不适用（全库实测，下限取 50）
SOLE_RECORD = re.compile(r"惟《[^》]{1,6}志》著錄，《[^》]{1,6}志》以下不見")
# 机读样板体（「見著錄於《X》。《X》列於…。其著錄之文…」）
BOILER = re.compile(r"^見著錄於《|其著錄之文，|列於[^。]{1,12}。其著錄")
# 审核语：属于 basis／ai_note 的内容不得进 description
REVIEWWORD = re.compile(r"⚠️|【|】|訂正前作|訂正前為|period 定|`?loss_status`?|`?period_basis`?|`?authors\[|本庫既有之判")
DRAFT_ID = re.compile(r"(?<![0-9a-z])1ev[0-9a-z]{10}(?![0-9a-z])")
LINK = re.compile(r"\]\(/book-index\?id=([0-9a-z]+)\)")
PAIR = {"text_carried_by": "contains_text_of", "contains_text_of": "text_carried_by",
        "studied_by": "studies", "studies": "studied_by", "has_part": "part_of", "part_of": "has_part",
        "has_pseudepigraph": "pseudepigraph_of", "pseudepigraph_of": "has_pseudepigraph"}
# 繁体本字，opencc s2t 会误报为简体混入，不算
S2T_WHITELIST = set("占里辟凌咸群注秘于並游範余丰尸凶核周几麽鍾云范采后出念郁")

SEV = {"红": 0, "黄": 1, "灰": 2}


def norm(s):
    return PUNCT.sub("", (_CC.convert(unicodedata.normalize("NFKC", s or "")) if _CC else unicodedata.normalize("NFKC", s or "")))


class Repo:
    def __init__(self, root):
        self.root = root
        self._w = {}
        self._b_by_work = None
        self._coll = None

    def work_path(self, wid):
        if len(wid) < 3:
            return None
        g = glob.glob(os.path.join(self.root, "Work", wid[-3], wid[-2], wid[-1], wid + "-*.json"))
        g = g or glob.glob(os.path.join(self.root, "Work", wid[-3], wid[-2], wid[-1], wid + ".json"))
        return g[0] if g else None

    def work(self, wid):
        if wid not in self._w:
            p = self.work_path(wid)
            self._w[wid] = json.load(open(p, encoding="utf-8")) if p else None
        return self._w[wid]

    def collections(self):
        if self._coll is None:
            self._coll = {}
            for p in glob.glob(os.path.join(self.root, "Collection/*/*/*/*.json")):
                d = json.load(open(p, encoding="utf-8"))
                self._coll[d.get("id")] = d.get("title")
        return self._coll

    def books_of(self, ids):
        """只加载分母相关的 Book：ripgrep 一次找出含这些 work_id 的文件。"""
        out = collections.defaultdict(list)
        ids = list(ids)
        if shutil.which("rg"):
            import tempfile
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
                f.write("\n".join(ids) + "\n")
                lst = f.name
            r = subprocess.run(["rg", "-l", "-F", "-f", lst, os.path.join(self.root, "Book")],
                               capture_output=True, text=True, encoding="utf-8")
            os.unlink(lst)
            files = [x for x in r.stdout.splitlines() if x]
        else:
            files = glob.glob(os.path.join(self.root, "Book/*/*/*/*.json"))
        want = set(ids)
        for p in files:
            d = json.load(open(p, encoding="utf-8"))
            if d.get("work_id") in want:
                out[d["work_id"]].append(d)
        return out


def select_by_period(root, period):
    pat = f'"period": "{period}"'
    if shutil.which("rg"):
        r = subprocess.run(["rg", "-l", "-F", pat, os.path.join(root, "Work")], capture_output=True, text=True,
                           encoding="utf-8")
        files = [x for x in r.stdout.splitlines() if x]
    else:
        files = [p for p in glob.glob(os.path.join(root, "Work/*/*/*/*.json"))
                 if pat in open(p, encoding="utf-8").read()]
    return [os.path.basename(p).split("-")[0] for p in files]


def audit(d, repo, books):
    wid, issues = d["id"], []

    def add(sev, code, msg, ev=""):
        issues.append((sev, code, msg, str(ev)[:160]))

    desc = (d.get("description") or {}).get("text", "") or ""
    src = (d.get("description") or {}).get("sources") or []
    n = len(desc)
    # ── description 十项 ──
    if not desc:
        add("红", "D01", "无 description")
    else:
        lo = 50 if SOLE_RECORD.search(desc) else 60
        if n < lo:
            add("黄", "D02", f"description 仅 {n} 字（下限 {lo}）", desc[:40])
        body = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", desc)
        if len(body) > 350:
            add("黄", "D03", f"description {len(body)} 字（剥链接后，上限 350）")
        if BOILER.search(desc):
            add("黄", "D04", "机读样板体（著录语复述）", desc[:50])
        if REVIEWWORD.search(desc):
            add("红", "D05", "description 里有审核语／字段名", REVIEWWORD.search(desc).group(0))
        if not src:
            add("黄", "D06", "description 无 sources")
        if DRAFT_ID.search(desc):
            add("红", "D07", "description 含 draft id", DRAFT_ID.search(desc).group(0))
        for tid in LINK.findall(desc):
            if not repo.work_path(tid):
                add("红", "D08", "description 内链接目标 Work 不存在", tid)
        if _CC:
            conv = _CC.convert(desc)
            bad = [(a, b) for a, b in zip(desc, conv) if a != b and a not in S2T_WHITELIST]
            chars = "".join(sorted({a for a, _ in bad}))
            if chars:
                add("黄", "D09", "繁简混排疑（opencc s2t 会改动的字）", chars[:20])
    # ── 作者年代 ──
    au = d.get("authors") or []
    pb = d.get("period_basis") or ""
    head = re.split(r"訂正前作|訂正前為|原作「|前此 ?period_basis 作|舊 ?basis 作|舊值作", pb)[0]
    head = "".join(s for s in re.split(r"(?<=。)", head) if "period_upper" not in s)
    if any(m in head for m in MECH):
        if au and (au[0].get("name") in LEGEND):
            add("红", "P02", f"period 机械取自 authors[0]「{au[0].get('name')}」，而其为传说／託名人物", head[:60])
        else:
            add("黄", "P01", "period_basis 为机械推导，未经史实判断", head[:60])
    if not d.get("period"):
        add("灰", "P03", "无 period（先查是否有意阙载：ai_note 有无「有意」「不得回填」字样）")
    for m in re.finditer(r"(戰國|春秋|西漢|東漢|漢代|魏晉|六朝|唐|宋)[^。]{0,12}(成書|所作|撰成|寫定|編成|累積成書)", desc):
        add("黄", "P04", f"description 的断代语「{m.group(0)}」与 period={d.get('period')} 宜互核", m.group(0))
        break
    if au and not any(a.get("entity_id") for a in au if (a.get("name") or "") not in ("佚名", "失名", "無名氏")):
        add("灰", "A01", "authors 均未挂 entity_id（交 guji-entity 判建不建；泛称作者勿硬建）", au[0].get("name"))
    # ── 存佚 ──
    ls, res = d.get("loss_status"), d.get("resources") or []
    bs = books.get(wid, [])
    if ls == "lost" and (bs or res):
        add("红", "L01", f"标 lost 却有 {len(bs)} 个 Book／{len(res)} 项资源", f"loss={ls}")
    if ls is None and not bs and not res and d.get("subtype") != "article":
        add("灰", "L02", "loss_status 空且无 Book 无资源：存佚无从判断（空本身不是缺陷；有志书著录才值得判）")
    # ── 关联（只查 check_v2.py 不管的：自引用与悬挂；关系词、反向词、题名回填由 check_v2.py V04–V13 管，
    #    现行 schema 下 related_works 不写 title、反向词只在产物里，故旧版「题名不符」「单向关系」两项已取消）──
    for r in d.get("related_works") or []:
        rid = r.get("id")
        if rid == wid:
            add("红", "R01", "related_works 自我引用", r.get("relation"))
        elif r.get("relation") == "collected_in":
            if repo.work_path(rid) is None and rid not in repo.collections():
                add("红", "R02", "collected_in 的目标既不是 Work 也不是 Collection", rid)
        elif repo.work_path(rid) is None:
            add("红", "R02", "related_works 悬挂（目标 Work 不存在）", rid)
    # ── 版本 ──
    if not bs and ls != "lost" and d.get("subtype") != "article":
        add("灰", "B01", "无任何 Book（佚书无 Book 正常；传世书才是缺口）")
    for b in bs:
        if not b.get("edition"):
            add("黄", "B02", "Book 无 edition", b.get("id"))
        if not b.get("contained_in"):
            add("灰", "B03", "Book 无藏所 contained_in（辑本与出土本常无单一馆藏，可落账）", b.get("id"))
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=os.environ.get("BOOK_INDEX_REPO", "."))
    ap.add_argument("--period")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--ids-file")
    ap.add_argument("--subtype", action="append")
    ap.add_argument("--exclude-subtype", action="append", default=[])
    ap.add_argument("--section", action="append")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--tsv")
    a = ap.parse_args()

    ids = list(a.ids or [])
    if a.ids_file:
        ids += [x.split("\t")[0].strip() for x in open(a.ids_file, encoding="utf-8") if x.strip() and not x.startswith("#")]
    if a.period:
        ids += select_by_period(a.repo, a.period)
    ids = sorted(set(ids))
    if not ids:
        sys.exit("没有分母：给 --period、--ids 或 --ids-file")
    if not _CC:
        print("（未装 opencc，跳过 D09 繁简混排检查：pip install opencc-python-reimplemented）", file=sys.stderr)
    repo = Repo(a.repo)
    works = []
    for i in ids:
        w = repo.work(i)
        if w is None:
            print(f"!! {i} 不存在", file=sys.stderr)
            continue
        if a.subtype and w.get("subtype") not in a.subtype:
            continue
        if w.get("subtype") in a.exclude_subtype:
            continue
        if a.section and not any((e.get("section") or "").startswith(tuple(a.section)) for e in w.get("indexed_by") or []):
            continue
        works.append(w)
    books = repo.books_of([w["id"] for w in works])
    cnt, per_work, rows = collections.Counter(), collections.Counter(), []
    sev_of = {}
    for w in works:
        iss = audit(w, repo, books)
        worst = min((SEV[s] for s, *_ in iss), default=3)
        per_work[worst] += 1
        for sev, code, msg, ev in iss:
            cnt[code] += 1
            sev_of[code] = sev
            rows.append((w["id"], w.get("title", ""), sev, code, msg, ev))
    print(f"分母 {len(works)} 条（仓 {a.repo}；period={a.period}；subtype={a.subtype}；排除 {a.exclude_subtype}）")
    print(f"最重问题级别分布：红 {per_work[0]}　黄 {per_work[1]}　灰 {per_work[2]}　无 {per_work[3]}")
    if a.summary or not a.tsv:
        print("\n问题码　级别　条数")
        for code, c in sorted(cnt.items(), key=lambda x: (SEV[sev_of[x[0]]], x[0])):
            print(f"  {code}　{sev_of[code]}　{c}")
    if a.tsv:
        rows.sort(key=lambda r: (SEV[r[2]], r[3], r[0]))
        with open(a.tsv, "w", encoding="utf-8") as f:
            f.write("id\t题名\t级别\t码\t说明\t证据\n")
            for r in rows:
                f.write("\t".join(x.replace("\t", " ").replace("\n", " ") for x in r) + "\n")
        print(f"\n逐条问题 {len(rows)} 行写入 {a.tsv}")


if __name__ == "__main__":
    main()
