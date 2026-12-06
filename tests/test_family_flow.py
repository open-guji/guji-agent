import importlib.util
import pathlib
import unittest

P = pathlib.Path(__file__).parents[1] / "plugins/guji/templates/shape-family/family_flow.py"
spec = importlib.util.spec_from_file_location("family_flow", P)
ff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ff)


class T(unittest.TestCase):
    def test_merge_keeps_other_pairs_and_snapshot(self):
        old = {"version": 3, "snapshot": "s9", "sim_model": "aa", "context": ["己已"],
               "pairs": {"隷隸": {"tier": 1}, "康隶": {"tier": 2}}}
        new = {"version": 4, "context": ["日曰"], "pairs": {"隷隸": {"tier": 2}, "隷𨽾": {"tier": 1}}}
        m = ff.merge_pair_clf(new, old, ["隷", "隸", "𨽾"], ["千干"])
        self.assertEqual(m["pairs"]["康隶"], {"tier": 2})
        self.assertEqual(m["pairs"]["隷隸"]["tier"], 2)
        self.assertIn("隷𨽾", m["pairs"])
        self.assertEqual(m["snapshot"], "s9")
        self.assertEqual(m["version"], 4)
        self.assertEqual(m["context"], ["千干", "己已", "日曰"])

    def test_regress_tier_drop_and_missing(self):
        old = {"pairs": {"隷隸": {"tier": 3}, "隷𨽾": {"tier": 1}, "康隶": {"tier": 2}}}
        new = {"pairs": {"隷隸": {"tier": 1}}}
        self.assertEqual(ff.family_regress(new, old, ["隷", "隸", "𨽾"]), sorted(["隷𨽾", "隷隸"]))
        self.assertEqual(ff.family_regress({"pairs": {"隷隸": {"tier": 3}, "隷𨽾": {"tier": 1}}}, old, ["隷", "隸", "𨽾"]), [])

    def test_outsider_fold_deterministic(self):
        self.assertEqual(ff._out_fold("X:v12:abc:隶"), 2)
        self.assertEqual(ff._out_fold("X:abc:隶"), -1)


if __name__ == "__main__":
    unittest.main()
