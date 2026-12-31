---
step: 2a
applies_to: all
updated: 2026-12-29
source: 汉书 38／44／52 册首发前（12-29），手钉重切页上 9 张旧卡与账错位；适用范围：manager 0.8.x
---

# 手钉页重切并标 main 后，要把待审卡和账对一次

## 什么时候用

对某页写了手钉（seg pin，改框、删格、拆格、合格），重跑出新包并标 main 之后；或任何「页级重切」标 main 之后，首发／发站之前。

## 做法

1. 取这一册现行 ★main 包，逐页对中心库账最新一行：包里 row_segment 的格键集合必须等于账该页 map 的键集合；再用 `guji uid sync <册> --products <包根> --label <★标签> --no-push`（在丢弃用的数据目录上跑）确认是 `unchanged`。
2. 取站上卡（Worker 的 pending-doc，读令牌），逐卡比「卡的格键 → 账现行 u」：`账.map[册:格键] == 卡.u`。不相等的卡就是错位卡，读者点开会看到旧切分上的候选字。
3. 处理：
   - 框没变、只是键被前面插入的格挤了一位（同一 u 的框在新旧账里相同）：`guji pending remap <册> --apply`（先不带 --apply 看计划）。
   - 框变了（拆格、并格、重切）或 u 已并入别号：`guji pending withdraw` 撤回，再按账现行键 `guji pending add --recheck --recheck-intent verify_landed --expect-u 格号=u`；先 `products pack fetch <册>`，否则卡上没有 alt。书文里是 □ 的格必须有卡。
   - 先查 `guji pending readers <册>`：有读者票的卡单列报协调者，不要直接撤。
4. `db push --only feedback/lists/pending/<书ID>/<册>.items.jsonl`，推前先 `db pull --only feedback/lists/pending/ --force`、备份；推后再读一次 pending-doc，核每卡键与 u、每个 □ 有卡。

## 为什么

账的号跟着框走，卡按（格键，u）存。手钉重切后格键会整体移位或并格，旧卡的 u 在账里指向另一格：站上显示的是现行格，候选字却是旧切分上那格的，读者可能选错字。汉书 38／44／52 册 12-29 用这个办法在 20 册 1.7 万张卡里查出 9 张。

## 注意

- 账与包同键并不代表卡对：包、账、书文三处一致，卡仍可能是钉之前开的。
- 对齐线用 `uid sync --local` 干跑报 blocked_retire，先查本机产物是不是现行 ★main 包。
- 脚本：ai-team `domain/CV/WYG/汉书卷首题列检查-1229/脚本/`（uidscan.py、packledger.py、cardcheck.py）。

## 相关

- 切分复核钉子与重切.md
