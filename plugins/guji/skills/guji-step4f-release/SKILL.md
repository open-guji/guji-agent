---
name: guji-step4f-release
description: 第四步 4f 升 1.0 的质量控制与冻结（目前暂停）：入口逐条查、锁输入、抽查、总检出报告；不打 1.0、不冻结。用户说"4f""升 1.0""打 1.0""冻结""解冻""质量控制""exit-check""1.0 验收""质检报告"时用。待审清零前的压缩用 guji-step4a-compress，1.0 之后的反馈用 guji-step4e-after-1。
---

# 4f 升 1.0（暂停）

**暂停（用户 12-10 定）：1.0 的标准还没定，不打 1.0、不冻结。** 项目内会话只做到**入口检查与只读总检、出报告**，不进冻结登记与打标签。标准定了再改本页与总则。

## 能做的（只读）

1. **入口**：按 manager `doc/4-反馈迭代/1.0入口条件.md` 与 `1.0验收标准.md` 逐条查，每条要有结果；待审归零（口径＝网站 `cells`，`pending-parity` 对账）、4c／4d 出口都满足，否则退回对应小步。
2. **锁输入**：`scripts/zhengli/text_release.py pin`（cv 仓），之后改册配置、语料、参照本前先 `check-pin`。
3. **抽查**：`qa_pick.py pick` 挑格出图，人判后 `tally`；已知错单 `known_errors.py check`。
4. **总检**：`text_release.py run`（只读）出报告，逐项列「过、不过、没核」。文档里的 `guji release …`、`guji qa` 现不存在，用 `guji feedback exit-check` 与 `char-diff`；标「待建」的项按人工核并写明。

## 不做的

冻结登记（`freeze register`）、1.0 PR、打标签、解冻。用户明说后才进。

## 遗留清单（4f 前置）

每书列：待确认人裁、无 geom 钉、升钉、缺字重落；清零才报「可升 1.0」。

## 脚本与页入口

`guji feedback exit-check／char-diff／freeze`；cv `scripts/zhengli/`；命令表见 `guji-iterate` 的 [release](../guji-iterate/references/release.md)。

## 经验页

manager `doc/4-反馈迭代/1.0验收标准.md`（现行）；[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)「冻结册上改一格」。

## 要问用户

打 1.0、冻结、解冻、重新冻结都要用户明说；报告交用户看。
