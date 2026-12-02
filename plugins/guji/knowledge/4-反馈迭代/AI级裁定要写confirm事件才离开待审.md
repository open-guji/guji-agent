---
step: 4b
applies_to: all
updated: 2026-12-02
source: ZM 殿本 12-01；QTW 全唐文 12-02（GM4 收录）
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

## 单格关待审条目（全唐文 044 149:7:9、054 31:6:14，12-02）

事件写对了（kind=confirm、level=ai、channel=llm、带 u）而条目仍 open、`collect --batch` 也没扣时，只关这几格，不动整册：

1. AI 写的若是 `ctx_ruling`，不会关待审，必须是 `kind=confirm`；先核事件的 kind、`payload.v`（须在落定集合 confirm／seg_defect／not_a_char／damaged／figure）、level、`target.key`（册＋格号）与条目的 u 对得上。
2. 先 `guji pending resolve <册> <格号> --event <事件id> --by <线> --dry-run`，确认无误再去掉 `--dry-run` 真跑，然后 `guji db sync --only feedback/lists/pending/` 推回中心库。
3. 不要用整册 land，也不要用 `pending-settle`：后者是整工作区对账，会一次标很多条，全站清理另有安排。
