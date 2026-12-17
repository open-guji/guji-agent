# 史記补分段分标题（2026-12-17）

仅补 punct 线的 heading／break，不动点号。路径写死史記（988g3f0wsu），换书要改 `D`、卷首正则、维基页名。

1. `fetchwiki.sh`：抓维基文库「史記 (維基文庫點校本)/卷NNN」原文（带说明性 UA，每卷间隔 2 秒，被限速就等）。
2. `stageA.py`：按列规则识别 卷首（欽定四庫全書／史記卷N／作者行／篇题第N）、考證题、卷末页脚、序目錄附录标题，生成标题符（卷＝#，篇与考證＝##）和分段符；标题行内的句读去掉。
3. `stageB.py`：把维基点校本的自然段用编辑距离对位到殿本正文格，相似度低于 0.75 的卷（年表、天官书等字格缺的卷）整卷不分段。
4. `apply.py`：合并写回 punct（一行一条），再用 `bump_original.py --line punct --level patch`、`build_texts_index.py`、`local_check.py --dev`。
