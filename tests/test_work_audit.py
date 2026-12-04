"""work_audit.py 的离线测试：造一个迷你 book-index，查几类问题码。用法：python3 -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugins/guji-catalog/scripts/work_audit.py"


def put(root, kind, d):
    i = d["id"]
    p = root / kind / i[-3] / i[-2] / i[-1]
    p.mkdir(parents=True, exist_ok=True)
    (p / f"{i}-{d.get('title', 'x')}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


class WorkAudit(unittest.TestCase):
    def run_audit(self, works, books=()):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for w in works:
                put(root, "Work", w)
            for b in books:
                put(root, "Book", b)
            ids = [w["id"] for w in works]
            r = subprocess.run([sys.executable, str(SCRIPT), "--repo", t, "--ids", *ids, "--tsv", str(root / "o.tsv")],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = (root / "o.tsv").read_text(encoding="utf-8").splitlines()[1:]
            return {(x.split("\t")[0], x.split("\t")[3]) for x in rows}

    def test_codes(self):
        good = {"id": "d59aaaaa0001", "title": "甲", "period": "qin-han",
                "description": {"text": "儒家。" + "著錄於《漢志》。" * 10, "sources": ["漢書藝文志"]}}
        empty = {"id": "d59aaaaa0002", "title": "乙", "period": "qin-han"}
        review = {"id": "d59aaaaa0003", "title": "丙", "period": "qin-han",
                  "description": {"text": "【訂正前作】" + "文" * 70, "sources": ["x"]}}
        dangling = {"id": "d59aaaaa0004", "title": "丁", "period": "qin-han",
                    "description": {"text": "文" * 70, "sources": ["x"]},
                    "related_works": [{"id": "d59zzzzz9999", "relation": "related"},
                                      {"id": "d59aaaaa0004", "relation": "related"}]}
        lostbook = {"id": "d59aaaaa0005", "title": "戊", "loss_status": "lost",
                    "description": {"text": "文" * 70, "sources": ["x"]}}
        book = {"id": "98aaaaaaa1", "title": "戊本", "work_id": "d59aaaaa0005"}
        got = self.run_audit([good, empty, review, dangling, lostbook], [book])
        self.assertNotIn(("d59aaaaa0001", "D01"), got)
        self.assertIn(("d59aaaaa0002", "D01"), got)
        self.assertIn(("d59aaaaa0003", "D05"), got)
        self.assertIn(("d59aaaaa0004", "R02"), got)
        self.assertIn(("d59aaaaa0004", "R01"), got)
        self.assertIn(("d59aaaaa0005", "L01"), got)

    def test_sole_record_lower_bound(self):
        w = {"id": "d59aaaaa0006", "title": "己", "description": {
            "text": "儒家。《漢志》著錄一篇，班固注其人事迹甚略。惟《漢志》著錄，《隋志》以下不見，蓋亡於漢魏之間，佚文亦無可考。", "sources": ["漢書藝文志"]}}
        self.assertNotIn(("d59aaaaa0006", "D02"), self.run_audit([w]))


if __name__ == "__main__":
    unittest.main()
