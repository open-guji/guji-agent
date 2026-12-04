#!/usr/bin/env python3
"""提交前自检：JSON 能解析、skill 有 frontmatter、MCP 服务器能握手并列出工具、两处戳一致、knowledge 经验页的 frontmatter／小步号／链接合规。

用法：python3 scripts/check.py   （CI 同跑）
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parent.parent
PLUGIN = REPO / "plugins" / "guji"
errors = []

for p in [REPO / ".claude-plugin/marketplace.json", PLUGIN / ".claude-plugin/plugin.json", PLUGIN / ".mcp.json",
          PLUGIN / "runtime.lock.json"]:
    try:
        json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        errors.append(f"{p.relative_to(REPO)}: {e}")

sys.dont_write_bytecode = True
sys.path.insert(0, str(PLUGIN / "mcp"))
import runtime  # noqa: E402

sys.path.insert(0, str(REPO / "scripts"))
from knowledge_check import check_knowledge  # noqa: E402

try:
    print(f"锁定 guji-manager {runtime.load_lock()['version']}")
except runtime.RuntimeLockError as e:
    errors.append(str(e))

# 三个部分各是一个插件：marketplace 登记的与 plugins/ 下的一一对应，各自有 plugin.json
market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
listed = {p["name"]: REPO / p["source"] for p in market["plugins"]}
on_disk = {d.name for d in (REPO / "plugins").iterdir() if d.is_dir()}
if set(listed) != on_disk:
    errors.append(f"marketplace 登记的插件 {sorted(listed)} 与 plugins/ 下的 {sorted(on_disk)} 不一致")
for name, d in listed.items():
    pj = d / ".claude-plugin/plugin.json"
    try:
        if json.loads(pj.read_text(encoding="utf-8")).get("name") != name:
            errors.append(f"{pj.relative_to(REPO)}: name 与 marketplace 登记不一致")
    except Exception as e:
        errors.append(f"{pj.relative_to(REPO)}: {e}")

for plugin_dir in sorted(listed.values()):
    for sk in sorted((plugin_dir / "skills").glob("*/SKILL.md")):
        t = sk.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
        if not m or "name:" not in m.group(1) or "description:" not in m.group(1):
            errors.append(f"{sk.relative_to(REPO)}: 缺 frontmatter 的 name／description")
        elif f"name: {sk.parent.name}" not in m.group(1):
            errors.append(f"{sk.relative_to(REPO)}: name 与目录名不一致")
    errors += check_knowledge(plugin_dir / "knowledge")

stamp = (PLUGIN / "STAMP").read_text(encoding="utf-8").strip()
hello = (PLUGIN / "skills/guji-hello/SKILL.md").read_text(encoding="utf-8")
if f"STAMP={stamp}（" not in hello:
    errors.append(f"STAMP 文件是 {stamp}，guji-hello 里的戳不一致（用 scripts/bump_stamp.py 改）")

msgs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "guji_plugin_info", "arguments": {}}},
]
p = subprocess.run([sys.executable, str(PLUGIN / "mcp/server.py")], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                   capture_output=True, encoding="utf-8", timeout=30,
                   env={**os.environ, "PYTHONIOENCODING": "cp1252"})  # 模拟 Windows 缺省编码，服务器须自己切 UTF-8
replies = [json.loads(l) for l in p.stdout.splitlines() if l.strip()]
ids = [r.get("id") for r in replies]
if ids != [1, 2, 3]:
    errors.append(f"MCP 握手不对：回了 {ids}，stderr={p.stderr.strip()[:300]}")
else:
    names = [t["name"] for t in replies[1]["result"]["tools"]]
    info = json.loads(replies[2]["result"]["content"][0]["text"])
    if info["stamp"] != stamp:
        errors.append(f"MCP 报的戳 {info['stamp']} ≠ STAMP {stamp}")
    missing = {"guji_runtime_status", "guji_runtime_setup", "guji_api_read"} - set(names)
    if missing:
        errors.append(f"MCP 少了工具：{missing}")
    print(f"MCP 工具：{', '.join(names)}；戳 {info['stamp']}")

# 文档查询工具：用临时假文档离线跑，不联网
FIXTURE = {
    "doc/00-总览/命令速查.md": """# 命令速查

## feedback　第四步

| 命令 | 用途 |
|---|---|
| `guji feedback collect` | 收单落票 |
""",
    "doc/参考/待审原因/hard_pair/README.md": """# H01 `hard_pair`：极难形近

日曰按文意定
""",
}
CASES = [  # (工具, 参数, 应出现的字, 应报错)
    ("guji_doc_search", {"query": "文意 日曰"}, "hard_pair/README.md", False),
    ("guji_doc_read", {"path": "doc/00-总览/命令速查"}, "收单落票", False),
    ("guji_doc_read", {"path": "doc"}, "00-总览/", False),
    ("guji_doc_read", {"path": "../../etc/passwd"}, "没有这个文档", True),
    ("guji_doc_read", {"path": "doc/00-总览/命令速查", "offset": 999}, "超出范围", True),
    ("guji_command_lookup", {"query": "收单", "step": "feedback"}, "guji feedback collect", False),
    ("guji_pending_reason", {}, "hard_pair", False),
    ("guji_pending_reason", {"reason": "h01"}, "日曰按文意定", False),
    ("guji_pending_reason", {"reason": "nope"}, "现有：hard_pair", True),
]
with tempfile.TemporaryDirectory() as tmp:
    for rel, body in FIXTURE.items():
        f = Path(tmp) / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    calls = [{"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": n, "arguments": a}}
             for i, (n, a, _, _) in enumerate(CASES)]
    p = subprocess.run([sys.executable, str(PLUGIN / "mcp/server.py")], input="".join(json.dumps(m) + chr(10) for m in calls),
                       capture_output=True, encoding="utf-8", timeout=30,
                       env={**os.environ, "GUJI_DOCS_DIR": tmp, "PYTHONIOENCODING": "cp1252", "PYTHONDONTWRITEBYTECODE": "1"})
got = {r["id"]: r.get("result") for r in map(json.loads, p.stdout.splitlines())}
for i, (name, args, expect, is_error) in enumerate(CASES):
    r = got.get(i)
    if not r or expect not in r["content"][0]["text"] or r["isError"] != is_error:
        errors.append(f"{name} {args}: 结果不对 {r}；stderr={p.stderr.strip()[-300:]}")
print(f"文档查询用例：{len(CASES)} 个")

if errors:
    print("\n".join("✗ " + e for e in errors))
    sys.exit(1)
print(f"✓ 自检通过（STAMP={stamp}）")
