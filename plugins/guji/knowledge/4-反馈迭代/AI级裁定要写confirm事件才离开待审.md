---
step: 4b
applies_to: all
updated: 2026-12-01
source: ZM 殿本 12-01，304 格按此落定（GM4 收录）
---

# AI 级裁定要让格离开网站待审：写 kind=confirm 事件

## 现象

AI 文意判过的格，网站待审数不减。

## 原因

只写 `ctx_ruling` 不算落定；网站按（册,u）扣的是裁定事件。事件里若带 `source="llm"`，会被当成模型判断、不算钉。

## 做法

- 写 `kind=confirm` 事件：`level=ai`、`channel=llm`（`by` 照实写）、带 `u`。**不要在 payload 里写 `source`。**
- 已收过单的册补落：`guji feedback collect --fresh`。
- 已验证：殿本 304 格按此落定，待审 1518→1214。
- 前提：这格确属「靠文意才能判」的异义形近字；切分、字库、噪点类先回去修，不交 AI（见 `guji-iterate`）。

## 涉及

- 小步号：4b
- 哪本书：殿本（96mid1ogzk）
