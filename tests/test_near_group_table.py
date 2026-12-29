"""字组与模型总表：两份生成文件互相对得上；核对时只有时间行不同不算过期。"""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins/guji"
spec = importlib.util.spec_from_file_location("near_group_table", ROOT / "scripts/near_group_table.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


def test_generated_files_agree():
    rows = [x.split("\t") for x in T.TSV.read_text(encoding="utf-8").splitlines()]
    assert rows[0] == T.HEAD and all(len(r) == len(T.HEAD) for r in rows)
    md = T.MD.read_text(encoding="utf-8")
    assert re.search(r"一共 ([\d,]+) 组", md)[1].replace(",", "") == str(len(rows) - 1)
    assert {r[3] for r in rows[1:]} <= set(T.ORDER)
    assert len({r[11] or r[0] for r in rows[1:]}) == len(rows) - 1


def test_check_ignores_stamp_only():
    row = ["甲乙", "不同的字", "全局登记表", "没有模型", "x", "", "", "", "", "", "", "", "单对", ""]
    a, tsv = T.render([row], [["全局", "m", "1 组", "h"]], "0.0.1")
    b, _ = T.render([row], [["全局", "m", "1 组", "h"]], "0.0.2")
    assert T.body(a) == T.body(b) and a != b
    c, _ = T.render([row, row], [], "0.0.1")
    assert T.body(a) != T.body(c)
    assert tsv.count("\n") == 2
