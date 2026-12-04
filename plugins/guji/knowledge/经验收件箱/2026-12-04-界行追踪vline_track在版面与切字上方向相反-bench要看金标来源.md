---
step: 1b, 2d
applies_to: 0.10.14
updated: 2026-12-04
source: 六书 vline_track A/B（汉书、全唐文、史記、脉经、殿本、朱楓林集，cv dev 1b35f17）；CV2 脉经 1 top_snap_bar 归因
---

# vline_track 让界行更准、切字 bench 却更差：先查金标是不是旧产物的线

## 现象

`border_detect.vline_track`（逐线追墨）开 vs 关，两个 bench 方向相反：

- 版面 bench（界行与上下框 line_ok_rate）：有金标的四本书 on 全胜（汉书 0.98/0.91，全唐文 0.98/0.77，史記 1.0/0.94，脉经 0.88/0.78）。
- 切字 bench（cut-2d col_exact、split）：汉书、殿本、脉经、史記 on 反而多 split（汉书两册多 40 处，脉经 1 多 92 处）；只有朱楓林集 on 明显好（off 臂 split 0→12、错列 3→16，该书界行折线多），全唐文持平。

## 原因（已查清的部分）

1. **切字金标有偏向**：汉书 cut-bench 230 计分列里 226 列是 `checked / count`（只核字数与位置），切线是冻结产物包（vline_track 关）里的线，不是人核的线。bench 度量的是「与旧产物切线一致程度」，off 臂近乎自洽。on 多 split 的 21 列里 19 列属此类，只有 `checked / cut`（切点人核过）的列才能当证据。
2. **不是 period、不是钉子**：脉经 1 的 14 列多 split，把页级 period 钉回 off 臂后 split 不变；带钉子的列整列随版框平移，不增 split。
3. **互换对照（12-04）：多 split 全跟竖线走**。汉书 26：on 0.9304/split 32、off 0.9913/8；on 竖线＋off 其余 0.9304/32，off 竖线＋on 其余 0.9913/8。脉经 1：on 210、off 132；A 207、B 133。上下框、抬头框差异对切字几乎无影响（汉书 26 上下框 0 页不同，脉经 1 只 5／4 页）。
4. **形状为主、位置为小份**（汉书 26，C＝off 竖线形状＋on 的 x_at_top，C2＝反过来）：C 0.9652/split 15，C2 0.9565/split 31，on 32、off 8——只换边界 x 位置只收回一小半 split。
   但「形状」不是折线 vs 直线：D（on 臂的竖线换成折线拟合前的直线）反而 split 41，比 on 还多；26 册 18 页两臂的 verticals_straight 逐页相同，off 臂的竖线本身也是折线（153 条 segments>1）。**逐列核对：两臂竖线位置差很小**（汉书 26，split 差>0 的 10 列最大差中位 4.1px、中段 0.8px；差=0 的 105 列 3.1px/0.8px），最大差多在列上下端外推段，只 3/10 近拐点，split 差不集中在拐点。
5. **列图几何一变，切点候选就重抽**：同一物理位置的候选集合与选择会变（候选种类分布两臂几乎相同，只是个别切点换了候选）。

## 做法

- 多 split 的修法在切字（CV2）：切点对 ≤5px 的竖线差也敏感，不是靠改 vline_track 能解。

- 比较两种版面产物对切字的影响，先看切字金标是哪条线出身：count 级金标只能用来看字数，split／col_exact 要在 cut 级（人核）列上读。
- 要定位是竖线还是列图上下端的贡献，用互换对照：on 竖线＋off 其余、off 竖线＋on 其余，各跑切字 bench；结论是竖线（cv 实验分支 `cv1/exp-vline-swap`，scripts/vline_swap_borders.py）；**结论：根因在切字**——切点对几像素的线差敏感（列图一变候选重抽），不在第一步版面；改进归切字（候选格网按下框锚定、相位量化等）。
- 版面指标和切字指标不要互相替代；改第一步产物的 PR 要把下游切字 bench 一起看。

## 涉及

汉书、脉经、殿本、史記、朱楓林集；cv `border_detect.vline_track`、`row_segment`、`column_warp`。
