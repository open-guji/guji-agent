"""guji-manager 文档的只读查询：全文搜、读文件、查命令、查待审原因。

文档来源（只读，不写盘）：
- 设了 GUJI_DOCS_DIR：读本地检出（不用 GUJI_MANAGER_DIR：cv 拿它指跟随 main 的 manager 目录，会绕过锁定版本）；
- 设了 GUJI_DOCS_REF：读这个分支（如 dev），缓存 10 分钟，刷新失败时沿用旧缓存并注明；
- 都没设：读 runtime.lock.json 锁定版本的那个提交，和安装的 manager 同版；内容不会变，下载一次一直用。
都只在内存里留 Markdown。
本插件不复制 manager 的文档内容，规格与事实以 guji-manager 仓为准。

第二来源：本插件自带的 knowledge/（经验正文，CLAUDE_PLUGIN_ROOT/knowledge），读当前磁盘版本，不联网、不看锁定提交
（见文末 knowledge_search／knowledge_read）。结果里分别注明来源与版本。
"""
from __future__ import annotations

import io
import os
import posixpath
import re
import tarfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import runtime

REPO = runtime.REPO
TTL = 600  # 秒
MAX_DOWNLOAD = 200 * 1024 * 1024
MAX_CHARS = 30000
COMMANDS_DOC = "doc/00-总览/命令速查.md"
REASON_DIR = "doc/参考/待审原因/"

_cache: dict = {}


class DocsError(Exception):
    """给用户看的错误。"""


def _wanted(rel: str) -> bool:
    return rel.endswith(".md") and (rel == "README.md" or rel.startswith(("doc/", "wiki/")))


def _load_local(root: Path) -> dict[str, str]:
    if not (root / "doc").is_dir():
        raise DocsError(f"GUJI_DOCS_DIR={root} 下没有 doc/ 目录")
    paths = [root / "README.md", *(root / "doc").rglob("*.md"), *(root / "wiki").rglob("*.md")]
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8", errors="replace") for p in paths if p.is_file()}


