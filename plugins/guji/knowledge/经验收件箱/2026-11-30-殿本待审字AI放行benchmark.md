---
step: 4b
applies_to: all
updated: 2026-11-30
source: 殿本待审字 AI 放行 benchmark（2026-11-30）
---

# 待审字 AI 放行 benchmark（殿本，2026-11-30）
- 金标上「AI 错」多为标注噪声或字形口径冲突，真错率约 0.1–0.3%。
- 放行规则：四路全 high 一致，或两路文意加两路看图一致且字是机器首选/参校字；加守卫：生僻非参校字、刻本异体对、判「巳」、既非首选也非参校字不放。
- 看图抓不到字形异体风险；开放式提示、Sonnet、effort high 无提升。
- 坑：`guji db pull --force` 会丢掉本地未推送的事件文件，写完裁定要先 push/sync 再 pull。
