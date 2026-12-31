---
name: 圈号符号放行-symbol_shape要先开5-b符号字表
description: 图上是清楚的圈（○）却一直待审、库首位是巴/說/爲等：先查书层 font.charset.symbols，再看判形
step: 4a
applies_to: all
updated: 2026-12-10
source: 康熙字典第3册 12-10
---
# 圈号 ○ 放行：卡在 5-b 字表没收符号（KX 第3册，12-10）

**现象**：康熙字典第3册约 15 格图上是清楚的圈，待审原因 `ref_gap`、库首位 巴/說/爲/白/向，`symbol_shape` 缺省已开却不触发。

**根因**：`_symbol_shape_pass` 要「格往符号上靠」才交判形，三条路：整理本此位是 ○、格字在 `symbol_shape_from`（口囗□日曰四〇◯）、或 `evidence.symbol` 提示。库首位是 巴/說 时只剩第三条。`evidence.symbol` 由 `symbol_review` 写，来源是 5-b `rare_candidates` 按图首位是符号；而 5-b 字表只有册配置 `font.charset.symbols: true` 才收符号（符号余弦 ≥0.93 且高过最像的汉字才留，挪到最前）。KX 没开，候选里根本没有 ○（实测 p18 14a 的 5-b 首位是 口 0.918），所以无提示、通道不触发。不是代码缺口，不需要「参校位空就送判形」——ref_gap 本身不是证据，真正的第二证据是「5-b 符号门槛（嵌入余弦）＋判形（环带、方圆、四角）」两路独立。

**做法**：
1. 书层 `font.charset.symbols: true`（`config/charset/symbols.tsv` 的符号并进 5-b 基集；字表变了要重跑 5-b，即从 `rare_candidates` 起重放，至少含涉事页）。
2. 重放后 `symbol_review` 给这些格标 `symbol` 提示，`symbol_shape`（缺省开）判闭合圈／断口圈 → 放行 ○（通道 `symbol_shape`，evidence.symbol_shape 带 aspect/in_band/center/cov）。
3. 只放 ○（`config/symbol_admit.tsv` 登记的符号）；□ ◎ ⊙ △ 等一律送审。

**圈里有字（圈增、圈二、圈九）**：不走此通道——判形要圈心无墨（center ≤0.05），圈里有字天然不过，留审是对的。它们不是符号字，是字头行的结构标记（见 KX 经验「带框字」线，圈内只可能是「增」或笔画数），等 CV2 的 `frame_detect` 接入后作结构标记处理，别当正文字放。参校本此位有「增/二」也不要靠 symbol_shape 放。

测试：cv `tests/decide/test_seed_admit_symbol_shape.py::test_ref_gap_lib_char_not_symbol_uses_5b_hint`（dev 7ef140a）。
