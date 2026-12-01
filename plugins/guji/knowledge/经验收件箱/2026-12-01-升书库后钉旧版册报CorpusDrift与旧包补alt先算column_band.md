---
step: 4a
applies_to: 0.7.x
updated: 2026-12-01
source: QTW 总览三问回复 12-01（GM4 收录）
---

# 升书库后钉旧版的册报 CorpusDrift；旧包补 alt 先本机算 column_band

## 现象

书库升版后，钉旧版本的册拒跑报 CorpusDrift；旧包补 alt 时缺 column_band；cut_gate 在双线版框上假报。

## 原因

书库号变了而册钉的是旧号；旧包没存 column_band；双线版框被当成粘连（cv #2295、#2328 已修）。

## 做法

- 比 grid 一致就用 `guji corpus pin --same-output-as` 重钉。
- 旧包补 alt 先在本机算 column_band。
- 新 cv 的键只写 061 以后的册层，不写 book_defaults；061 起钉 cv≥0.10.9。
- 报数写明口径变化：001–030 待审 226→174（网站人点、第 4 层 AI 两路盲判一致放行 35 格、寇𡨥／市／胄口径批量落）；031–060 首次上站 588；合计 762。大类 ref_gap 191、ref_ocr_diff 147、recheck 105。
- 看不清的格（约 42）不交用户看图，书线自己定，可先交大模型判。

## 涉及

- 小步号：4a
- 哪本书：全唐文（995ejelvk0）
