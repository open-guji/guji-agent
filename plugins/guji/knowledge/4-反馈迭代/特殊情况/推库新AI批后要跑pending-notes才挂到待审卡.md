---
step: 4a
applies_to: '>=0.7.88'
updated: 2026-12-03
source: 全唐文 12-03 GM3 的 83 格文意判；manager #1694
---

# 推库新 AI 批后，要跑 `guji pending notes` 才会把摘要挂到待审卡

（全唐文 12-03，GM3 的 83 格文意判；manager ≥0.7.88 / #1694）

- AI 的分析摘要（notes，中心库 `feedback/notes/<册>.jsonl`，字段 book/u/cell/trace）**只在 `guji land` 时挂到待审条目**。新 AI 批推库后如果没再 land，卡片上就看不到 AI 的话。
- 补挂入口：`guji pending notes <册> -w <工作区> [--dry-run]`。按（册,u）把**最新**的 notes 挂到开着的条目，幂等；已 closed 的条目不动。先 `--dry-run` 看「追加 / 已有 / 无 notes」，真跑后用 `guji db sync -w . --only feedback/lists/pending/<文本号>/<册>.items.jsonl …`（也先 dry-run）推上去。`--only` 要给文件路径，不能给目录。
- 老批的 notes（supp-、ya-、w3-look- 等）也会一并挂到开着的卡，数量比这一批的格数多是正常的，只加摘要、不放行。
- 摘要分两个字段：`doc.ai`（AI 给了字：字、把握、理由）和 `doc.dnote`（只记说明）。**AI 弃权的格只有 `dnote`，没有 `ai`**，核「挂上没」时不要把它们算漏。
- 核法：对每个 note 找现行条目，看 `doc.ai`（弃权的看 `doc.dnote`）；released（已放行）的格条目可能仍显示 open，等收单落 confirm 后才关。

相关：[AI级裁定要写confirm事件才离开待审](AI级裁定要写confirm事件才离开待审.md)。
