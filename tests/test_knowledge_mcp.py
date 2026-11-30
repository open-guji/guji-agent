"""docs.py 第二来源（knowledge/）与 guji_knowledge_* 工具的离线测试：全用临时目录造假数据。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_runtime  # noqa: F401  同目录；顺带把 mcp/ 加进 sys.path

import docs
import server

PAGE_A = """---
step: 1
applies_to: [通用]
updated: 2026-11-01
source: 实践
---
# 选书要点
选书先看底本。
第三行：底本来源要查清。
"""
PAGE_B = """---
step: 5
applies_to:
  - 史記
updated: 2026-11-02
---
# 排版踩坑
竖排标点要避头尾。
""" + "\n".join(f"填充行{i}" for i in range(1, 40)) + "\n"


class KnowledgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = base / "knowledge"
        (self.root / "1-新书启动").mkdir(parents=True)
        (self.root / "5-排版输出").mkdir()
        (self.root / "images").mkdir()
        (self.root / "1-新书启动" / "选书.md").write_text(PAGE_A, encoding="utf-8")
        (self.root / "5-排版输出" / "踩坑.md").write_text(PAGE_B, encoding="utf-8")
        (self.root / "images" / "x.md").write_text("底本 图片说明", encoding="utf-8")
        (base / "secret.md").write_text("# 机密\n底本 机密内容", encoding="utf-8")
        (base / "STAMP").write_text("test-stamp\n", encoding="utf-8")
        p = mock.patch.object(docs, "KNOWLEDGE_DIR", self.root)
        p.start()
        self.addCleanup(p.stop)

    def test_missing_dir(self):
        with mock.patch.object(docs, "KNOWLEDGE_DIR", Path(self.tmp.name) / "none"):
            for fn in (lambda: docs.knowledge_search("底本"), lambda: docs.knowledge_read("")):
                with self.assertRaises(docs.DocsError) as c:
                    fn()
                self.assertIn("knowledge/", str(c.exception))
            r = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "guji_knowledge_read", "arguments": {}}})
            self.assertTrue(r["result"]["isError"])

    def test_frontmatter(self):
        meta, body = docs.parse_frontmatter(PAGE_A)
        self.assertEqual(meta["step"], "1")
        self.assertEqual(meta["applies_to"], ["通用"])
        self.assertTrue(body.startswith("# 选书要点"))
        meta, _ = docs.parse_frontmatter(PAGE_B)
        self.assertEqual(meta["applies_to"], ["史記"])
        self.assertEqual(docs.parse_frontmatter("# 无头\n正文"), ({}, "# 无头\n正文"))

    def test_search_hit_and_source(self):
        out = docs.knowledge_search("底本")
        self.assertIn("1-新书启动/选书.md", out)
        self.assertIn("test-stamp", out)
        self.assertIn("磁盘当前版本", out)
        self.assertNotIn("images/x.md", out)
        self.assertIn("没有同时包含", docs.knowledge_search("不存在的词"))

    def test_search_line_numbers_match_read(self):
        out = docs.knowledge_search("底本来源")
        # 原文第 9 行（frontmatter 6 行 + 标题 + 2 行正文）
        self.assertRegex(out, r"\n  9: 第三行")

    def test_filters(self):
        self.assertIn("选书.md", docs.knowledge_search("底本", step=1))
        self.assertNotIn("踩坑.md", docs.knowledge_search("避头尾", step="start"))
        self.assertIn("踩坑.md", docs.knowledge_search("避头尾", step="output"))
        self.assertIn("踩坑.md", docs.knowledge_search("避头尾", step="5"))
        self.assertIn("踩坑.md", docs.knowledge_search("避头尾", book="史記"))
        self.assertIn("没有同时包含", docs.knowledge_search("避头尾", book="漢書"))
        self.assertIn("选书.md", docs.knowledge_search("底本", book="漢書"))  # 通用页面对任何书都适用

    def test_read_paging(self):
        out = docs.knowledge_read("5-排版输出/踩坑.md", max_lines=10)
        self.assertIn("step=5", out)
        self.assertIn("下一段用 offset=11", out)
        out2 = docs.knowledge_read("5-排版输出/踩坑", offset=11, max_lines=10)  # 省略 .md
        self.assertIn("第 11–20 行", out2)
        with self.assertRaises(docs.DocsError):
            docs.knowledge_read("5-排版输出/踩坑.md", offset=999)
        with self.assertRaises(docs.DocsError):
            docs.knowledge_read("没有.md")

    def test_list_dir(self):
        out = docs.knowledge_read("")
        self.assertIn("1-新书启动/（1 篇）", out)
        self.assertIn("5-排版输出/（1 篇）", out)
        self.assertIn("选书.md", docs.knowledge_read("1-新书启动"))
        self.assertIn("目录下没有页面", docs.knowledge_read("1-新书启动", step=5))

    def test_path_traversal(self):
        for bad in ("../secret.md", "../../etc/passwd", "1-新书启动/../../secret.md", "..", "/etc/passwd", "C:/x", "..\\secret.md"):
            try:
                out = docs.knowledge_read(bad)
            except docs.DocsError:
                continue
            self.assertNotIn("机密", out, bad)
            self.assertNotIn("root:", out, bad)
        with self.assertRaises(docs.DocsError):
            docs.knowledge_read("../secret.md")

    def test_symlink_escape(self):
        link = self.root / "1-新书启动" / "link.md"
        try:
            link.symlink_to(Path(self.tmp.name) / "secret.md")
        except (OSError, NotImplementedError):
            self.skipTest("不能建符号链接")
        with self.assertRaises(docs.DocsError):
            docs.knowledge_read("1-新书启动/link.md")
        self.assertNotIn("link.md", docs.knowledge_search("机密"))

    def test_server_tools(self):
        names = {t["name"] for t in server.TOOLS}
        self.assertLessEqual({"guji_knowledge_search", "guji_knowledge_read"}, names)
        r = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "guji_knowledge_search", "arguments": {"query": "底本", "step": 1}}})
        self.assertFalse(r["result"]["isError"])
        self.assertIn("选书.md", r["result"]["content"][0]["text"])
        json.dumps(server.TOOLS)


if __name__ == "__main__":
    unittest.main()
