---
step: 2b
applies_to: 0.7.x
updated: 2026-12-07
source: 汉书 02 升 cv 0.10.34（b38）整册重跑与 text-check 复盘（GM2，12-06）
---

# 大册 glyph_near 被杀就分段交单；升版前 text-check 先干跑看 admissions 数

## 大册 glyph_near 被 -9 杀
- 现象：汉书 02（约 195 页）升 cv v0.10.34 整册重跑，在 glyph_near 第 182/184 页两次被 -9 杀，换机器、机器空闲也一样，疑内存随页累积。
- 做法：分两段交单：第一段 p1–100（缺铺底时加 `--no-base-check`），第二段 p101–195 用 `--base <第一段包> --after`，出整册包。cv v0.10.35 修了 glyph_near OOM 与泄漏，产物逐字节同，已出的包不必重交。
- 先试分段，不要整册重试；仍被杀就把内存现象报 CV。

## text-check --apply 清空 admissions
- 根因：书的 `sources.jsonl` 没有本书 v2 来源行，`--apply` 会把全部图块一并删掉，也不重写 instances。manager #1976 修复。
- 做法：升版或换钉前先 `text-check` 干跑，对比 admissions 数；数量骤降先查 sources 行，不要 `--apply`。

## 涉及
- 小步号：2b；书：汉书
