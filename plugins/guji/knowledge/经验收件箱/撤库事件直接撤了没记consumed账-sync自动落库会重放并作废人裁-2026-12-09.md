---
step: 4a
applies_to: all
updated: 2026-12-09
source: 史記收单 12-09，GM4 collect-all 被闸挡下；11-27 rebind-audit 撤库
---

# 撤库事件直接撤了、没记进「已消费」账，之后 sync 自动落库会把它重放，并作废后来回库的人裁

## 现象

GM4 云端收单（collect-all）连跑几趟都没落格：41、37 册推库被闸挡下，报「本地多出 12 个 consumed 文件，推库会作废 370 格人裁」，缺省拒推；非 reset 的缓存工作区同样卡在「12 个文件改了未推」。结果网站上点的票、AI 钉、重切文本都落不进 book-text。

## 根因

- 11-27 CV0 经 Sheldon 同意，撤回库里贴错的刻例图：glyph_audit 撤库事件 rebind-audit-1127-evict（719 条）、-evict2（20）、rebind-audit-1129-evict（4），共 743 条。
- 当时是**直接撤的库**（evictions 已生效），但这批事件**没记进中心库的 consumed 账**（`feedback/consumed/glyph_audit.jsonl` 里没有）。
- 之后有 370 例按人裁重新回了库。
- 谁跑带自动落库的 `guji db sync`，本地就会把这 743 条「未消费」的撤库事件当新事件重放，把那 370 例再撤一次，闸算出「作废 370 格人裁」。与当天的推库无关，是旧账欠着。

## 当场绕过

另起干净数据目录，丢掉本地那批 consumed 文件，collect／sync 带 `--no-admit`（或 `GUJI_AUTO_ADMIT=0`），不加 `--approve-voids`：只落文本，不碰字形库。

## 根治（Sheldon 2026-12-09 同意）

把这 743 条补记为「已消费」：`guji db sync -w . --only feedback/consumed/glyph_audit.jsonl --no-admit --no-glyph`。不改字形库、不动人裁；本地演练后重放归零、无作废。

## 补账后的结果

12-09 22:40Z 已补记 743 条（中心库 rev 2355972）；空目录单拉读回 consumed/glyph_audit 共 1328 行、743 条都在；dry-run 不再重放、无作废。推库命令被本机权限层拦时，按规矩等用户本人点头，不换命令绕。

## 下次怎么避免

1. **凡是不走 collect、直接对库生效的撤库／改库事件（evict、rebind 回库撤、glyph_audit 一类），生效后必须同一步把事件写进 consumed 账并推库**，否则等于欠账，以后任何带自动落库的 sync 都会重放。
2. 直接撤库做完，立刻在干净目录跑一次 `guji db sync --dry-run`（不加 `--approve-voids`），看有没有「作废人裁」；有就说明账没补齐。
3. 看到「作废 N 格人裁」一律不强推：先查这批事件的来源和 consumed 账，判断是旧账重放还是真要作废；真要作废人裁才是要用户点头的事。
4. 工具层已防住（GM2，manager dev d21070e，随下次 manager 发版生效）：`rebind-audit --apply` 撤库时同步写 evict 事件并记 consumed；`db sync` 自动落库遇到「早于现行库、且会作废人裁」的旧撤库事件时跳过并告警，不再等闸拦。旧版 manager 上仍要按上面 1–3 手工防。
