---
step: 4a
applies_to: all
updated: 2026-12-31
source: 原页未写出处，2026-12-31 补文首字段
name: 重切升版后AI钉掉绑
description: 切分类升版整册重切后 AI 文意裁定掉绑（unanchored）的成因与固定做法
---
# 重切升版后 AI 钉掉绑（WYG 三國志 12-16，33 格）

- 成因：cv bindings 对 level=ai、只带 `anchor.u`、无框的裁定，旧口径不按 u 认格（防 MJ「鼠」误绑），走时间戳老路径；整册重切把 `cur_start` 推到今天，更早的 AI 裁定全判 unanchored。
- 根治（CV0，cv #2815）：AI 钉也按 u 找现格；级别规则不变（AI 不压人裁）。manager 写 AI confirm 时另补 `anchor.bbox`（`u_stamp.stamp_ai_bbox`，尽力而为）。
- 固定做法：**重切类升版后先 `guji uid advance <册>`，再从 seed_admit 补跑**。身份账只在 hooks.finished／标 main 时前进，不先 advance，seed_admit 查不到新切分的 u，只带 u 的人裁和 AI 钉仍走老路径。
- 补救（旧包／老版 cv）：`guji uid anchor-fill --ai <册> --write`，给 level=ai、带 u、无框无档的 confirm 按现行账补锚档；先 `guji products pack fetch`、`guji uid sync`。
