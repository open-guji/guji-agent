---
step: 4d
applies_to: 0.7.x
updated: 2026-12-01
source: CV4 殿本 06 册官宫金标（Sheldon 人裁 11-30，dataset #244／#249，cv #2368）
---

# 给一组形近字补测试集：先挖候选、按机器定字聚类、全对不点，再把人确认的格做成「放行必须＝金标」的护栏

## 什么时候用

某本书某一册要给一个形近字组（如官／宫）补定字测试集和护栏，但手上人裁格太少（殿本 06 册原来只有 7 格）。

## 做法

1. 取该册 main 产物包，读 seed_admit（定字）、align_ref（参校字）、glyph_match（3a 前三），把「定字或参校字属于本组」的格全挖出来；再随机抽十来格「3a 前三含本组字、但定字不是本组字」当对照。殿本 06 册这样得到官 38、宫 5、对照 12，共 55 格，一页五分钟点完。
2. 页按机器定字聚类，卡上不印别的信息，**全对不点、不对才点真字**；对照堆里点「其他字」。页用 cv `review-artifact` 壳自建（不是 manager review-pages），点完用 Artifact read 读回，嵌在页里的 verdicts 与 rows 对条数。
3. 入 dataset：挂不随切分变的键（`u` 取字格身份账每页最后一条、页图 sha、`raw_page_px@top-right` 的 bbox），原始卡片和裁决放分片 `source-…/`，README 写谁标、哪天、格数。
4. 护栏：把人确认是本组字的格写成 `decide-bench/gate-cases/<书>-gold.jsonl`，类别 `wrong_admit_gold`（`human`＝金标字）：不放行不算错，放行了就必须等于金标字；官宫这类同字归一的写进比对（宮宫同字）。`guji bench run decide-guards --book <书id> --vol <册>` 跑。

## 为什么

逐格人标太贵；按机器定字聚类后绝大多数是「对」，点错的才是信息，十几分钟能过几十格。护栏只在「放行了」时才要求对，宁可送审，符合「自动放行错放为 0」。

## 注意

- 宫只有 5 格，成员少于 10，只能当回归门，不能报准确率。
- 取框注意：cell_shrink 的 `bbox_page` 的 x 从页右边量，裁图要 `x' = W − x`。
- 本书册名 11-29 改成两位（`06`），回归例里格号用新名。

## 相关

- cv `eval/decide_bench/guards_check.py`、dataset `char-groups/gold/README.md`「殿本 06 官宫 guan v2」。
