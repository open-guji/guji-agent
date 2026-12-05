---
step: 4a
applies_to: 0.7.76
updated: 2026-12-05
source: 史記 SJ 线 12-01 至 12-02（SJ-cmp-1201、SJ-ref2、SJ-wiki 等批）
---

# 会话自己看图判的字，不能用 cellvotes 默认值写成人裁

## 现象
SJ 线看图加参校本自判了 26+ 格，用 `guji cellvotes draft/write` 落票。事件写成 `level=human`、`channel=web_vote`、`by=anon:<批名>`、`actor=user`，库里就成了「人裁」。后果有三：更早的真人裁被盖掉；cv 的 human_by_u 只认 actor=user 且 level=human，匿名 by 不在白名单就不认；Book 和 CV 要逐批追问判字来源。

## 做法
- 自判结果一律写 AI 级事件：`actor=model`、`level=ai`、`by` 写会话名，payload 带依据；过放行口径（两路一致且高置信，且字等于机器首选字或整理本字）。manager v0.7.76 起推库前会校验 actor（只认 user/model/align）。
- 只有 Sheldon 本人逐格点的票才算人裁。他事后明说「算人裁」的批（如 unrec-1130 40 格）可进白名单 `events.U_BIND_ANON_ALLOW`，要引原话和消息 id。
- 写之前先查同格有没有人裁；cellvotes draft 报「推翻旧裁」就把那些格拿出写集。
- 已误写的批：不撤回重写，交库管线用批次覆盖加迁移改成 level=ai（11-30 那 402 条同法），自己不动，等 Sheldon 说「改」。

## 为什么
人裁优先级最高，自判写成人裁会让之后的人审与重跑都被它压住；改回来要走迁移，比一开始写对贵得多。

## 数字
SJ 线 9 个系列 124 格带 `anon:SJ-…` 的 human 事件，其中自判 75、Sheldon 复核 9、Sheldon 定规则由我执行 40。
