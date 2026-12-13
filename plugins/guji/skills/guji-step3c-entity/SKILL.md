---
name: guji-step3c-entity
description: 第三步 3c 专名的做法：书名、人名、官名、地名匹配 book-index 实体，省称与同名消歧，库无清单与建档，回挂，朝代合理性，抽样验收。用户说"专名""实体匹配""new_candidate""ambiguous""matched""库无""回挂""book-index""书名人名官名地名""专名验收"时用。判字用 guji-step3a-judge，标点用 guji-step3b-punct。
---

# 3c 专名

只写顺序、判断和入口。总图见 [第三步主流程](../../knowledge/3-文意与知识/主流程.md)；步骤细节见 manager wiki `文意与知识/标点与专名-步骤.md`。**3c 不改字**，写 book-text 的 entity 线，匹配 book-index 实体。

## 顺序

1. **入口检查**：同 3b；专名与标点可同遍出，改字后要局部重标。
2. **标注**：人名、书名、官名、地名、朝代年号一遍标出；产出 `matched`／`matched_multi`／`new_candidate`／`ambiguous`。拿不准的标待确认，不硬挂。
3. **匹配**（规则全文见[批量匹配规则](../../knowledge/3-文意与知识/专名全书复核的批量匹配规则.md)）：先归一再比，再说库无；同名多条时先过朝代合理性（[先过朝代合理性](../../knowledge/3-文意与知识/专名重配先过朝代合理性只纠错链不降级.md)）；2 字别称不自动命中；省称书名要看撰人、前缀、排除泛称。
4. **库无清单与建档**：小批量直接在 book-index 建（新铸号车道先合，条目后合），大批量交实体库项目；回挂时 `new_candidate` 改 `matched`，省称并入同步 `end_offset`、anchor.end、删被吞 span。
5. **入库检查**：`local_check.py`（含 strict）全绿；`《》` 对与 work 实体起止一致；`matched` 的 `entity_id` 存在；同 `(type, text)` 不既 matched 又 new_candidate；落库后升 patch。
6. **验收抽样**：按类型分层，人名、书名、地名、官名、朝代年号**各抽 ≥30 条**，分别报错率；每类**点估计 ≤10%**（用户 12-13 定）；书名、地名同名多，附错因分布；种子、清单、结果写进顶层 `review`。

## 坑

- 「库里唯一」≠安全：同名人（太祖、王建、馬氏）、同名异地、帝号、字号省称要上下文佐证；单字人名和帝号要人裁。
- 国名＋王（趙王、楚王）定人错率约 10%，别落，写 ambiguous 加候选。
- 纪年串（某王某年、干支日期）不是年号；篇名挂上位书用 `coarse: part_of_work`。
- 换包／增删格一律带格级对照表（`--cell-map`），不带表的 auto_remap 会切坏专名。
- 回挂别家结果前先对当前文件数实数，不信总结文字；多个会话同改 entity.json 易冲突，从 origin/main 新分支重做。
- 专名里的混用字（己已巳等）不放行给 3a（`in_name`）。

## 脚本

`tools/dianjiao/entity_match/`；book-text／book-index 仓的 `local_check.py`、`bump_original.py`、`mintid.py`。**3c 目前没有 `guji text` 命令入口。**

## 经验页

[专名全书复核的批量匹配规则](../../knowledge/3-文意与知识/专名全书复核的批量匹配规则.md)、[先过朝代合理性](../../knowledge/3-文意与知识/专名重配先过朝代合理性只纠错链不降级.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)专名节、[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)。

## 要问用户

新增实体类型、批量建档的朝代口径；验收线未过要不要放宽。其余流程内的事直接做。
