---
step: 1b, 2d
applies_to: 0.10.14
updated: 2026-12-04
source: cv 实验分支 cv1/exp-vline-chord（不进 dev）；朱楓林集 1 册、汉书 02/26、脉經 1、殿本 01 两臂
---

# 「追线后把折线收成弦（直线）」不能消除 vline_track 的多 split，还会让折线书变坏

## 现象

假设：vline_track 追出的折线让列图形状变弯，切字多出 split；把折线收成两端连线（弦）就能去掉这个因。实验分支 `border_detect.vline_chord` 做了这件事。

结果：多 split 的书上 split 没有按预期回到关臂水平（弦拉直证伪）；朱楓林集（四周单边框、界行真有折）弦拉直后变坏，该书正是 vline_track 开了才好的那本（on：split 0、错列 3；off：split 12、错列 16）。

## 原因

「折线 vs 直线」不是多 split 的因（汉书 26 把 on 臂竖线换成追线前的直线，split 32→41，更差）；真追墨折线与 off 折线的差在折点 y1 位置、x_at_top 偏 3–7px（见《界行追踪 vline_track 在版面与切字上方向相反》）。弦会把真弯的界行拉进字里，对折线书是净回退。

## 做法

别再试「收成直线」当修法；折线形状保留，要查折点位置与 x_at_top 哪部分让切字变坏（候选格网按下框锚定、相位量化 CV2 已评估：x 方向线差无意义，不立项）。弦拉直只作拆因钩子，不进 dev。

## 涉及

朱楓林集、汉书、脉經、殿本；cv `border_detect`（实验分支 cv1/exp-vline-chord）。
