---
step: 2b
applies_to: 0.10.x
updated: 2026-12-01
source: MJ 三问回复 12-01（GM4 收录）
---

# 手工切分钉不让 row_segment 过期，需要 --force；db pull --force 会冲掉本地未推改动

## 现象

脉经第 2 册加了切分钉，row_segment 没重算；另有人 `db pull --force` 后本地未推送的改动丢了。

## 原因

钉子不改 row_segment 的指纹，步骤不判过期；`db pull --force` 以线上为准覆盖本地。

## 做法

改钉后跑 `--force` 重算；`db pull --force` 前先核 `unpushed=0`。升 cv 前先把 glyph_match 的旧值写进册配置。标注页按簇判；文意格先交大模型（脉经 211 格约 0.5 美元）。已验证：脉经第 2 册包内待审 571→459/15543（备选格表 v4.2、17 列切分钉、stroke_guard 0.35、read_3c、align_ref slack 2、快审回流）。

## 涉及

- 小步号：2b
- 哪本书：脉经（99k3i35yww）
