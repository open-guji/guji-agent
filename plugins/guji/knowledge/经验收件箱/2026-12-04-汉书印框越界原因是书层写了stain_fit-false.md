---
step: 1c
applies_to: 0.10.12
updated: 2026-12-04
source: 汉书 WYG 升钉 12-01（日志 12-01 印框 overreach 复盘）、CV1 seal-box bench
---

# 升钉时把 `seal_detect.stain_fit: false` 当「旧值」写进书层，就是印框越界（overreach）的原因

## 现象

汉书升钉 cv≥0.10.12 后，seal-box bench 的 overreach 6/7（0.857），门槛 0.572 过不了；印框是版框右上角起、边长＝版框宽的大正方形，框外的字被当成印下字处理。

## 原因（更正）

此前有的记录把原因记成别的（stain_fit 开了才越界、或归到框检测本身）。**实际是反的**：`stain_fit` 自 v0.10.12 起缺省开（框内墨点 1%–99% 分位收紧印框，对人核框 IoU 0.97–0.98），汉书书层被人为写了 `stain_fit: false`（想「保 0.10.7 旧行为」），关掉了收紧，才出现越界。同一批升钉包 A/B：false → overreach 6/7；缺省开 → 好转 3、变坏 0。

## 做法

- 升钉时，书层「旧值」不要整包照抄；新缺省开的开关（`stain_fit`、`outer_scale` 等）先逐项 A/B，再决定写不写。
- 汉书：已删该键并推库（base_rev 1942121），书层只留 `vline_track: false`、`crop_fix: true` 等；`stain_fit` 缺省开。
- 改书层 `seal_detect` 后，印框会进切字掩膜，须重冻冻结包；`stain_fit` 进 seal_detect 指纹，书层改动会让印章步过期。
- 殿本是例外：ZM 已写 `stain_fit: false`，那是殿本自己的决定，不要照搬到别的书。
