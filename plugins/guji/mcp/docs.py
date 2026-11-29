"""guji-manager 文档的只读查询：全文搜、读文件、查命令、查待审原因。

文档来源（只读，不写盘）：
- 设了 GUJI_DOCS_DIR：读本地检出（不用 GUJI_MANAGER_DIR：cv 拿它指跟随 main 的 manager 目录，会绕过锁定版本）；
- 设了 GUJI_DOCS_REF：读这个分支（如 dev），缓存 10 分钟，刷新失败时沿用旧缓存并注明；
- 都没设：读 runtime.lock.json 锁定版本的那个提交，和安装的 manager 同版；内容不会变，下载一次一直用。
都只在内存里留 Markdown。
本插件不复制任何文档内容，规格与事实以 guji-manager 仓为准。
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
