---
name: guji-step4-feedback
description: 古籍第四步「反馈迭代」（guji feedback）的路由页：4a 待审压缩→guji-step4a-compress，4b 待审归零→guji-step4b-clear，4c 字形库自检→guji-step4c-glyph-audit，4d 参校本对照→guji-step4d-ref-compare，4e 1.0 之后反馈→guji-step4e-after-1，4f 升 1.0（暂停）→guji-step4f-release。用户说"第四步""4a／4b／4c／4d／4e／4f""待审""读者投票""收单""落票""更新 book-text""换包""升 1.0""冻结""意见池"时先读本页选小步。2a–2d 降人审轮次用 guji-step2-pipeline；3a 文意判字、3b/3c 标点专名与 3d 出 v0.1 落 book-text 用 guji-step3-text。
---

# 第四步　反馈迭代（4a–4f）

v0.1 之后，机器和 AI 判不了的格每格一个待审条目放网站。只写顺序、路由和各小步共用的规矩；各小步做法在各自 skill，命令表在 `guji-iterate` 的参考页（[proofing](../guji-iterate/references/proofing.md)、[release](../guji-iterate/references/release.md)、[after-1.0](../guji-iterate/references/after-1.0.md)），规格以 manager `doc/4-反馈迭代/README.md` 为准。这条线的指示、经验、痛点见 [GM4 线](../../knowledge/4-反馈迭代/GM4线-指示与经验.md)，总图见 [第四步主流程](../../knowledge/4-反馈迭代/主流程.md)。

## 先判断这册在哪、走哪个小步

按册查 book-text 的 `text_version`，不听口头说的版本：

| 情况 | 小步 skill |
|---|---|
| 0.x，有新 ★main 包、读者投了票、要压待审、待审原因不准 | [guji-step4a-compress](../guji-step4a-compress/SKILL.md) |
| 4a 出口已满足，剩下的要人在网站点；要出审阅页、标注页 | [guji-step4b-clear](../guji-step4b-clear/SKILL.md) |
| 字形库刻例标错、库自检、撤例 | [guji-step4c-glyph-audit](../guji-step4c-glyph-audit/SKILL.md) |
| 参校本二遍对比、参校通道错放、参校本标点 | [guji-step4d-ref-compare](../guji-step4d-ref-compare/SKILL.md) |
| ≥1.0 或已冻结，读者报错、意见池 | [guji-step4e-after-1](../guji-step4e-after-1/SKILL.md) |
| 用户要出 1.0、冻结（目前暂停，只出检查报告） | [guji-step4f-release](../guji-step4f-release/SKILL.md) |

大部分册停在 0.x 等读者投票是正常状态，不催着升版。待审格上的识别、定字、切分问题，按 2b／2c／2d／3a 同样的做法处理，只是对象是待审格。

## 共用规矩（总则为准）

- 网站只发 book-text main；条目、裁定事件、book-text 格子的关系见 manager `doc/00-总览/待审条目-裁定事件-book-text格子.md`。待审数只认网站 `cells`。
- 出 v0.1 之后不重跑，改走待审单；人裁 > AI > 机器，同级新覆盖旧。
- 一格离开待审只有一条规则（kind=confirm、（册，u）、v 在落定集合、level 为 human／ai）。
- AI 放行：高置信即放、中低置信要其他证据、硬拦项不放，过 `release_gate`；AI 二选一盲判已停；混用字组与金标按文意。
- 不再按书、按波抽查（4c、4d 出口抽样除外）；单个字不问用户，挂网站待审。
- 出人看的页走 `guji review-pages` 模板，规则见 [人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)。

## 什么要问用户

项目内会话按 [总则](../../knowledge/总则.md)第三节：流程内的事（写中心库、推 book-text dev、标 main、land、发站、撤内容）直接做、做完报一行；项目外用户按 `guji-iterate` 的「写操作」一节先问。本步额外：

- 推翻人裁、`--force`、检查不过强行继续：不再问，有依据、每格留痕、做完报。
- 打 1.0、冻结：暂不做（标准未定）。1.x 的修订 PR 合并：每个单独问。
- 要作废人裁的清单（`--approve-voids`）、新放行档、新增混用字组、码位真归一／暂归一：问。
- 别的会话正在收同一批票：先对齐，一书只留一条写库线。

## 经验页

[第四步主流程](../../knowledge/4-反馈迭代/主流程.md)、[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)、[1.0后-常见坑](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)。新经验先搜、能并进现有页就直接并，没有合适页再进[经验收件箱](../../knowledge/经验收件箱/README.md)。
