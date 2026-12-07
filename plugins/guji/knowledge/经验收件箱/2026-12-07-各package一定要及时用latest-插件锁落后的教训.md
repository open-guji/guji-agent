---
step: 1a
applies_to: all
updated: 2026-12-07
source: sheldon 12-07 指示；全上古三代秦漢三國六朝文借库失败复盘
---

# 各个 package 一定要及时用 latest

## 教训
插件 `runtime.lock.json` 长期锁在 guji-manager 0.7.38，而库里数据已按 0.7.102 起的新规则写（字形库四表只增不改行号，还原按主键排）。旧版读不了，借全唐文字形库报「还原后 sha 不符」，开书线卡了半天，还差点去怀疑数据。manager、cv、插件、模型与字体包同理：**库数据、产物格式向前走，旧客户端读不了，且报的往往是看不出版本问题的错误**。

## 做法
- 开工第一件事：确认 manager、cv 都是当前最新正式版（`guji_runtime_status`／`pip show`），不是就先升，再碰库。
- 看到 `db pull`「还原后 sha 不符」、`corpus`／资源「与底库不符」这类读库错误，**先查版本，再怀疑数据**。
- 锁文件不是「锁死」：manager 出新正式版，就 `python3 scripts/update_lock.py X.Y.Z`，跑 `scripts/check.py`，合入（自审自合）。

## 防再犯（已做，sheldon 12-07 定：彻底撤掉插件锁）
`runtime.lock.json` 和 `update_lock.py` 已删。`guji_runtime_setup`／status 总是取 GitHub releases/latest 的正式版（缓存 1 小时，离线用缓存或本机已装最高版），wheel 的 sha256 对该版 Release 的 SHA256SUMS。排查时可设 `GUJI_MANAGER_VERSION=X.Y.Z` 临时钉版本。执行机和远端会话的 manager／cv 不走插件，仍按各自环境的安全停点升到最新。
