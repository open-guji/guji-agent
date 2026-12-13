---
name: guji-step4c-glyph-audit
description: 第四步 4c 字形库自检：查字形库刻例里标错的字（同字不相像、形似他字），按簇出审阅页，改标或撤 AI／脚本来源的错例，出口抽样。用户说"4c""字形库自检""体检字形库""库标错""刻例错标""lib_audit""撤刻例""只落指定列""键漂""失锚"时用。字形库入库用 guji-step2c-glyphlib；参校本对照用 guji-step4d-ref-compare。
---

# 4c 字形库自检

4a 压到后期，错放的字常是**库里刻例标错**造成的（如「巾」的刻例混进形似「也」的错标）。4c 查库、改库，不改文本。出口数字用户 12-06 定为 5%。

## 顺序

1. **进入条件**：4a 已过。出页前每册过两道硬门：刻例 u 对账（失锚不出页）、字框外墨比（命中格改用格框加列图出）。库刻例图与现格重合 `drift_iou<0.5` 的先重取图或撤页。
2. **出清单**：`guji db pull` 拉库、`guji model fetch` 取权重（缺权重旧版静默为空，现拒跑）后，用 `lib_selfcheck` 出清单，带票数档与标签和建议字关系（`other/near` 才是标错候选，`variant` 并入码位核对，0–1 票不送审）。体检也可用 skill `glyphdb-audit`。
3. **清单分三类**：库标错→改标；库标对、只是刻形不同→保留；格号对不上（半格、旧编号）→先查旧实例再决定撤库。按**来源**查某字刻例里有无形似他字的错标。
4. **出页**：按簇判、带列图，用 `guji review-pages build lib_audit`；发页前真点一格读回（[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)）。
5. **落事件**：`review-pages pair-events lib_audit`（先 dry-run）；改库只走 `glyph_audit` 事件（撤例、改标、撤例保留人裁），不手改库。
6. **撤例规矩**：只撤 AI／脚本来源且图不符的刻例，**人裁来源的不动**；撤后从 `glyph_match` 起对受影响页重算；先 `db push --dry-run` 看会不会作废人裁。
7. **出口**：复抽送审的 A 档 other／near 60 格，错 ≤3，失锚 0、键漂「原标错」0。

## 坑

- 推库报「会作废 N 格人裁」：多半是旧撤库事件被重放，先跑 `scripts/sync_void_precheck.sh`，不要 `--approve-voids`（[撤事件与推库闸](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)）。
- 字框偏小（淡笔画被收掉）的格，红框用格框加列图；画框用字框 `bbox_page`（`box='char'`），不要用 `quad_page`，也不要在列图外用 `bbox_col`。
- 已出版册钉了几列后只落那几列：`guji land --only-pages 页:列`，先只读计划（[做法与坑](../../knowledge/4-反馈迭代/特殊情况/已出版册只落指定列-land-only-pages-的做法与坑.md)）。
- 一书只留一条写库线，4c 与 4d 可并行但别同时写库。

## 脚本与页入口

`lib_selfcheck`（cv `clustering`）、`templates/review-page-ctx/ctx_strips.py`、`guji review-pages build lib_audit`、`guji glyph-db keep-human／ncc-check`、`scripts/sync_void_precheck.sh`。

## 经验页

[4c 与 4d 进入、出口与坑](../../knowledge/4-反馈迭代/特殊情况/4c字形库自检与4d参校对照.md)、[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)。

## 要问用户

撤库、改标属流程内，直接做；**要作废人裁的清单交用户点头**（作废硬闸，带 `--approve-voids <指纹>`）。审阅页让用户点走 Book 队列。
