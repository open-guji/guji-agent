import importlib.util
import pathlib
import unittest

try:
    import numpy  # noqa: F401
except ImportError:          # CI 没装 numpy：整文件跳过（不改 CI 依赖）
    raise unittest.SkipTest("需要 numpy")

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

    def test_register_dry_run_writes_nothing(self):
        import argparse, json, os, tempfile
        with tempfile.TemporaryDirectory() as t:
            data = os.path.join(t, "data", "b"); work = os.path.join(t, "ws", "experiments", "family-x")
            os.makedirs(data + "/config/groups"); os.makedirs(work)
            old = json.dumps({"version": 1, "pairs": {"乙甲": {"tier": 1}}})
            open(data + "/config/groups/pair_clf.json", "w", encoding="utf-8").write(old)
            open(work + "/pair_clf.new.json", "w", encoding="utf-8").write(json.dumps({"pairs": {"乙甲": {"tier": 2}}}))
            open(work + "/model.json", "w", encoding="utf-8").write("{}")
            ff.DATA = os.path.join(t, "data")
            a = argparse.Namespace(ws=os.path.join(t, "ws"), work=work, wsid="b", force=False, with_family=True, dry_run=True)
            ff.stage_register(a, {"name": "x", "chars": ["甲", "乙"], "pair_clf_context": []})
            self.assertEqual(open(data + "/config/groups/pair_clf.json", encoding="utf-8").read(), old)
            self.assertFalse(os.path.exists(data + "/config/groups/family"))
            a.dry_run = False; a.with_family = False
            ff.stage_register(a, {"name": "x", "chars": ["甲", "乙"], "pair_clf_context": []})
            self.assertEqual(json.load(open(data + "/config/groups/pair_clf.json", encoding="utf-8"))["pairs"]["乙甲"]["tier"], 2)

    def test_clusters_json_only_shown_cells_with_u(self):
        items = [{'key': '类01', 'label': 'x', 'n': 100, 'options': ['寇', '𡨥'],
                  'tiles': [['058:1:1:1', '/w/png/058_1_1_1.png', ''], ['058:1:1:2', '/w/png/058_1_1_2.png', '']]}]
        cj, dropped = ff.build_clusters_json(items, 'b', 'kou', 'abc', lambda k: 7 if k.endswith('1') else None)
        self.assertEqual(dropped, 1)
        self.assertEqual(cj['cluster_id'], 'abc')
        c = cj['clusters'][0]['cells']
        self.assertEqual(c, [{'book': '058', 'key': '058:1:1:1', 'u': 7, 'img': 'png/058_1_1_1.png', 'tail': False}])

    def test_emit_guard_blocks_none_mapped_to_char(self):
        spec = {'merge': {'戸': '戶'}}
        self.assertEqual(ff.emit_guard('a', {'char': '瓜', 'pick': '都不是本族字'}, spec)[0], False)
        self.assertEqual(ff.emit_guard('a', {'char': '瓜', 'pick': '混杂（要拆）'}, spec)[0], False)
        self.assertEqual(ff.emit_guard('a', {'char': '爪', 'pick': '𤓰'}, spec)[0], False)
        self.assertEqual(ff.emit_guard('a', {'char': '戶', 'pick': '戸'}, spec)[0], True)   # merge 后一致
        self.assertEqual(ff.emit_guard('a', {'char': '瓜'}, spec)[0], True)                  # 旧 gold 没 pick 不查

    def test_emit_via_and_shown_keys(self):
        import json, os, tempfile
        self.assertEqual(ff.emit_via({'cluster': 'c1', 'shown': True}), 'cluster_shown')
        self.assertEqual(ff.emit_via({'cluster': 'c1', 'shown': False}), 'cluster_follow')
        self.assertEqual(ff.emit_via({'cluster': 'c1', 'shown': None}), 'cluster_unknown')
        self.assertEqual(ff.emit_via({'char': '瓜'}), 'gold')
        with tempfile.TemporaryDirectory() as t:
            self.assertIsNone(ff.shown_keys(os.path.join(t, 'none.json')))
            p = os.path.join(t, 'items.json'); json.dump([{'tiles': [['1:1:1:1', 'x', ''], ['1:1:1:2', 'y', '']]}], open(p, 'w'))
            self.assertEqual(ff.shown_keys(p), {'1:1:1:1', '1:1:1:2'})


if __name__ == "__main__":
    unittest.main()
