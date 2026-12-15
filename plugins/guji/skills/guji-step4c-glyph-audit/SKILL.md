---
name: guji-step4c-glyph-audit
description: 第四步 4c 字形库自检：查字形库刻例里标错的字（同字不相像、形似他字），按簇出审阅页，改标或撤 AI／脚本来源的错例，出口抽样；含键漂（例图错位）检查、撤库欠 consumed 账、推库「作废 N 格人裁」处置。用户说"4c""字形库自检""体检字形库""库标错""刻例错标""lib_audit""撤刻例""只落指定列""键漂""失锚""ncc-check""consumed""作废人裁"时用。字形库入库用 guji-step2c-glyphlib；参校本对照用 guji-step4d-ref-compare。
---

# 4c 字形库自检

**这页是手册**；依据与历史在 [4c 与 4d 进入、出口与坑](../../knowledge/4-反馈迭代/特殊情况/4c字形库自检与4d参校对照.md)、[字形库维护与刻例](../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)；出页版式见[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)。

4a 压到后期，错放的字常是**库里刻例标错**造成的（如「巾」的刻例混进形似「也」的错标；一个错标「嵗」库例能带偏同册 22 格里 19 格的首选）。4c 查库、改库，**不改文本**。出口数字用户 12-06 定为 5%。

## 入口检查

- 4b 已出口（库标≠文本、漂移卡之类归 4c，不回 4b）；4c 与 4d 可并行，但**一书只留一条写库线**，别同时写库。
- 出页前每册过**两道硬门**：①刻例 u 对账（失锚不出页）；②字框外墨比（命中格改用格框加列图出）。库刻例图与现格重合 `drift_iou<0.5` 的先重取图或撤页（殿本首批 26 格 8 格错位，整页重发）；0.25 仍只报告。

## 顺序

1. **取库与权重**：`guji db pull` 拉库（要带 glyph.db），`guji model fetch` 取权重（缺权重旧版静默为空，现拒跑）。
2. **出清单**：用 `lib_selfcheck`（cv `clustering`）出清单，带票数档与标签和建议字的关系：`other／near` 才是标错候选，`variant` 并入码位核对，0–1 票不送审。体检也可用 skill `glyphdb-audit`；按**来源**查某字刻例里有无形似他字的错标。
3. **键漂体检（重切或换版之后做）**：`guji glyph-db ncc-check --books 15,16 [--human-only] [--sample 500] [--ncc-thr 0.8]`（只读，库图与现行包同格字块比 NCC，<0.8 进清单；`no_cell`、`no_lib` 不算错位，`no_cell` 占比高多半是本机没产物）。史記 482 个人裁例只 2 例错位，**定期抽查比全量划算**。`text-check` 的 `key_drift` 只报不拦（用户 12-10 定）。
4. **清单分三类**：库标错→改标；库标对、只是刻形不同→保留；格号对不上（半格 8b／20a、旧 rev 编号）→先查旧实例再决定撤库。
5. **判错标的规矩**：**不用字体模板本字名次**（污损、粗体、残画会拉坏名次，三书 46 格里 37 格原标其实对）；键漂判据只挑候选，**必须看原页图定**；改库例标签前先看刻形、再扫全书含这个字的 glyph_match 候选估影响面；拿不准的（嵗／歳／歲）交人定或在 codepoints 暂归一，库例保持刻形；扩样本时正例必须独立看 ≥1 倍原图确认，别直接取清库扫描的候选（循环偏差）。
6. **出页**：按簇判、带列图，一页 ≤15 分钟：`guji review-pages build lib_audit`；发页前真点一格读回。人点预算走 Book 队列。
7. **落事件**：`guji review-pages pair-events lib_audit …`（先 dry-run）；点选和会员票记人裁，agent 自判记 `ai`。**改库只走 `glyph_audit` 事件**（撤例、改标、撤例保留人裁），不手改库。AI 级的改标、撤库走 `guji glyph-db ai-audit --level ai`；`guji glyph-db keep-human` 只认人裁（事件 actor 一律写 user，清单行带非 human 的 `level` 直接报错）。
8. **撤例规矩**：只撤 AI／脚本来源且图不符的刻例，**人裁来源的不动**；撤后从 `glyph_match` 起对受影响页重算。
9. **推库**：先 `guji db push --with-glyph --dry-run` 看四表 delete：改标签带出等量 exemplars delete＋evictions insert 是正常的，其余 delete 要停下查；有要作废人裁的清单交用户点头，才带 `--approve-voids <指纹>`。
10. **出口**：复抽送审的 A 档 other／near **60 格，错 ≤3，失锚 0、键漂「原标错」0**。起点抽样错率可能很高（史記 46%），所以先送 A 档。

