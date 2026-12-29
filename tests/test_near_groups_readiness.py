"""near_groups_readiness.py 的离线测试：书层、组层合起来算生效的字组设置。用法：python3 -m unittest discover -s tests -v"""
import importlib.util
import json
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugins/guji/scripts/near_groups_readiness.py"
spec = importlib.util.spec_from_file_location("near_groups_readiness", SCRIPT)
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

G = "config/groups/"
CLF = json.dumps({"pairs": {"人入": {}, "人八": {}}, "sim_model": "wyg"})
BASE = {G + "book_prompt.json": "{}", G + "l2model/jys.json": "{}"}


def conf(pair):
    return {"params": {"glyph_match": {"stages": {"pair": pair}}}}


class Evaluate(unittest.TestCase):
    def test_nothing_set_reports_all_missing(self):
        self.assertEqual(R.evaluate({}, {})["missing"], list(R.REQUIRED))

    def test_group_yaml_mounts_shared_model(self):
        r = R.evaluate(BASE, {}, {}, conf({"model": "models/pair_clf_wyg/pair_clf.json", "final": True}))
        self.assertEqual((r["stages_pair"], r["pair_clf"], r["pair_final"], r["missing"]), ("组", "仓", True, []))

    def test_group_files_fill_in_for_book(self):
        r = R.evaluate({}, conf({"final": False}), {**BASE, G + "pair_clf.json": CLF})
        self.assertEqual((r["book_prompt"], r["pair_clf"], r["stages_pair"], r["n_pairs"], r["missing"]), ("组", "组", "书", 2, []))

    def test_prompt_title_fallback_needs_new_cv_on_every_volume(self):
        d = {"book_title": "隋書"}
        for pins, want in ((["0.12.53", "0.13.0"], "书名"), (["0.12.53", "0.12.48"], ""), ([], ""), (["0.12.53", ""], "")):
            self.assertEqual(R.evaluate({}, d, cv_pins=pins)["book_prompt"], want)
        self.assertEqual(R.evaluate({G + "book_prompt.json": "{}"}, d, cv_pins=["0.12.53"])["book_prompt"], "书")

    def test_book_file_covers_group_file_whole(self):
        one = json.dumps({"pairs": {"大太": {}}})
        r = R.evaluate({G + "pair_clf.json": one}, conf({"model": G + "pair_clf.json"}), {G + "pair_clf.json": CLF})
        self.assertEqual((r["pair_clf"], r["n_pairs"]), ("书", 1))

    def test_book_params_merge_key_by_key(self):
        """书层只写 model 时，组层的 final 仍在（同 cv merge）；写 null 才是删掉。"""
        gconf = conf({"model": "models/x/pair_clf.json", "final": True})
        r = R.evaluate({G + "pair_clf.json": CLF}, conf({"model": G + "pair_clf.json"}), {}, gconf)
        self.assertEqual((r["pair_clf"], r["pair_final"], r["stages_pair"]), ("书", True, "书"))
        self.assertIn("stages_pair", R.evaluate(BASE, conf(None), {}, gconf)["missing"])

    def test_file_without_mount_is_still_missing(self):
        r = R.evaluate({**BASE, G + "pair_clf.json": CLF}, {})
        self.assertEqual(r["missing"], ["stages_pair"])

    def test_mount_pointing_to_absent_file_is_missing(self):
        self.assertEqual(R.evaluate(BASE, conf({"final": False}))["missing"], ["pair_clf"])

    def test_group_ref(self):
        self.assertEqual(R.group_ref({"groups": {"config": "wenyuange@27"}}), ("wenyuange", 27))
        for bad in ({}, {"groups": {"glyph": ["wyg"]}}, {"groups": {"config": "wenyuange"}}):
            self.assertIsNone(R.group_ref(bad))


if __name__ == "__main__":
    unittest.main()
