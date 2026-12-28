---
step: 3a
applies_to: all
updated: 2026-12-18
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# AI 放行 confirm 的写入入口：别手写直连，ctx-ruling write 不写 confirm（史記 12-18）

- 手写 Python 直连 `DecisionsClient.submit` 并带写库令牌写 text_decision，会被本机 auto 模式判为破坏性操作拦下；不要换法子绕，存被拦命令原文交上级。
- `guji ctx-ruling write` 只写文意裁定（ctx_ruling，group O），不写 kind=confirm；裁定字≠整理本字（如整理本简体、录正字）时提示「越过整理本」，管线只认 ruling_override_groups 白名单，落不到 book-text。
- 正路：书线出格单（gate.json：逐格 release_gate 结果＋tsv），用户批准后交 GM4 用收单脚本写 text_decision，再 `land-web --include-ai` 按 --batch 落 book-text；书线核对 book-text 字、实体校验字、local_check --dev，读回网站待审。
- 案例：史記「刻本俗写录正字」23 格（批 SJ-suxie-1217），书仓 经验/实验记录/刻本俗写录正字-30格与写入入口-1218.md。
