# 入库发布、冷启动、撤库与键漂、升钉

[../SKILL.md](../SKILL.md) 的长命令表。依据：[字形库维护与刻例](../../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)、[glyph-coldstart README](../../../templates/glyph-coldstart/README.md)。

## 一、入库与发布（顺序固定）

```bash
guji db pull                                   # 不加 --no-rebuild；确认 behind=0
guji db push --with-glyph --dry-run            # 只增不删；看 glyph_exported 与四表 delete
guji db push --with-glyph
guji glyph-db snapshot --pin N                 # 快照必须对得上中心库某 rev（先 push）
guji glyph-db snapshot-upload --pin N          # 先 dry-run 看清单
guji glyph-db snapshot-upload --pin N --execute
guji glyph-db pin-verify --pin N               # upload 之后才能 verify
# 册 yaml 钉新 g（glyph_pin）→ 下一轮从 glyph_match 起跑；每轮只钉一个 g
```

- 设 `GUJI_ACTOR`，带 `--with-glyph`；不开 allow-delete／shrink。D1 过载 503 退避重试（90／180／360 秒）。
- StaleBase：`guji db sync --with-glyph --no-admit --dry-run` 看对方改了什么，合并后自动推；**不要 `pull --force`**。本地 glyph_store 有改动时 `db pull` 被挡，用 `db sync --no-admit`。
- 缺 u 被拒：`guji uid stamp feedback/events/<批>.jsonl --write`（v0.8.0 起单字 confirm 在 `decisions/pending/`，缺 u／缺 cellKey 的补 u 后再 `db push`）。
- 字块缺失（没有该页 `char_patch` 缓存，入库跳过但事件已记消费）：有包的机器上 `products pack fetch <册>` → `cache warm --book <册> --pages <页>` → 写一条同内容新事件（不能重 route 已消费的那条）→ `events route`；磁盘紧一册一册来。
- 裁定事件不会自动进字形库，要 `guji events route` 落库；route 后不要跑 `rebuild --no-replay`（人裁被冲掉；踩了 `db pull --force` 再 route）。

## 二、冷启动一条龙（新书零刻例，templates/glyph-coldstart）

1. 整册头尾跑一遍（`job submit`，不用 `--from glyph_match` 接旧包）。
2. `select_cells.py`：对位一致＋不在排除表＋cov≥0.9＋本库刻例少；排除表来自 guji-step2d-near-groups，A 同词异体、N 形近异字一律剔。
3. `gate.py` → 读图 → `compare.py`：≥100 格、确认错 ≤1% 入库。
4. `admit.py`（云端命令单；先 `--dry` 看过滤统计：格底／格顶被截、墨量不足、异体对）：写 confirm 事件（actor=model、source auto），批名 `H-<g>-<日期>`，可按批撤销。
5. 发布（上节）；册配置 `glyph_pin` 升到 N，头尾整跑，用 `templates/exit-check` 对比放行率与原因码。
6. 聚类抽查：每个标签字样本聚类，≥5 格不同形的小簇挂起。

盲读闸只核「入库标签字与格图一致」，不是 AI 二选一放行，也不判混用字组；码位真归一／暂归一不自判，攒成一张卡问用户。

## 三、撤库、键漂、清库

- **键漂查**：`guji glyph-db ncc-check --books 15,16 [--human-only] [--sample 500] [--ncc-thr 0.8]`（只读；库图与现行包同格字块 NCC<0.8 进清单；`no_cell`、`no_lib` 不算错位，`no_cell` 多说明本机没产物）。`text-check` 的 `key_drift` 只报不拦（用户 12-10 定）。
- 改库例标签前：先看刻形，再扫全书含该字的 glyph_match 候选估影响面；拿不准的（嵗／歳／歲）交人定或在 codepoints 暂归一，库例保持刻形。扩样本时正例必须独立看 ≥1 倍原图确认。
- **直接对库生效的撤库要记 consumed 账**：evict／rebind 回库撤／glyph_audit 一类生效后，同一步写进 `feedback/consumed/<…>.jsonl` 并推库。看到推库闸「作废 N 格人裁」先查来源，旧账重放就补账：`guji db sync -w . --only feedback/consumed/glyph_audit.jsonl --no-admit --no-glyph`；当场绕过用干净数据目录、collect／sync 带 `--no-admit`，不加 `--approve-voids`。
- 大批量 relabel／evict 前先查这些格有无现行人裁，有就同批补写。
- `guji glyph-db keep-human` 不认 specs 里的 level，事件 actor 一律写 user；AI 级改标、撤库走 `guji glyph-db ai-audit --level ai`；清单行带非 human 的 `level` 时 keep-human 直接报错。
- 旧版撤库后核字形库账本 evictions 行数确实增加。

## 四、放行格回库（只在完整副本跑）

执行机是部分副本，回库被拒是护栏按设计，不要用排除变量豁免。云会话按：`db pull → products pack fetch → model fetch → backfill（先不带 --apply）→ 抽图 → --apply → db sync --dry-run → db sync`（整拉一本书约 3 分钟，回库约 4 分钟，sync 传几千张图要二十多分钟）。出新 `g` 前抽查最近回库批次（库例头可能是邻格的图）。云端跑历史册边跑边清下载缓存（`~/.cache/guji-data/sha256` 会涨到十几 G）。

## 五、升钉与发版

1. 到安全停点再升：没有在跑的收单、重跑、推库；各书错开写库；收单线最后升。
2. 升后第一次 `db pull` 遇「本机 glyph.db 是空库」：按提示 `db pull --force` 重建，别加 timeout。
3. 读回版本号（`pip` 元数据和 `guji --version`）、册层 yaml 与钉子账的 corpus 号，不一致撞 CorpusDrift 要重钉。
4. 放行规则下沉到 cv 会让待审回升：升钉前后各记一次网站口径待审数，报数写明来源。