def _load_remote(ref: str) -> dict[str, str]:
    url = f"https://codeload.github.com/{REPO}/tar.gz/{urllib.parse.quote(ref)}"
    req = urllib.request.Request(url, headers={"User-Agent": "guji-mcp"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise DocsError("文档压缩包超过 200MB，请改用 GUJI_DOCS_DIR 读本地检出")
    docs = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for m in tar:  # 只在内存里读，不解压到磁盘
            rel = m.name.split("/", 1)[-1]
            if m.isfile() and _wanted(rel):
                docs[rel] = tar.extractfile(m).read().decode("utf-8", errors="replace")
    return docs


def load() -> tuple[dict[str, str], str]:
    """返回 (路径→正文, 来源说明)。"""
    local = os.environ.get("GUJI_DOCS_DIR")
    if local:
        return _load_local(Path(local)), f"本地检出 {local}"
    branch = os.environ.get("GUJI_DOCS_REF")
    if branch:
        ref, label = f"refs/heads/{branch}", f"{REPO}@{branch}（没按锁定版本，GUJI_DOCS_REF 指定）"
    else:
        try:
            lock = runtime.load_lock()
        except runtime.RuntimeLockError as e:
            raise DocsError(str(e)) from e
        ref, label = lock["commit"], f"{REPO}@v{lock['version']}（{lock['commit'][:12]}）"
    hit = _cache.get(ref)
    if hit and (not branch or time.monotonic() - hit[0] < TTL):
        return hit[1], hit[2]
    try:
        docs = _load_remote(ref)
    except (OSError, tarfile.TarError) as e:
        if hit:
            return hit[1], hit[2] + f"（刷新失败，用的是旧缓存：{e}）"
        raise DocsError(f"下载 {label} 失败：{e}。离线时可设 GUJI_DOCS_DIR 指向本地检出。") from e
    source = f"{label}，{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} 取得"
    _cache[ref] = (time.monotonic(), docs, source)
    return docs, source


def _title(text: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def _page(path: str, text: str, source: str, offset: int, max_lines: int) -> str:
    lines = text.split("\n")
    start = max(offset, 1)
    out, size, end = [], 0, start - 1
    for line in lines[start - 1 : start - 1 + max(max_lines, 1)]:
        if out and size + len(line) > MAX_CHARS:
            break
        out.append(line[:MAX_CHARS])
        size += len(line) + 1
        end += 1
    if not out:
        raise DocsError(f"{path} 只有 {len(lines)} 行，offset={start} 超出范围")
    more = f"；还有内容，下一段用 offset={end + 1}" if end < len(lines) else ""
    return f"[{path}] 第 {start}–{end} 行，共 {len(lines)} 行{more}\n来源：{source}\n\n" + "\n".join(out)


def search(query: str, scope: str = "all", limit: int = 8) -> str:
    terms = query.lower().split()
    if not terms:
        raise DocsError("query 不能为空")
    docs, source = load()
    found = []
    for path, text in docs.items():
        if scope != "all" and not path.startswith(scope + "/"):
            continue
        low, head = text.lower(), (path + " " + _title(text)).lower()
        if not all(t in low or t in head for t in terms):
            continue
        # 排序：存档靠后；标题／路径命中靠前；其次看出现次数
        key = ("/archive/" in path, -sum(t in head for t in terms), -sum(low.count(t) for t in terms), path)
        hits = [(i, ln.strip()) for i, ln in enumerate(text.split("\n"), 1) if any(t in ln.lower() for t in terms)]
        # 同时含多个词的行优先展示
        hits.sort(key=lambda h: (-sum(t in h[1].lower() for t in terms), h[0]))
        found.append((key, path, _title(text), sorted(hits[:3])))
    if not found:
        return f"没有同时包含 {terms} 的文档。换少几个词试试。\n来源：{source}"
    found.sort()
    limit = min(max(limit, 1), 30)
    out = [f"命中 {len(found)} 篇，列前 {min(limit, len(found))} 篇。用 guji_doc_read 读全文。来源：{source}"]
    for _, path, title, hits in found[:limit]:
        out.append(f"\n## {path}  {title}")
        out += [f"  {i}: {ln[:160]}" for i, ln in hits]
    return "\n".join(out)


def read(path: str, offset: int = 1, max_lines: int = 300) -> str:
    docs, source = load()
    p = path.strip().replace("\\", "/").split("#")[0]
    p = posixpath.normpath(p).lstrip("/") if p else "."
    for cand in (p, p + ".md", posixpath.join(p, "README.md")):
        if cand in docs:
            return _page(cand, docs[cand], source, offset, max_lines)
    prefix = "" if p == "." else p + "/"
    children = sorted({k[len(prefix):].split("/")[0] + ("/" if "/" in k[len(prefix):] else "") for k in docs if k.startswith(prefix)})
    if children:
        return f"[{prefix or '/'}] 目录，内容：\n" + "\n".join("- " + c for c in children) + f"\n来源：{source}"
    near = sorted(k for k in docs if posixpath.basename(p).lower() in k.lower())[:10]
    raise DocsError(f"没有这个文档：{path}" + ("。相近的：\n" + "\n".join(near) if near else "。先用 guji_doc_search 搜。"))


def command_lookup(query: str = "", step: str | None = None) -> str:
    docs, source = load()
    text = docs.get(COMMANDS_DOC)
    if text is None:
        raise DocsError(f"找不到 {COMMANDS_DOC}（文档可能改了位置，用 guji_doc_search 搜 命令速查）")
    terms = query.lower().split()
    if not terms and not step:
        raise DocsError("query 和 step 至少给一个")
    out, section, header, printed = [], "", "", None
    for line in text.split("\n"):
        if line.startswith("## "):
            section, header = line[3:].strip(), ""
        elif line.startswith("|"):
            if re.match(r"^\|[\s:|-]+\|?$", line):
                continue
            if not header:
                header = line
                continue
            if step and not section.lower().startswith(step):
                continue
            if all(t in line.lower() for t in terms):
                if printed != section:
                    out += [f"\n## {section}", header, "|" + "---|" * (header.count("|") - 1)]
                    printed = section
                out.append(line)
    body = "\n".join(out) if out else "\n命令速查里没有匹配的行。换个词，或用 guji_doc_search 全文搜。"
    return f"出自 {COMMANDS_DOC}；参数以 `guji <步> <命令> -h` 为准。来源：{source}{body}"


def pending_reason(reason: str = "", offset: int = 1, max_lines: int = 300) -> str:
    docs, source = load()
    table = {}
    for path, text in docs.items():
        if path.startswith(REASON_DIR):
            parts = path[len(REASON_DIR):].split("/")
            if len(parts) == 2 and parts[1] == "README.md":
                table[parts[0]] = (path, _title(text), text)
    if not table:
        raise DocsError(f"找不到 {REASON_DIR}（文档可能改了位置）")
    want = reason.strip().strip("`").lower()
    if not want:
        rows = sorted((title or name, name) for name, (_, title, _) in table.items())
        return f"待审原因共 {len(rows)} 个（传英文名或分类码看详情）。来源：{source}\n" + "\n".join(f"- {n}：{t}" for t, n in rows)
    for name, (path, title, text) in table.items():
        code = title.split()[0].lower() if title else ""
        if want in (name.lower(), code):
            return _page(path, text, source, offset, max_lines)
    raise DocsError(f"没有待审原因 {reason}。现有：{', '.join(sorted(table))}")


# ---------------------------------------------------------------- 第二来源：插件自带 knowledge/

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"  # = CLAUDE_PLUGIN_ROOT/knowledge
STEP_DIRS = {"1": "1-新书启动", "2": "2-自动化流程", "3": "3-文意与知识", "4": "4-反馈迭代", "5": "5-排版输出"}
STEP_NAMES = {"start": "1", "pipeline": "2", "text": "3", "feedback": "4", "output": "5"}
_GENERAL = {"", "通用", "all", "*"}


def _knowledge_source() -> str:
    """来源与版本：本插件 knowledge/，磁盘当前版本；版本取插件戳 STAMP。"""
    try:
        stamp = (KNOWLEDGE_DIR.parent / "STAMP").read_text(encoding="utf-8").strip()
    except OSError:
        stamp = "unknown"
    return f"本插件 knowledge/（磁盘当前版本，插件戳 {stamp}；未按 manager 锁定提交）"


def _knowledge_root() -> Path:
    if not KNOWLEDGE_DIR.is_dir():
        raise DocsError("本插件还没有 knowledge/ 目录（经验正文尚未放进来，或插件安装不完整）。规格与事实请用 guji_doc_search 查 guji-manager 文档。")
    return KNOWLEDGE_DIR.resolve()


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """解析开头 --- 包起来的简单 YAML（键: 值、[a, b]、- 列表）。返回 (字段, 正文)；没有则 ({}, 原文)。"""
    text = text.lstrip("\ufeff")
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, text
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            break
    else:
        return {}, text
    meta: dict = {}
    key = None
    for ln in lines[1:end]:
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", ln)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if val.startswith("[") and val.endswith("]"):
                meta[key] = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
            else:
                meta[key] = val.strip("'\"")
        elif key and re.match(r"^\s+-\s+", ln):
            if not isinstance(meta.get(key), list):
                meta[key] = [meta[key]] if meta.get(key) else []
            meta[key].append(re.sub(r"^\s+-\s+", "", ln).strip().strip("'\""))
    return meta, "\n".join(lines[end + 1 :])


def _as_list(v) -> list[str]:
    return [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v not in (None, "") else [])


def _step_key(step) -> str:
    s = str(step or "").strip().lower()
    if s in STEP_NAMES:
        return STEP_NAMES[s]
    return s[:1] if s[:1] in STEP_DIRS and (len(s) == 1 or s[1] in "-_ ") else s


def _step_ok(rel: str, meta: dict, step) -> bool:
    want = _step_key(step)
    if not want:
        return True
    if rel.split("/")[0].startswith(want + "-"):
        return True
    return any(_step_key(v) == want or v.strip() == want for v in _as_list(meta.get("step")))


def _book_ok(meta: dict, book: str) -> bool:
    if not book:
        return True
    applies = _as_list(meta.get("applies_to"))
    return all(a.strip() in _GENERAL for a in applies) or any(book in a or a in book for a in applies if a.strip() not in _GENERAL)


def _knowledge_pages(root: Path) -> dict[str, tuple[dict, str]]:
    pages = {}
    for p in sorted(root.rglob("*.md")):
        if not p.is_file() or "images" in p.relative_to(root).parts:
            continue
        try:
            real = p.resolve()
            real.relative_to(root)  # 符号链接指到 knowledge 外的不读
            text = real.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(text)
            if meta:
                meta["_head_lines"] = len(text.lstrip("\ufeff").split("\n")) - len(body.split("\n"))
            pages[p.relative_to(root).as_posix()] = (meta, body)
        except (ValueError, OSError):
            continue
    return pages


def _meta_line(meta: dict) -> str:
    bits = [f"{k}={'、'.join(_as_list(meta[k]))}" for k in ("step", "applies_to", "updated", "source") if meta.get(k)]
    return "；".join(bits)


def knowledge_search(query: str, step: str | int | None = None, book: str = "", limit: int = 8) -> str:
    terms = str(query).lower().split()
    if not terms:
        raise DocsError("query 不能为空")
    root = _knowledge_root()
    source = _knowledge_source()
    found = []
    for rel, (meta, body) in _knowledge_pages(root).items():
        if not _step_ok(rel, meta, step) or not _book_ok(meta, book.strip()):
            continue
        low, head = body.lower(), (rel + " " + _title(body)).lower()
        if not all(t in low or t in head for t in terms):
            continue
        key = (-sum(t in head for t in terms), -sum(low.count(t) for t in terms), rel)
        offset = meta.get("_head_lines", 0)  # 行号按含 frontmatter 的原文，和 guji_knowledge_read 的 offset 对上
        hits = [(i + offset, ln.strip()) for i, ln in enumerate(body.split("\n"), 1) if any(t in ln.lower() for t in terms)]
        hits.sort(key=lambda h: (-sum(t in h[1].lower() for t in terms), h[0]))
        found.append((key, rel, _title(body), meta, sorted(hits[:3])))
    if not found:
        return f"knowledge/ 里没有同时包含 {terms} 的页面（过滤：step={step or '不限'}，book={book or '不限'}）。换少几个词试试。\n来源：{source}"
    found.sort(key=lambda f: f[0])
    limit = min(max(limit, 1), 30)
    out = [f"命中 {len(found)} 篇，列前 {min(limit, len(found))} 篇。用 guji_knowledge_read 读全文。来源：{source}"]
    for _, rel, title, meta, hits in found[:limit]:
        out.append(f"\n## {rel}  {title}")
        if meta:
            out.append(f"  [{_meta_line(meta)}]")
        out += [f"  {i}: {ln[:160]}" for i, ln in hits]
    return "\n".join(out)


def _safe_path(root: Path, path: str) -> Path | None:
    p = path.strip().replace("\\", "/").split("#")[0]
    if "\x00" in p:
        return None
    p = posixpath.normpath(p).lstrip("/") if p else "."
    if p == ".." or p.startswith("../") or re.match(r"^[A-Za-z]:", p):
        return None
    if p.split("/")[0] == "knowledge":  # 容忍 knowledge/xx 写法
        p = "/".join(p.split("/")[1:]) or "."
    target = (root / p).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target


def knowledge_read(path: str = "", offset: int = 1, max_lines: int = 300, step: str | int | None = None) -> str:
    root = _knowledge_root()
    source = _knowledge_source()
    target = _safe_path(root, path or ".")
    if target is None:
        raise DocsError(f"路径 {path!r} 超出 knowledge/，只能读 knowledge/ 里的页面")
    if target.is_dir():
        pages = {r: m for r, (m, _) in _knowledge_pages(root).items()}
        rel_dir = "" if target == root else target.relative_to(root).as_posix() + "/"
        sub = {r: m for r, m in pages.items() if r.startswith(rel_dir) and _step_ok(r, m, step)}
        if not sub:
            return f"[{rel_dir or '/'}] 目录下没有页面（step={step or '不限'}）。\n来源：{source}"
        lines = []
        for r in sorted(sub):
            rest = r[len(rel_dir):]
            if "/" in rest and not rel_dir:
                continue
            lines.append(f"- {r}" + (f"  [{_meta_line(sub[r])}]" if sub[r] else ""))
        if not rel_dir:  # 根目录列子目录而不是全部页面
            dirs = sorted({r.split("/")[0] + "/" for r in sub if "/" in r})
            lines = [f"- {d}（{sum(r.startswith(d) for r in sub)} 篇）" for d in dirs] + lines
        return f"[{rel_dir or '/'}] 目录，内容：\n" + "\n".join(lines) + f"\n来源：{source}"
    for cand in (target, target.with_name(target.name + ".md")):
        if cand.is_file() and cand.suffix == ".md":
            rel = cand.relative_to(root).as_posix()
            text = cand.read_text(encoding="utf-8", errors="replace")
            meta, _ = parse_frontmatter(text)
            head = _page(rel, text, source, offset, max_lines)
            return (f"字段：{_meta_line(meta)}\n" if meta else "") + head
    raise DocsError(f"knowledge/ 里没有这个页面：{path}。先用 guji_knowledge_read 列目录，或 guji_knowledge_search 搜。")
