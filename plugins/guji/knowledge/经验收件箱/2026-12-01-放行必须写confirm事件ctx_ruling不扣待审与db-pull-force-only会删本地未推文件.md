---
step: 4b
applies_to: all
updated: 2026-12-01
source: QTW 形近字线三问回复 12-01（GM4 收录）
---

# 放行必须写 confirm 事件；ctx_ruling 不扣网站待审；db pull --force --only 会删本地未推文件

## 现象

- 只写了 ctx_ruling（文意判字记录）的格，网站待审数没有减。
- `db pull --force --only` 之后，本地还没推的文件被删。

## 原因

网站待审按（册,u）扣的是 `confirm` 裁定事件，ctx_ruling 只是依据，不是落定。`--force` 以线上为准覆盖本地。

## 做法

- 放行（看图放行、分类器按刻形落、AI 两路盲判一致）一律写带 u 的 confirm 事件，三字段 level／by／channel 必带；写完推库、核 `unpushed=0` 再报数。
- `db pull --force --only` 前先推后拉。
- u 只在册内唯一，金标键用（册,u）；样板见 dataset `human-review/qtw-995ejelvk0-pairs/v1`。
- 看不清的格交本书分析线两路盲判，不交用户。
- 已验证：全唐文 001–060 待审 1400→1170→1041→762（看图放行写 confirm、分类器按刻形落、用户一页聚类定夺）；「水清」「保堡」两组聚类等用户网站点。

## 涉及

- 小步号：4b
- 哪本书：全唐文（995ejelvk0）
