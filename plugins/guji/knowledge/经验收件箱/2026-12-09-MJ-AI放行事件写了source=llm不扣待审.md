# AI 放行事件写了 `payload.source: "llm"`，网站不扣待审（脉经 2026-12-09）

- 现象：一天写了 521 条 `level=ai` 的 confirm 推库、route 都正常，但 pending-stats、网站待审一格没降；`pending-settle` 报「待标 resolved 0」。
- 原因：manager `feedback/levels.event_level` 先看 `payload.source`，属 `MODEL_JUDGMENT_SOURCES`（vision、llm、knn_infer、auto）的一律当「模型判断」，不算钉，`settles_cell` 为假。`AI放行口径与留痕.md` 早写了「不写 source」，照旧批次抄模板时把 `source: llm` 带进来了。
- 修法：另写一批同目标事件，`source` 改成非判断值（如 `ai_release`）、补 `by`（线名），只收条目仍 open、格号未变的；推库、route 后 `guji feedback pending-settle --apply --sync`。脉经 3–6 册待审 1,516→999。
- 自查：写完事件先用 `levels.settles_cell(e)` 测一条，为真再推。
