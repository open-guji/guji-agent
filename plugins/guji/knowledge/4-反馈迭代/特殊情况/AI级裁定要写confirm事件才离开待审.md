---
step: 4a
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
- 已验证：殿本 304 格按此落定，待审 1518→1214；12-02 再放 155 格（批 zm-ai-confirm-20261202a/b），609→454。
- **锚要带页表版本**：事件 `target.anchor` 写 `{"source_rev": <册 yaml 的 source_rev>, "u": u, "v": 1}`（`RevGate().rev(册)` 取），只盖 `u` 不带 `source_rev` 会被 `EventLog.append` 的页表闸整批拒（「页表 rev 与册 yaml 的 source_rev 不符，不采信」）。写完 `guji db push --only feedback/events/<批>.jsonl`（先 `--dry-run`），推库后线上几秒内回落。
- 网站上已显示「放行」（ai_notes 状态 released）却仍在待审的格，多半是只写过 `ctx_ruling`，补一条同字的 confirm 即可离开。
- 前提：这格确属「靠文意才能判」的异义形近字；切分、字库、噪点类先回去修，不交 AI（见 `guji-iterate`）。

## 涉及

- 小步号：4b
- 哪本书：殿本（96mid1ogzk）

## 单格关待审条目（全唐文 044 149:7:9、054 31:6:14，12-02）

事件写对了（kind=confirm、level=ai、channel=llm、带 u）而条目仍 open、`collect --batch` 也没扣时，只关这几格，不动整册：

1. AI 写的若是 `ctx_ruling`，不会关待审，必须是 `kind=confirm`；先核事件的 kind、`payload.v`（须在落定集合 confirm／seg_defect／not_a_char／damaged／figure）、level、`target.key`（册＋格号）与条目的 u 对得上。
2. 先 `guji pending resolve <册> <格号> --event <事件id> --by <线> --dry-run`，确认无误再去掉 `--dry-run` 真跑，然后 `guji db sync --only feedback/lists/pending/` 推回中心库。
3. 不要用整册 land，也不要用 `pending-settle`：后者是整工作区对账，会一次标很多条，全站清理另有安排。
