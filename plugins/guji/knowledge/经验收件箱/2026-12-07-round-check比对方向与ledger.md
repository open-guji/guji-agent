---
step: 2c
applies_to: 0.7.x
updated: 2026-12-07
source: 汉书 01 round-check 被挡（GM2，12-06）
---

# round-check 要「新包对旧 main」，并带 --ledger

- 现象：汉书 01 round-check 报 01:64:4 钉子未生效。实际是拿较早的包（wy9）去对更新的 main（wy9 加 p64 新钉）比，方向反了，不是回归。
- 做法：比对写明哪个是新包、哪个是基准；新包对旧 main，不是反过来。报红先核方向与两个包的时间。
- 没带 `--ledger` 时台账不参与；没有根因台账行的书（汉书当时没有）要在报告里明说「没带台账」（manager #2029 已把这句话写进输出）。
