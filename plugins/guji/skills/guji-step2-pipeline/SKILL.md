---
name: guji-step2-pipeline
description: 古籍第二步「自动化流程」（guji pipeline）的分步向导与路由（2b 切分→guji-step2b-cut，2c 入库→guji-step2c-glyphlib，2d 形近字→guji-step2d-near-groups）：2a 跑一轮、2b 切分、2c 少见字入库、2d 形近字、2e 出 v0.1。用户说"第二步""自动化流程""2a／2b／2c／2d／2e""跑一轮""交单""标 main""降人审""切分错""少见字入库""字形库快照""形近字""判停""出 v0.1""收口单"时用。逐轮的具体步骤、命令和停下点用 guji-iterate（rounds）；整本新书从头推进用 guji-new-book；v0.1 之后文意判字用 guji-step3-text，收单落票用 guji-step4-feedback。
---

# 第二步　自动化流程（2a–2e）

只写顺序和判断。一轮（2a）的逐步动作、命令、核对和要问的点见 [guji-iterate 的 rounds](../guji-iterate/references/rounds.md)；规格与出口以 manager `doc/2-自动化流程/README.md`、主文 `wiki/自动化流程/迭代流程.md` 为准。这里不重复。

## 顺序和分工

**各小步专门 skill**：2b 切分 [guji-step2b-cut](../guji-step2b-cut/SKILL.md)；2c 少见字入库与字形库 [guji-step2c-glyphlib](../guji-step2c-glyphlib/SKILL.md)；2d 形近字 [guji-step2d-near-groups](../guji-step2d-near-groups/SKILL.md)；2a 一轮与 2e 判停出 v0.1 用 `guji-iterate` 的 rounds。本 skill 只管顺序和路由。

一批一般 10 册，批内一轮一轮转；每轮就是一次 2a，里面按待审原因派活给 2b、2c、2d。

- 2b 切分 → 2c 少见字入库 → 2d 形近字（不用 AI）：前一小步没稳，不做后一小步。
- 靠文意才能定的字、标点、专名不在本步，归第三步（3a–3c）。
- 2e 判停只要 2b–2d 过，不等第三步；但 **v0.1、book-text main、待审单上线三样都彻底完成，才算第二步结束**，才交第三步（用户 12-12 定；首次上线算第二步，不算 4a）。1f（先行册出口）和 2e（出 v0.1 判停）各有各的目标，互不替代。
- 2a 里跑的是 cv 管线，cv 的步名（layout、cut、read、decide）与小步号互不影响，说 cv 的步写 cv 步名。

## 判断

- 开轮前先确认：先行册过了第一步出口（1f）、这一批是哪几册、目标人审率、没有别的会话在跑同一批。
- 待审原因归哪一小步，看迭代流程第四节，单个原因用 `guji_pending_reason`；从格数最大的类开始。
- 后面发现前面的问题（例如 2d 看到半字、列错位）：登记并回到那一小步，随下一轮统一重跑，不在后面补字掩盖；切分修复攒批，一轮最多一次。
- 只改裁定、白名单、码位、放行规则的轮便宜，可多转；动切分、对位、语料、字形库快照的要从最早受影响的步起。
- **出过 v0.1 的册默认不整册重跑**，改格走待审单和 `guji-step4-feedback`；确有批量或重大修复才做页级回放（从 `char_decide` 起，见 [v0.1后不重跑](../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md)），做完报。
- 每轮派活前先用 pending-stats 分层、抽样看图；算法类修复先在 benchmark 上证明放错字 0、变坏 0 再合进本轮；先量法后改算法。顺序见 `guji-iterate` 的「用 pending-stats 与 benchmark 驱动一轮迭代」，用法页 [../../knowledge/2-自动化流程/待审统计与benchmark用法.md](../../knowledge/2-自动化流程/待审统计与benchmark用法.md)。

## 什么要问用户

项目内会话按 [总则](../../knowledge/总则.md)第三节：流程内的事直接做、做完报一行；项目外用户按 `guji-iterate` 的「写操作」一节先问。本步额外要注意：

- 标 main、发版、交单、写库、发站都是流程内操作，直接做；标 main 会联动上过站的册自动 `land`，报结果时说清。
- 2e 收口单自核：还有「算法再处理」的格就不出 v0.1；新书第一次上网站是 G2，要用户点头（点头前其余都做完）。
- 新放行类别、码位口径（改方案本身）要问；放行字变化里有改错、人裁丢失，不推，先修。
- 一轮用户花的时间超过约 30 分钟，说明上游预选或金标没做好，先改上游。

## 命令速记（现行写法）

- 公共命令不带步前缀：`guji uid`、`guji review-pages`、`guji events`、`guji bench`。
- 交单：先 `guji pipeline job precheck`（含册名并存检查），再 `guji pipeline job submit-round`（缺省干跑，`--go` 才交，`--pin` 钉执行机版本，`--ledger` 记单号）；`--book-id` 必给，缺省不再指殿本。
- `guji pipeline seg check` 缺原图、缺 torch／权重、格位表读不到会报错退出，`--allow-incomplete` 才越过；写库固定窗口缺省关；只取一个语料文件用 `guji db pull --only corpus/<文件>`。
- 测试里要读本机状态的，标 `local_state`，缺省跳过，`GUJI_LOCAL_TESTS=1` 才跑（改 manager 时用）。

## 经验页

踩坑与实战经验统一在本仓 [../../knowledge/2-自动化流程/](../../knowledge/2-自动化流程/)：主路径先看 [第二步主流程](../../knowledge/2-自动化流程/主流程.md)；再看 [常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md)（按 2a–2e 分节）和 [第二步实战经验](../../knowledge/2-自动化流程/第二步实战经验.md)；manager wiki 里同名的经验页只剩指针。新踩的坑先搜再记进 [经验收件箱](../../knowledge/经验收件箱/README.md)（`/guji:note`）。
