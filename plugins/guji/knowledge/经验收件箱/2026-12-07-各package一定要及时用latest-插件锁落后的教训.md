---
step: all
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

## 防再犯（已做）
`guji_runtime_setup` 现在会联网查一次 GitHub 最新正式版，锁落后就在返回文字末尾给出提醒和升级命令（离线或限流时静默跳过；`GUJI_NO_LATEST_CHECK=1` 关闭）。仍保留锁文件的 sha256 核对，不自动换版（换版要过 check.py）。
