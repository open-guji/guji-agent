---
step: 4a
applies_to: all
updated: 2026-12-04
source: 史記 398 条遗留 AI 网站票核对（GM2 12-04）；GM4 对照 cv `feedback/events.py` 整理
---

# 判一条事件是 AI 还是人裁：看 level 和批次覆盖表，不看 actor

## 结论

一条事件算不算「人裁」、「AI 钉」，**不要凭 `actor` 或投票人名猜**。认两样东西，顺序如下（cv `events.event_level`）：

0. 事件 `kind` 是 `vision_check`、`ctx_ruling`、`vis_glyph`、`wenyi_glyph` → 直接不算钉（`event_level` 最先看 kind）。
1. `payload.source` 是模型判断来源（看图、文意）→ 不算钉（`None`）。
2. 批次名（`~` 前的部分）以 **`LEVEL_BATCH_OVERRIDES`** 的前缀开头 → 一律算 **ai**，**压过 `payload.level`**。表里现有 `SJ-settle-1127-`、`SJ-circle-1127-`、`SJ-lac-1129-`、`SJ-pua-1129-`、`ZM-cmpqc-`、`SJ-cmp-1201-`、`SJ-歸一-1127`、`SJ-tail-1201-`（以 cv 源码为准，会增）。
3. 否则取 `payload.level`（human／ai；`machine` 不算钉）。
4. 都没写的才退回旧规则：`actor` 不是 model → human；actor 是 model 的看批次是否在 `HUMAN_MODEL_BATCHES`。

中心库 `events.level` 虚拟列、manager `feedback/levels.py`、cv 三处是同一张表，改一处要三处同改。

## 例子（史記 398 条遗留 AI 网站票）

- 389 条（`SJ-settle-1127`、`SJ-circle-1127`）在 `LEVEL_BATCH_OVERRIDES` 里，早就是 level=ai，按 AI 钉对待；
- 9 条 `H-fill-*` 是用户在新字确认卡上点的、Claude 代写，没写 `payload.level`、actor=user，走上面第 4 条判 human，不改不撤。
- 同样，史記 `SJ-歸一-1127*` 共 2,138 条（`SJ-歸一-1127` 2,131＋`1127b` 6＋`1127c` 1，覆盖表按前缀都认）actor=model 却写了 level=human，是误写，靠覆盖表按 ai 算。

## 严格口径要另记：按 u 绑格和「人跳过」

cv `events.is_user_ruling` 比上面更严，只用在**按 u 绑格**和 `human_chars` 的「人跳过」：`actor` 必须是 `user`（actor=model 不管 `payload.level` 写什么都不是人裁）、`event_level` 是 human、`payload.by` 不以 `anon:` 开头（白名单例外）。所以「level 列说了算」只对一般的人裁／AI 钉判断成立；要借 u 绑到现格、或要用 skip 盖旧钉，还得 actor=user。

## 怎么用

- 算「待审里有多少是 AI、有多少是人」「推翻人裁要不要出卡」：先按 `event_level` 分，不要按 actor 或票人名。
- 新建一批要当 AI 处理但 actor 不好改的，在批次名上走覆盖表（要改 cv、manager、中心库迁移三处），或直接把 `payload.level` 写成 ai。不要靠 actor。
- 写 confirm／人裁事件一律带 level／by／channel 三字段。
