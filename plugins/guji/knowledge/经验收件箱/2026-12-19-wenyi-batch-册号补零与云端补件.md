---
step: 3a
applies_to: 0.8.29
updated: 2026-12-19
source: 后汉书 3a 日曰/己已巳/千干 146 格（WYG 后汉书线）
---
# wenyi-batch 在「册号补两位」的书上的坑（后汉书 12-19，放行 60 格）

- 册号 1–9 在后汉书里是**补零两位**（`01`…`09`，cell 前缀 `01:121:1:6b`，notes 文件 `01.jsonl`）。`wenyi-batch prep` 的 cells.json 若写不带零的 `"vol":"1"`，finish 会写出 book=`1` 的 confirm 与 `notes/1.jsonl`，对不上库里已有的 `01`。汉书是三位册号（`032`），那页写「不带前导零」是汉书的口径，别照搬：**以书的 cell 前缀与 `feedback/notes/` 文件名为准**。
- 但 prep 按 `<vol>.char.json` 找 book-text，补零册要在临时目录给 `1.char.json → 01.char.json` 建软链再 `--book-text` 指过去；prep 之后把 cells.json／ctx.json 的 vol 与 cell 改成补零，**必须重跑 `gate`**（finish 读 gate.json，不读 ctx.json），再 finish。已推库前发现错了：删 `rulings/<批>.jsonl`、`decisions/pending/<批>-*-confirm.jsonl`，从 notes 里去掉本批行再重做。
- `finish --fetch` 对不补零的 `1` 会报「R2 里没有 1 的产物包」；改用 `--products products`（本机已取 main 包）。
- wheel 安装的 manager 没带 `tools/dianjiao/write_notes.py`（finish 写 notes 要它）：把检出（如 /opt/guji-manager-seed/tools）软链到 runtime 的 site-packages/tools。
- 两路盲判：6 个 general-purpose 子会话并行（每组 A、B 各一个，只给读 blindA/B.txt），146 格约 2 分钟；放行 60/146。
- 产物里取不到窗口的格（页被 excluded）finish 仍写 confirm 但不写 ruling，要手工从 confirm 文件与 notes 里去掉，否则 notes 谎称已放行。
- 推库：`db sync --only <rulings 与 notes 文件>`（decisions/pending 不用列，随后一次普通 `db sync` 会推）。
