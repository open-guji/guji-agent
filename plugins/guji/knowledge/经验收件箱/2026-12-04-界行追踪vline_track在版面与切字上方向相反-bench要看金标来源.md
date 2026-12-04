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
4. **形状为主、位置为小份**（汉书 26，C＝off 竖线形状＋on 的 x_at_top，C2＝反过来）：C 0.9652/split 15，C2 0.9565/split 31，on 32、off 8——只换边界 x 位置只收回一小半 split。D（on 臂竖线换成追线前的直线）split 41，比 on 还多；26 册 18 页两臂 verticals_straight 逐页相同，off 臂竖线本身也是折线。
5. **合成微差解释不了**（CV2 12-04，汉书 26，真实书层配置重跑）：竖线整体平移 1–3px、随机 ±2px、加斜率（下端偏 4/10px）、末段折线弯 6px、随机 ±6px 斜率，共 7 个臂，线动 10–61 列，列全对 111–114、split 8–19，都在基线 113/10 的噪声内；on 臂是 106/34。period_hold 也不救（106/32）。**切点确实对线差敏感（挪 1px 就有 10 列切线动 >5px），但这解释不了 on 臂多出的 24 个 split。**
6. **真追墨折线不同在哪**：x_at_top 比 off 偏 3–7px，**折点 y1 整个换位置**（某页 0 号线 y1 914→263）；6:1（唯一人核过切线的雙行小注列）on 臂整列格线相位挪 8–31px。形状改了的线让列图局部被不同地拉伸，平移模拟不了。根因回到第一步 vline_track 折线形状（折点位置 vs x_at_top 哪部分，在查）。

## 做法


- 比较两种版面产物对切字的影响，先看切字金标是哪条线出身：count 级金标只能用来看字数，split／col_exact 要在 cut 级（人核）列上读。
- 要定位是竖线还是列图上下端的贡献，用互换对照：on 竖线＋off 其余、off 竖线＋on 其余，各跑切字 bench；结论是竖线（cv 实验分支 `cv1/exp-vline-swap`，scripts/vline_swap_borders.py）；
- 切字 bench 的 count 级金标不能判 on/off 优劣，要对多 split 的列做 cut_check 人核（汉书 02/26 预筛 12 列）。
- 版面指标和切字指标不要互相替代；改第一步产物的 PR 要把下游切字 bench 一起看。

## 涉及

汉书、脉经、殿本、史記、朱楓林集；cv `border_detect.vline_track`、`row_segment`、`column_warp`。
