---
name: guji-step4-feedback
description: 古籍第四步「反馈迭代」（guji feedback）的分步向导：4a 待审压缩、4b 待审归零、4c 字形库自检、4d 参校本对照、4e 反馈、4f 质量控制（升 1.0 与冻结）。用户说"第四步""4a／4b／4c／4d／4e／4f""待审条目上线""读者投票""收单""落票""更新 book-text""换包""升 1.0""冻结／解冻""1.x""读者报错""意见池"时用。具体命令步骤、核对和停下点用 guji-iterate 的对应参考页；出 v0.1 之前的轮次用 guji-step2-pipeline。
---

# 第四步　反馈迭代（4a–4f）

只写顺序和判断。逐步做法见 `guji-iterate` 的参考页：4a–4b、4d 在 [proofing](../guji-iterate/references/proofing.md)，4f 在 [release](../guji-iterate/references/release.md)，4e 在 [after-1.0](../guji-iterate/references/after-1.0.md)；哪些命令缺省就写见 [running](../guji-iterate/references/running.md)。规格以 manager `doc/4-反馈迭代/README.md` 为准。这里不重复。

## 先判断这册在哪

按册查 book-text 的 `text_version`，不听口头说的版本：

- 有新 ★main 包、册已在 book-text、仍是 0.x → 4a 出包收尾（格号变了走换包路径，同属 4a）。
- 读者投了票、文本 0.x → 4a 收单落票。
- 0.x，待审压到可清零 → 4b；参校本二遍对比 → 4d；清零后用户要出 1.0 → 4f（质量控制）。
- ≥1.0 或已冻结 → 4e，不手改 1.x 文件。

## 要记住的

- 网站只发 book-text main；条目、裁定事件、book-text 格子的关系见 manager `doc/00-总览/待审条目-裁定事件-book-text格子.md`。
- 裁定一人即算；重跑结果只算提案，不覆盖已发布文本和已落定的裁定。
- 出 v0.1 之后不重跑，改走待审单：确定的格写裁定事件，网站按 `(书, 册, u)` 扣减。待审数只认线上待审单扣落定（网站 `cells`）这一个口径。压待审的顺序（pending-stats 分层 → 抽样看图 → benchmark 证明放错字 0、变坏 0 → 落地 → 推库核 `unpushed=0` → 再数）见 `guji-iterate`；做法页 [../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md](../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md)、[../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md](../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md)。
- 大部分册停在 0.x 等读者投票是正常状态，按增量落票，不假设「投完了」，不催着升版。
- 条目发出后格位层（图源、切分、手工格线）尽量别变；格号真变了只走 4a 的格级对照表一条路。
- 主包一天标几次别每次都追：先落票，等这批稳了再标 main。
- 退回：识别、定字类回 2c／2d（靠文意的回 3a），切分、书影类回 2b。

## 必须停下来问用户

- 写中心库、推 book-text（含 dev）、触发网站发布、标 main 前。
- 打 1.0、冻结、解冻、覆盖已发布内容、放宽放行规则、检查不过强行继续：各自单独问。
- 1.x 的修订 PR 合并：每个 PR 单独问。
- 别的会话或执行机定时任务正在收同一批票：先停下问。

## 经验页

踩坑在 manager `wiki/反馈迭代/反馈迭代-常见坑.md`、`1.0后-常见坑.md`。本仓的经验页放在 [../../knowledge/4-反馈迭代/](../../knowledge/4-反馈迭代/)，随仓增长：有就读，没有不要因此停下。

常读：[写事件与落票的坑](../../knowledge/4-反馈迭代/写事件与落票的坑.md)、[land 与收尾的坑](../../knowledge/4-反馈迭代/land与收尾的坑.md)、[待审口径与报数格式](../../knowledge/4-反馈迭代/待审口径与报数格式.md)。新经验先进[经验收件箱](../../knowledge/经验收件箱/README.md)，GM4 定期并入。
