"""knowledge 校验的离线测试。用法：python3 -m unittest discover -s tests -v"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from knowledge_check import STEPS, check_knowledge  # noqa: E402

GOOD = "---\nstep: 2b\napplies_to: 0.7.x\nupdated: 2026-11-30\nsource: 某书第三轮\n---\n# 标题\n"


class KnowledgeCheck(unittest.TestCase):
    def run_pages(self, pages):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for rel, body in pages.items():
                f = root / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body, encoding="utf-8")
            return check_knowledge(root)

    def test_steps(self):
        self.assertEqual(len(STEPS), 6 + 5 + 3 + 6 + 2)
        self.assertIn("1f", STEPS)
        self.assertNotIn("1g", STEPS)

    def test_good_page(self):
        self.assertEqual(self.run_pages({"2-自动化流程/a.md": GOOD, "README.md": "# 索引\n[a](2-自动化流程/a.md)\n"}), [])

    def test_missing_dir_ok(self):
        self.assertEqual(check_knowledge(Path("/nonexistent-knowledge")), [])

    def test_missing_frontmatter_and_fields(self):
        e = self.run_pages({"a.md": "# 无\n", "b.md": "---\nstep: 2b\n---\n"})
        self.assertTrue(any("a.md: 缺 frontmatter" in x for x in e))
        self.assertEqual(sum("b.md: frontmatter 缺" in x for x in e), 3)

    def test_bad_values(self):
        bad = GOOD.replace("2b", "2f").replace("0.7.x", "新").replace("2026-11-30", "昨天")
        e = self.run_pages({"a.md": bad})
        self.assertEqual(len(e), 3, e)

    def test_multi_step(self):
        self.assertEqual(self.run_pages({"a.md": GOOD.replace("2b", "2b, 3c")}), [])

    def test_dead_link(self):
        e = self.run_pages({"a.md": GOOD + "[x](没有.md) [y](https://e.com) [z](#锚) `[c](没有2.md)`\n```\n[d](没有3.md)\n```\n"})
        self.assertEqual(len(e), 1, e)
        self.assertIn("没有.md", e[0])

    def test_templates_skip_frontmatter(self):
        self.assertEqual(self.run_pages({"_模板.md": "# 模板\n", "经验收件箱/README.md": "# 收件箱\n"}), [])


if __name__ == "__main__":
    unittest.main()
