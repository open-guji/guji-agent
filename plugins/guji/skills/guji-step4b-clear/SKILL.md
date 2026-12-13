---
name: guji-step4b-clear
description: 第四步 4b 待审归零：4a 压完后剩下的格由人在网站待审单上选字清零，包括对账 pending-parity／pending-settle、审阅页与标注页怎么出、Book 标注队列、读回与落事件。用户说"4b""待审归零""待审清零""人点选""出标注页""出审阅页""给用户点""Book 排队""parity"时用。压待审用 guji-step4a-compress。
---

# 4b 待审归零

人审的终局在网站。4a 压到只剩要人看的格后，由用户或会员在网站待审单上选字清零；这一步只做**把人要点的格组织好、把结果读回对账**，不代人判字。

## 顺序

1. **先确认真的只剩人格**：4a 出口已满足（C01 与 unknown 为 0、「算法再处理」已退回）。切分没过关（整册 `col_exact ≥0.95` 且 `seg check` 在 ≥1 倍图上复核无真错）不出人审页。
2. **单个字挂网站待审**，不在对话里问用户；零散格不单出页。只有做一次性金标、或某一类成簇要定口径时才出审阅页或标注页。
3. **出页**按[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)：每格都有直接填字；带整列图和上下各一字；建议字是简体时并列繁体；按簇判，一页 ≤15 分钟；文意组（日曰、己已巳、未末）不上页。人标预算用 Book 队列，不各线找用户。
4. **读回**：页面集合读回后落事件（点选算用户人裁：`level=human`、`by` 为点按钮的人、`channel=console`），`guji db sync`，核 `unpushed=0`。发页前真点一格读回，没读回不发。
5. **对账**：`guji pending-parity` 对不上先 `guji pending-settle`（先不加 `--apply`）；报网站 `cells` 数。
6. **出口**：网站 `cells` 为 0（未上站册另注）；剩余若有「看不清」「切分有问题」，退回对应小步，不强落。

## 坑

- 页设计缺陷产生的假人裁（候选里没有真字、小图太紧）比不出页更糟；点选结果的 `channel` 只能取 console／web_vote／opinion／script／llm／vision，写 review_page 会被推库整批拒收。
- 人点完后网站先扣数，book-text 经定时落票先进 dev、次日合 main；别只看 main 就说没落。
- 点选结果与 book-text 的差距要等收单落 dev，别拿 book-text 当已改。
- 同一格同时出在 AI 批与人批里，按（册，u）比对去重（`GUJI_AI_EXCLUDE`）。

## 脚本与页入口

`guji review-pages build <页型>`（`char_card`、`char_grid`、`lib_audit`、`seg_cause` 等）；`templates/lib-confirm-page/`（库首选预填、人只点错）；`templates/review-page-ctx/ctx_strips.py`（列图条）。页型与规则见经验页；页一律用模板库出。

## 经验页

[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)、[待审口径与报数格式](../../knowledge/4-反馈迭代/待审口径与报数格式.md)、[一格怎么离开待审](../../knowledge/4-反馈迭代/特殊情况/AI级裁定要写confirm事件才离开待审.md)。

## 要问用户

出页让用户点属于「人标需求」，在 Book 排队、每批 ≤15 分钟。其余（落事件、推库、对账）直接做。
