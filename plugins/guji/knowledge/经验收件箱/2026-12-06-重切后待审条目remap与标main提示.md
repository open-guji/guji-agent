---
step: 2c
applies_to: 0.7.104
updated: 2026-12-06
source: GM2 重切后待审 remap
---

# 重切后待审条目换格：pending remap 与标 main 后提示（GM2，2026-12-06）

- 重切后格号会变，老待审条目的格号在新包里指向别的字。别手工逐条撤老开新：`guji pending remap <册>` 按字格身份账 u 反查，默认只列计划（要挪／新格已有同 u／冲突／u 已作废／无 u），确认后 `--apply`。人撤下的条目新格仍保持撤下，不然机器下一轮会把人撤的放回。
- 前提是册有身份账且已入账：重切升 main 后先 `guji uid advance`，再 remap。无 u 的条目反查不了，只能人看。
- 标 main 后 manager 会提示两件事：这册 land 过的包落后于新 main（顺序 uid advance → db sync → land，殿本 43 册踩过）；char_decide/ 与 seed_admit/ 并存（老册没 migrate-name 就局部重跑，史記 15 册踩过，读写已按页并认，整理另走 migrate-name）。
- 撤回条目用 `guji pending withdraw`（认 `u<号>`，写撤回版本不删事件），别去删事件文件。
