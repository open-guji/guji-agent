---
name: guji-step3a-judge
description: 第三步 3a 文意判字的做法：两路独立判、统一四步放行（硬拦项→置信度→其他证据→记录）、混用字组、写 confirm 与 ai_notes、rulings-hits 读回、放行后盲抽查。用户说"文意判字""3a""AI 判字""放行""高置信""混用字组""己已巳""日曰""千干""戍戌""写裁定""ctx-ruling""rulings-hits""release_gate""这批格按文意判"时用。标点用 guji-step3b-punct，专名用 guji-step3c-entity；一小批格书线自己判用 guji-step3a-wenyi-batch。
---

# 3a 文意判字

只写顺序、判断和入口；命令参数现查（`guji text -h`）。总图见 [第三步主流程](../../knowledge/3-文意与知识/主流程.md)。**只有 3a 能改字**，写裁定库、重放进 book-text。

## 顺序

1. **取清单**：待审里该由文意判的格（按待审原因的默认去向；切分、识别类退回 2b／2c／2d，不在本步补）。每格取（册、u）、机器首选、整理本字、前后文；判之前先跑 `guji text rulings-hits` 看哪些格已有裁定。
2. **两路独立判**：两个子会话互不共享上下文，只给前后文，不给机器字、整理本字，不联网；**AI 不看图**（用户 12-12／13 定），只看上下文文意的把握度。答案是一个字或「无字」，各带 high／mid／low。
3. **过放行闸（统一四步，全文见 [3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)）**：硬拦项命中就不放；两路同字都 high 放；中置信要 ≥1 个其他证据；低置信要 ≥2 个；两路不一致不放。混用字组（己已巳、日曰、千干、戍戌）只按文意，高置信直接放，人名号地名里的留人审。
4. **写事件**：`ctx-ruling write`（先 dry-run）；放行写 `kind=confirm`（`level=ai`、`actor=model`、`by` 写线名、带 `u`），不放的写 `ai_notes`（一句话＋详情，放行与不放行都写）。**所有写 confirm 的路径都过 `collect.release_gate`**，不绕闸直写。
5. **推库读回**：`db sync --dry-run` 后推库；读回 `unpushed=0`、网站待审数；再跑 `rulings-hits` 查「有裁定仍待审」（窗口键、版本不认）。
6. **放行后抽查**：每波每书盲抽 ≥30 格给人看图（不见 AI 字、参校字、机器首选），分「AI 字＝机器首选」「推翻机器首选」「ref_gap」「中低置信加证据放的」四类报错数；某类出现真错，该类暂停、回报 GM3。

3a 是流程的一部分，**不用单独估数量与费用、不用先报**（用户 12-13 定）。

## 坑（详见经验页）

- 人裁高于 AI：AI 不覆盖已有人裁和手改格；批量修复一律按 `u`，不按格号。
- 自判票不得写成人裁：`cellvotes` 缺省写 `level=human`，AI 一律 `actor=model`、`level=ai`；**不写 `payload.source: llm`**（会被当成模型判断而不扣待审）。
- 多数票、两路一致都不是独立证据（两路错误相关约 5 倍）；干支序列、人名号里的字最容易错，搭配检查只拦不放。
- 按刻形记的字对（`carve_pairs`）一律不放；二选一盲读（`pick2`）一律不放。
- 判不了的留网站待审，上线后不整册重跑，直接改待审单。

## 脚本与命令

| 要做什么 | 用什么 |
|---|---|
| 写裁定、读回 | `guji text ctx-ruling write`、`guji text rulings-hits` |
| 看图用单字图（给人看） | `guji text crops` |
| 放行规则回放 | `tools/dianjiao/release_bench.py`、`release_baseline.py` |
| 搭配硬检查 | `tools/dianjiao/collocation_guard.py` |
| 一小批格书线自己判 | skill `guji-step3a-wenyi-batch` |

## 经验页

[3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)、[混用字组规则](../../knowledge/3-文意与知识/混用字组规则.md)、[AI 放行口径与留痕](../../knowledge/3-文意与知识/AI放行口径与留痕.md)、[第二证据与放行回测](../../knowledge/3-文意与知识/特殊情况/第二证据与放行回测.md)、[定字金标与抽查做法](../../knowledge/3-文意与知识/定字金标与抽查做法.md)。

## 要问用户

新增混用字组登记、新放行档（改方案本身）；单次花钱超过总则约定的其他步骤调用。放行、写事件、推库、撤库都是流程内的事，直接做、做完报一行。
