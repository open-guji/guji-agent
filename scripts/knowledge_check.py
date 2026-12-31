"""校验各插件 knowledge 下的经验页：frontmatter 必填字段、取值合法、相对链接不死。

文本化（plugins/guji）用默认规则（step、applies_to、updated、source）；其余插件在 knowledge/_profile.json 里声明字段与取值（key、fields、allowed）。

由 scripts/check.py 调用，也被 tests/test_knowledge.py 单测。规则的说明见 knowledge/README.md。
"""
import json
import re
from pathlib import Path

STEPS = {f"{n}{c}" for n, cs in {"1": "abcdef", "2": "abcd", "3": "abcd", "4": "abcdf", "5": "ab"}.items() for c in cs} | {"6"}
#: cv 自己的大步小步号（layout／cut／read／decide 的 2a…），写 `cv:cut-2d` 这类，免得与 GM 小步号撞（Book 12-03 定）
CV_STEP = re.compile(r"^cv:(layout|cut|read|decide)(-\d[a-z])?$")
FIELDS = ("step", "applies_to", "updated", "source")
APPLIES = re.compile(r"^(all|(>=)?\d+\.\d+\.(\d+|x))$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|!\[[^\]]*\]\(([^)\s]+)\)")


def is_page(p: Path) -> bool:
    """README.md、以下划线开头的模板、.gitkeep 不是经验页，不查 frontmatter。"""
    return p.suffix == ".md" and p.name != "README.md" and not p.name.startswith("_")


def frontmatter(text: str):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "#")):
            out[k.strip()] = v.strip().strip("\"'")
    return out


def strip_code(text: str) -> str:
    text = re.sub(r"^(```|~~~).*?^\1", "", text, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", text)


def check_links(md: Path, text: str, root: Path):
    errs = []
    for m in LINK.finditer(strip_code(text)):
        target = (m.group(1) or m.group(2)).split("#")[0]
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
            continue
        if not (md.parent / target).resolve().exists():
            errs.append(f"{md.relative_to(root)}: 死链 {target}")
    return errs


def load_profile(root: Path):
    """knowledge/_profile.json 存在就用它，没有就是文本化的默认规则。"""
    f = root / "_profile.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def check_knowledge(root: Path):
    """返回错误列表；root 是 knowledge 目录，不存在则不查。"""
    errs = []
    if not root.is_dir():
        return errs
    profile = load_profile(root)
    for md in sorted(root.rglob("*.md")):
        rel = md.relative_to(root)
        text = md.read_text(encoding="utf-8")
        errs += check_links(md, text, root)
        if not is_page(md):
            continue
        fm = frontmatter(text)
        if fm is None:
            errs.append(f"{rel}: 缺 frontmatter")
            continue
        if profile:
            errs += check_profile_page(rel, fm, profile)
            continue
        for f in FIELDS:
            if not fm.get(f):
                errs.append(f"{rel}: frontmatter 缺 {f}")
        for s in filter(None, (x.strip() for x in fm.get("step", "").split(","))):
            if s not in STEPS and not CV_STEP.match(s):
                errs.append(f"{rel}: 小步号 {s} 不合法（应为 1a–1f、2a–2d、3a–3d、4a–4d、4f、5a–5b、6，cv 的写 cv:cut-2d 这类）")
        if fm.get("applies_to") and not APPLIES.match(fm["applies_to"]):
            errs.append(f"{rel}: applies_to「{fm['applies_to']}」格式不对（0.7.34、0.7.x、>=0.7.34 或 all）")
        if fm.get("updated") and not DATE.match(fm["updated"]):
            errs.append(f"{rel}: updated「{fm['updated']}」应为 YYYY-MM-DD")
    return errs


def check_profile_page(rel, fm, profile):
    errs = []
    for f in profile["fields"]:
        if not fm.get(f):
            errs.append(f"{rel}: frontmatter 缺 {f}")
    key = profile["key"]
    for v in filter(None, (x.strip() for x in fm.get(key, "").split(","))):
        if v not in profile["allowed"]:
            errs.append(f"{rel}: {key}「{v}」不合法（应为 {'、'.join(profile['allowed'])}）")
    if fm.get("updated") and not DATE.match(fm["updated"]):
        errs.append(f"{rel}: updated「{fm['updated']}」应为 YYYY-MM-DD")
    return errs