## 直接对库生效的撤库要记 consumed 账

不走 collect、直接对库生效的撤库、改库事件（evict、rebind 回库撤、glyph_audit 一类），生效后**同一步**把事件写进 `feedback/consumed/<…>.jsonl` 并推库。否则任何带自动落库的 `db sync` 都会重放它，把之后按人裁回库的例再撤一次，推库闸报「作废 N 格人裁」（史記 12-09 欠账 743 条、作废 370 格）。

## 推库报「会作废 N 格人裁」怎么办

**不强推，不加 `--approve-voids`，不把本地多出来的 consumed 改动推上去。** 先 `scripts/sync_void_precheck.sh <工作区>`（演练）分类；是旧账重放就补账：`guji db sync -w . --only feedback/consumed/glyph_audit.jsonl --no-admit --no-glyph`；真要作废人裁才要用户点头。当场想先落文本：干净数据目录、collect／sync 带 `--no-admit`（只落文本不碰库）。详见[撤事件与推库闸](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)。

## 其他入库、推库小坑

- **字块缺失**：入库要裁字块，没有该页 `char_patch` 缓存会跳过但事件照记已消费。补法：有包的机器上 `products pack fetch <册>` → `cache warm --book <册> --pages <页>` → 写一条同内容新事件 → `events route`；磁盘紧就一册一册来。
- **StaleBase**：`guji db sync --with-glyph --no-admit --dry-run` 看对方改了什么，再去 `--dry-run` 合并；不要 `pull --force`。
- 本地 glyph_store 有改动时 `db pull` 被挡，用 `db sync --no-admit`；D1 过载 503 退避重试（90／180／360 秒）。
- 缺 u 被拒：`guji uid stamp <文件> --write`（v0.8.0 起单字 confirm 在 `decisions/pending/`，缺 u 的补 u 后再 `db push`）。
- 字框偏小（淡笔画被收掉）的格，红框用格框加列图；画框用字框 `bbox_page`（`box='char'`），不用 `quad_page`，也不要在列图外用 `bbox_col`。
- 已出版册钉了几列后只落那几列：`guji land --only-pages 页:列`，先只读计划（[做法与坑](../../knowledge/4-反馈迭代/特殊情况/已出版册只落指定列-land-only-pages-的做法与坑.md)）。
- 外来墨：nb、ncc、loo 三个机检分**都没把真外来墨富集出来**，别拿它们当撤库依据；盲读认字顺带挑出的疑库标错挂网站复审，不直接撤。

## 要问用户

撤库、改标属流程内，直接做、做完报；**要作废人裁的清单交用户点头**（`--approve-voids`）。审阅页让用户点走 Book 队列。

## 脚本与页入口

`lib_selfcheck`、`guji glyph-db ncc-check／keep-human／ai-audit`、`guji review-pages build lib_audit`、`templates/review-page-ctx/ctx_strips.py`、`scripts/sync_void_precheck.sh`。

## 经验页

[4c 与 4d](../../knowledge/4-反馈迭代/特殊情况/4c字形库自检与4d参校对照.md)、[字形库维护与刻例](../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)、[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)、[撤事件与推库闸](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)。
