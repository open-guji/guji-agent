---
step: 4e
applies_to: 0.7.104
updated: 2026-12-06
source: GM4；guji-manager #2012
---
# 说「已上站」之前先跑 `guji live-check`

**坑**：「已出 v0.1」「已入 dev」被说成「已上站」。book-text 的 Data publish 只读 main，册只在 dev 时站上待审卡全是「没有页图」（脉经第 2 册、史記 14 格都出过）。

**做法**：`guji live-check <text_id> [--vol N …]`（只读）。三项都过才许说「已上站」：
1. book-text **main** 上有该册 `char`/`cord` 文件，且 `index.json` 登记了这一章（读 dev 的 index 当要求，读 main 当事实）；
2. `https://data.openguji.com/iiif/<书>/<册>/manifest.json` 返回 200 且 canvas 数 ≥ 章 `pages` 页数（册号两位，全唐文三位，命令自己试 01/001/1）；
3. 网站 `/api/pending?book=&vol=` 读得回（册号写法不对会答 `success:false, error:"无"`，不等于 0 格）。

任一项不齐退出码 1，逐项写明读了哪个分支／URL。汇报「已上站」时贴这条命令的输出。
