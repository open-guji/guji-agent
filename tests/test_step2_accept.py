"""step2_accept.py 的离线测试：三步各自怎么判过不过。用法：python3 -m unittest discover -s tests -v"""
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugins/guji/scripts/step2_accept.py"
spec = importlib.util.spec_from_file_location("step2_accept", SCRIPT)
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)

COLS = ["in", "pass", "acc", "wrong", "outside", "unchecked", "below"]


def snap(admit, shape=(0, None, None, 0, 0, 0, 0), ai=(0, None, None, 0, 0, 0, 0), stage="已完成"):
    return {"generated_at": "2026-12-29T00:00:00Z", "step_cols": COLS,
            "totals": [{"book_id": "b", "cls": "全部", "steps": {"admit": list(admit), "shape": list(shape), "ai": list(ai)}}],
            "groups": [{"book_id": "b", "group": "jys", "stage": stage}]}


GOOD = (1000, 99.0, 99.95, 1, 0, 10, 0)


class Seg(unittest.TestCase):
    def test_needs_evidence_on_current_pack(self):
        r = A.judge_2b({"1": "new", "2": "new", "3": "new"}, {"1": {"pack": "new"}, "2": {"pack": "old"}}, lambda ev, v: [])
        self.assertEqual((r["ok"], r["passed"]), (False, 1))
        self.assertIn("旧包", r["failed"]["2"])
        self.assertIn("没有", r["failed"]["3"])

    def test_no_volume_is_not_a_pass(self):
        self.assertFalse(A.judge_2b({}, {}, lambda ev, v: [])["ok"])


class Glyph(unittest.TestCase):
    MAINS = {"1": "new", "2": "new"}
    OK = {"label": "new", "reasons_reliable": True, "first_entry": 0, "first_entry_chars": []}

    def test_all_vols_counted_and_zero(self):
        self.assertTrue(A.judge_2c(self.MAINS, {"1": self.OK, "2": self.OK})["ok"])

    def test_new_chars_fail(self):
        r = A.judge_2c(self.MAINS, {"1": {**self.OK, "first_entry": 2, "first_entry_chars": ["診", "膝"]}, "2": self.OK})
        self.assertEqual((r["ok"], r["by_vol"], len(r["chars"])), (False, {"1": 2}, 2))

    def test_missing_old_pack_or_old_manager_is_not_a_pass(self):
        no_label = {k: v for k, v in self.OK.items() if k != "label"}
        for g in (None, {**self.OK, "label": "old"}, no_label):
            r = A.judge_2c(self.MAINS, {"1": self.OK, **({"2": g} if g else {})})
            self.assertEqual((r["ok"], r["unmeasured"]), (False, ["2"]))


class Near(unittest.TestCase):
    def test_pass(self):
        self.assertTrue(A.judge_2d([], snap(GOOD), "b")["ok"])

    @staticmethod
    def models(method, wrong, n=1000):
        return {**snap(GOOD), "models": [{"book_id": "b", "group": "g", "method": method, "v": [n, 100.0, None, wrong, 0]},
                                          {"book_id": "other", "group": "g", "method": method, "v": [n, 100.0, None, n, 0]}]}

    def test_releasing_method_below_target_fails(self):
        r = A.judge_2d([], self.models("pair_clf", 30), "b")
        self.assertEqual((r["ok"], r["methods"]["pair_clf"]["acc_pct"]), (False, 97.0))
        self.assertTrue(A.judge_2d([], self.models("pair_clf", 5), "b")["ok"])

    def test_evidence_only_method_is_reported_not_scored(self):
        r = A.judge_2d([], self.models("flow_shape", 300), "b")
        self.assertEqual((r["ok"], r["methods"]["flow_shape"]["ok"]), (True, None))

    def test_small_sample_is_not_scored(self):
        self.assertIsNone(A.judge_2d([], snap(GOOD, ai=(20, 100.0, 50.0, 10, 0, 0, 0)), "b")["steps"]["ai"]["ok"])

    def test_missing_config_bad_group_or_no_data_fails(self):
        self.assertFalse(A.judge_2d(["pair_clf"], snap(GOOD), "b")["ok"])
        self.assertFalse(A.judge_2d([], snap(GOOD, stage="放行有错"), "b")["ok"])
        self.assertFalse(A.judge_2d([], None, "b")["ok"])
        self.assertFalse(A.judge_2d([], snap(GOOD), "other")["ok"])


if __name__ == "__main__":
    unittest.main()
