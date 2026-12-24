import contextlib
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest

D = pathlib.Path(__file__).parents[1] / "plugins/guji/templates/cluster-judge"
spec = importlib.util.spec_from_file_location("check_cluster", D / "check_cluster.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


class T(unittest.TestCase):
    def _run(self, major, gtype="", types=None):
        g = {"gid": "g1", "pair": "宜冝", **({"type": gtype} if gtype else {}), "cells": [{"k": "2:1:1:1", "u": 5, "ctrl": "", "loc": {"ws": "w", "vol": "2"}}]}
        doc = {"data": {"gid": "g1", "major": major, "status": "clicked", "ex": [], "shown_cells": ["2:1:1:1"]}}
        with tempfile.TemporaryDirectory() as t:
            e, p = pathlib.Path(t) / "e.json", pathlib.Path(t) / "p.json"
            e.write_text(json.dumps([doc]))
            p.write_text(json.dumps({"groups": [g]}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                cc.main(str(e), str(p), [], types)
        return [line.split("\t") for line in out.getvalue().splitlines()]

    def test_unclear_cluster_is_not_a_character(self):
        rows = self._run("__unclear__")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][4], "")            # 字列为空，不是 __unclear__
        self.assertEqual(rows[0][5], "转待审")        # 类型没填按同义异体：转待审

    def test_unclear_by_pair_type(self):
        self.assertEqual(self._run("__unclear__", gtype="variant")[0][5], "转待审")
        self.assertEqual(self._run("__unclear__", gtype="near")[0][5], "交AI按文意")
        self.assertEqual(self._run("__unclear__", gtype="near", types={"宜冝": "variant"})[0][5], "转待审")  # --types 覆盖页数据
        self.assertEqual(self._run("__unclear__", types={"宜冝": "near"})[0][5], "交AI按文意")

    def test_old_ctrl_ignored_no_recheck_needed(self):
        g = {"gid": "g1", "pair": "宜冝", "cells": [{"k": "2:1:1:1", "u": 5, "ctrl": "冝", "loc": {"ws": "w", "vol": "2"}}]}
        doc = {"data": {"gid": "g1", "major": "宜", "status": "clicked", "ex": [], "shown_cells": ["2:1:1:1"]}}
        with tempfile.TemporaryDirectory() as t:
            e, p = pathlib.Path(t) / "e.json", pathlib.Path(t) / "p.json"
            e.write_text(json.dumps([doc])); p.write_text(json.dumps({"groups": [g]}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                cc.main(str(e), str(p), [], None)
        rows = [l.split("\t") for l in out.getvalue().splitlines()]
        self.assertEqual(len(rows), 1)          # 旧页的 ctrl 不再让整簇退回、也不被跳过
        self.assertEqual(rows[0][4], "宜")

    def test_chosen_character_is_kept(self):
        rows = self._run("宜")
        self.assertEqual(rows[0][4], "宜")
        self.assertEqual(rows[0][5], "可落")


if __name__ == "__main__":
    unittest.main()
