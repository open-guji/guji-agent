# 撤库事件没记 consumed 账，会在 sync 自动落库时被重放（史記 2026-12-09）

- `guji db sync` 缺省顺带落库：`feedback/consumed/glyph_audit.jsonl` 里没有的 glyph_audit 事件都会被当成没处理过，重放一遍。
- 史記 11-27 撤回库里贴错图（743 条 evict）是直接改 glyph_store 撤的，没记 consumed；之后 370 例按人裁又回了库。12-09 收单线一跑 sync，就要把这 370 例再撤，作废闸报「作废 370 格人裁」拒推，收单卡了几个小时。
- 修法：先核对 evictions.jsonl 里事件早已生效，再给这些事件补 consumed 行（note 写明原因），只推这一个文件（`--only … --no-admit --no-glyph`）；推之前 `--dry-run` 看 `glyph_admit.glyph_audit.events` 归零、无作废。改中心库账要用户点头。
- 避免：改字形库一律走事件＋正常消费；万一手工改了库，同一次把 consumed 行补上。撤库、改库后跑一次 `db sync --dry-run`，glyph_audit 待落数应为 0。
- 看到「推库会作废 N 格人裁」：先查是不是旧事件被重放，不要 `--approve-voids`，也不要推本地多出来的 consumed 改动；临时可用干净数据目录＋`--no-admit`（或 `GUJI_AUTO_ADMIT=0`）只落文本。
