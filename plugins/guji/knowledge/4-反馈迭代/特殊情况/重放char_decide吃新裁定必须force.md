---
step: 4a
applies_to: all
updated: 2026-12-28
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# 重放 char_decide 吃新裁定必须 `--force`，落前看日志并抽核

**坑（康熙字典 03 册，2026-12-22，CV2 查实）**：想让新写的 AI／人裁定进新包，只「重放 char_decide」不带 force，会**空跑**。
裁定数据不进 `char_decide` 的指纹；cv 版本、册配置、上游都没变时，`cell_state / group_decision / char_decide / decide_gate` 四步日志全是「新鲜，跳过」，产物与旧包逐字节相同。
实例：03 册 12-19 的 AI 裁定在库，23:33 的 p12 包（`force=false`）里这两格仍是旧字。

**做法**
1. 重放吃裁定：命令 `guji-cv step char_decide <册> --pages … --force`；任务单里 `"force": true`。
2. 落字前看任务日志：四步里有没有「跳过」；有就是没吃。
3. 抽核包里这些格的字**真的变了**，再 `land --text-apply`；不要只看任务「成功」。
4. 册里有晚于上一包的裁定、而这次 char_decide 被跳过——都先当作没吃进。（CV2／CV4 评估加警告，见各书线通知。）

**附：provenance=human 不等于人裁**（现行代码口径：`human_chars` 取到字的格一律记 human，AI 钉也算）。判人裁还是 AI 看事件 `level` 与批次（见《判AI还是人裁看level与批次覆盖表》），不要拿包里的 provenance。AI 钉在查找里记 lv=ai，后到的人裁和 AI 都能盖。
