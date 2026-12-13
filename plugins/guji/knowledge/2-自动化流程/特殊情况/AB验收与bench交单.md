---
step: 2a, 2b
applies_to: 0.7.x
updated: 2026-12-13
source: 2026-12-13 补 --pin；2026-12-10 由经验收件箱 6 条合并：CV1 A/B 验收与版面线两周复盘（12-09）；GM2 cut-bench 1.9.0 重标（12-05～07）与 bench 缩写 sha（manager #2126 #2150）；汉书 01 round-check（12-06）；汉书 02 大册分段交单与 text-check（12-06）
---

# A/B 验收、bench 与交单的坑

主流程见 [2-自动化流程/主流程](../主流程.md)；bench 读法见 [待审统计与benchmark用法](../待审统计与benchmark用法.md)。

## A/B 验收：两臂各用独立产物目录

- 「关、开结果一样」多半是「关」那臂沿用了「开」的上游产物。每臂新建 `GUJI_PRODUCTS_DIR`，各自 `--force --from <被测步>`，核两臂产物的 params 确实只差被测键。一键脚本 `scripts/ab_step_compare.py`（写册 yaml 哈希与实际命令，对比 row_segment 各列格数、kind 和 border_detect vline_filled）。
- 要含 torch 的环境：无 torch 时 Step3 走旧规则，结论不能当验收。
- 要真实册配置：云端没有中心库册 yaml 时 column_grid 等缺省，开关前后逐位相同。验收请有真实配置的书线做，或要对方给完整命令（含 `--override`、`--params`）。
- 先确认金标谱系能区分两臂：金标来自某一臂的冻结产物时，bench 判不了优劣。dataset 金标要记来自哪臂、哪个算法版本。
- 改第一步（版面）产物，护栏要连下游切字 bench；版面 bench 测不到切字敏感度。
- 判据至少在三套不同版式的书上量过才谈缺省；只在一书准的当建议，不接闸。
- 多线接力的结论，以做了更多对照臂、给出完整命令的一方为准，别急着写进经验。
- 版面 PR 固定附三项：layout_bench、cut-2d／cut-gate、殿本逐字节同（sha）。

## bench 交单

1. `--dataset-ref` 一律写完整 40 位 sha（先 `git rev-parse`）。缩写 sha 执行机取不到，12-05 一次 45 单全作废；manager #2126 起交单拒收缩写，#2150 起 `job retry` 也校验。重交后把旧单 cancel。
2. `--manager-min` 手写，缺省取本机 dev 号，执行机没有这个版本就没人领单；要可复现（评测、重标）改用 `--pin X.Y.Z` 钉死恰好这一版（`guji pipeline job submit-round --pin`，单子字段 `manager_pin`）。
3. 跑完先核 `skipped_pages=0` 和分母变化；分母变了在基线 note 写明。
4. 金标变与 cv 变要有对照臂（同 cv 旧金标各跑一份）。
5. 计分口径变了，基线等含该改动的正式版再重标。
6. 升基线前 `promote --dry-run`，只升该升的单。

## round-check：新包对旧 main

方向写明：新包对旧 main，不是反过来；报红先核方向与两个包的时间。没带 `--ledger` 时台账不参与，报告里明说。

## 大册与升版

- 大册某步被 -9 杀（汉书 02 glyph_near 在 182/195 页两次）：分段交单，p1–100 先出包（缺铺底加 `--no-base-check`），第二段 `--base <第一段包> --after`。cv v0.10.35 已修该处内存泄漏；再遇到先分段，仍被杀报 CV。
- 升版或换钉前 `text-check` 先干跑看 admissions 数；数量骤降先查书的 `sources.jsonl` 有没有本书 v2 来源行，别 `--apply`（manager #1976 修过一次清空 admissions 的事故）。
