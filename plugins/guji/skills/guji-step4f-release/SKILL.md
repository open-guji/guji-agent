---
name: guji-step4f-release
description: 第四步 4f 升 1.0 的质量控制与冻结（目前暂停）：入口逐条查、锁输入、抽查、总检出报告；不打 1.0、不冻结。用户说"4f""升 1.0""打 1.0""冻结""解冻""质量控制""exit-check""1.0 验收""质检报告"时用。待审清零前的压缩用 guji-step4a-compress，1.0 之后的反馈用 guji-step4e-after-1。
---

# 4f 升 1.0（暂停）

**这页是可直接照做的手册，但只覆盖暂停期能做的只读部分。** 依据：manager `doc/4-反馈迭代/1.0发布标准.md`（以它为准）、`1.0验收标准.md`、`1.0入口条件.md`，完整步骤表在 `guji-iterate` 的 [release](../guji-iterate/references/release.md)，总图见[第四步主流程](../../knowledge/4-反馈迭代/主流程.md)。开始前读这三页，逐条现查，不凭记忆判过不过。

**暂停（用户 12-10 定）：1.0 的标准还没定，不打 1.0、不冻结。** 项目内会话只做到入口检查、锁输入、抽查、只读总检并出报告，**不进**冻结登记、1.0 PR、打标签、解冻。标准定了才改本页与总则。

## 入口检查（只读）

按入口条件与验收标准**逐条**查，每条要有结果（过／不过／没核）：

- 待审归零，口径是网站 `cells`（线上待审单扣落定），不是产物包现算；`guji pending-parity` 对账，对不上先 `guji pending-settle`（不加 `--apply`）看计划。清零前压待审走 [4a](../guji-step4a-compress/SKILL.md)，不为清零而重跑。
- 4c（字形库自检）、4d（参校对照）出口都满足。
- 不满足就退回对应小步，不往下走。用户没说要出 1.0 的册也停在这里。

## 一轮的顺序（只做到出报告）

下表的 `scripts/zhengli/…` 在 cv 仓，需 cv 检出（旧版 cv 跑的册指向对应版本的检出）；用法看脚本开头说明。

1. **锁输入**：`scripts/zhengli/text_release.py pin`；之后改册配置、语料、参照本等之前先 `check-pin`（冲 1.0 期间别的会话可能改它们，现产物会被判「参数变了」）。pin 会进中心库，推之前问。
2. **抽查**：`scripts/zhengli/qa_pick.py pick` 挑格出图，人判后 `tally`；已知错单 `known_errors.py check`。记下样本、种子、文本版本、每个错。抽查页要用户点；错要改字时走裁定事件，不手改。
3. **总检**：`scripts/zhengli/text_release.py run`（只读），再按发布标准补脚本没覆盖的项（如「看不出」占比、书影与切分一致、读者侧可达）。逐项列「过、不过、没核」。
4. **出口检查**：用 `guji feedback exit-check <册> --text-dir <default 目录>`，逐格比用 `guji feedback char-diff`。文档里的 `guji release …`、`guji qa` 现不存在，别用；标「待建」的项按人工核，并在报告里写明是人工核的。
5. **出报告交用户**：每项结果、错误率、没核的项、「将要做的动作」（打 1.0 与冻结分别说清）；只报告，不动手。

任一必过项不过：不放行，按错误类型退回切分或识别，退回后重新计数。

## 遗留清单（4f 前置）

每书列：待确认人裁、无 geom 钉、升钉、缺字重落；清零才报「可升 1.0」。

## 不做的（用户明说后才进）

冻结登记（`guji feedback freeze register …`）、1.0 PR、打标签、解冻、重新冻结。**打 1.0、冻结、解冻、重新冻结都要用户明说**，且标准定了之后。

## 坑

- 发布标准里按「整张待审单、网页 KV」写的步骤，现在对应待审条目和中心库收件箱。
- 在旧版 cv 冻结的册要钉旧版 cv 跑 close-check／exit-check（见[冻结册上改一格](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)）。
- 清理旧产物包（`guji central-gc`）不属于本流程，删除要单独问。

## 脚本与页入口

`guji feedback exit-check／char-diff／freeze`；cv `scripts/zhengli/`（`text_release.py`、`qa_pick.py`、`known_errors.py`）；[release](../guji-iterate/references/release.md)。

## 经验页

manager `doc/4-反馈迭代/1.0验收标准.md`（现行）；[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)、[1.0后-常见坑](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)「冻结册上改一格」。

## 要问用户

报告交用户看；pin 推中心库前；打 1.0、冻结、解冻、重新冻结都要用户明说（暂停期不做）。
