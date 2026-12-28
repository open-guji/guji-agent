---
step: 2b
applies_to: all
updated: 2026-12-14
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# 汉书升档回退：夹注碎条、seg pin 的 --ys 与 --ys-half、本机 db sync「inserted 0」

（12-14，CV2，汉书文渊阁本 05/12/13/15/32/35 册）

## 1. 对比新旧包先看清「旧」是谁跑的
重放包（如 0.10.62 重放）的 row_segment 产物可能仍是更旧的 cv（manifest 里 cv_version 为 0.10.50）跑的，只有后面的步骤重放了。新旧差异＝旧 cv 的 row_segment 代码＋书层新键，不是一个 cv 版本之差。判「新对旧错」前先逐列看图，旧包常把大字拆 a/b、整列错一格。

## 2. 真回退：格位表说夹注、图上不是夹注
`jiazhu_pair_wide_aspect` 或 `forced_jz_net_veto` 任一开着，jiazhu_step 会把 5 格压进约一个字高，出碎条，后面格号整体错位。cv 已加 `_step_guard`：碎条（格高<0.55 个 period）新出现就退回切前并打旗 `jiazhu_step_sliver`（cv dev 8e6d3970，仅 forced_jz_net_veto 开时生效，随下一个 PATCH）。夹注半格高实测 0.83–1.16 period。

## 3. 钉夹注列：别用 --ys，用 --ys-half
- `seg pin --ys` 重排整列，会把夹注行压成整格（15:26:1 的 32 格变 21 格，识字整列读歪）。
- 夹注列要用 `--ys-half <起>-<止>a=… --ys-half <起>-<止>b=…`（格数不变，只重排夹注半边），再逐格 `--move` 调大字格。钉完用本机重切验格数。
- pin 草稿从当前产物起稿，用哪个包起稿就用哪个包的格号；钉前核对 `seg-pin/<…>/格号对照.tsv`。

## 4. 本机 db 副本「部分拉取」与 db sync inserted 0
- 现象：本机 db 只拉了一部分，push／sync 拒（「部分副本，没拉 feedback/lists/proofing/」）。`guji db pull --force` 后，把 `seg pin --write` 的行手工补回 `feedback/verdicts/char-segmentation/manual-cells/items.jsonl`，再 `db push/sync` 报 `inserted 0 / files_written 0`，`db status` 的 unpushed 为空。
- 核对：补回后 items.jsonl 的 sha 与 `.central-state.json` 里该文件的 base 完全相同，所以 `local_changes` 判为无改动，push 什么也不送。即基线是在补回之后才写下的（pull／push 流程重算了 base），钉**没进中心库**，但本机显示已同步。
- 结论（部分是推断，未完全查实）：手工往数据目录文件里补行不可靠。要写钉就在拉全的副本上直接 `seg pin --write`、随后 `db sync`；本机拉不全就别在本机写，把钉命令交给有全量副本的人重写。写后务必 `db diff`／到中心库读回确认行在。
- 待办（给 manager）：`pull --force` 后应重算而不是沿用本机现状作 base；或 push 在 inserted 0 却本机有未登记行时报警。
