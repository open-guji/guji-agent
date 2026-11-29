#!/usr/bin/env python3
"""把插件戳 +1，同步改 STAMP 文件和 guji-hello skill 里的那一行。

用法：python3 scripts/bump_stamp.py [说明]
改完提交推送，各账号、各机器再跑 /guji:guji-hello，看戳有没有跟上。
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent / "plugins" / "guji"
stamp_file = ROOT / "STAMP"
skill = ROOT / "skills" / "guji-hello" / "SKILL.md"

n = int(stamp_file.read_text(encoding="utf-8").strip() or 0) + 1
note = " ".join(sys.argv[1:]) or "测试"
when = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")  # 用 UTC：Windows 的 Python 不带时区数据

text = skill.read_text(encoding="utf-8")
new, k = re.subn(r"\*\*guji 插件戳：STAMP=.*?\*\*", lambda _: f"**guji 插件戳：STAMP={n}（{when} UTC，{note}）**", text)
if k != 1:
    sys.exit("guji-hello SKILL.md 里没找到戳那一行")
stamp_file.write_text(f"{n}\n", encoding="utf-8", newline="\n")
skill.write_text(new, encoding="utf-8", newline="\n")
print(f"STAMP={n}（{when}，{note}）")
