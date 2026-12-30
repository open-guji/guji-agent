# 4a 形近字桶：反查、三路盲判、放行（完整命令）

适用：待审格里属**混用字**（己已巳、日曰、千干于…）或**异义字对**的格；异体对不走这里（只登记）。全文背景见[形近字组总览](../../../knowledge/形近字组/总览.md)。已在全唐文 356 格、前漢書 1011 格实跑。

## 前提

- **放行门槛：三路全同且都高把握（12-23 起）**，2:1、含中低把握一律退待审；定义与代码出处见[总览](../../../knowledge/形近字组/总览.md)第五节。
- 授权组＝manager `feedback.majority` 的 `GROUPS`，组数现取（命令见总览第五节）。**新异义组书线自己判清不同义后加 `p:<两字>`，不用问用户**（用户 12-19／12-20）；**新增混用字组才要用户点头**；异体对不收。
- **AI 不看图**，只按文意；人名、地名、字号留人审。
- 缺省写**普通 AI 放行**（`level=ai`，`basis=wenyi_majority`），没有低置信档（用户 12-14 PST 定；旧档只在 `--low-conf` 显式开）。

## 步骤

1. **取格（含反查）**
   ```
   # 未出 v0.1 新册（3a 在 3d 之前，不打 D1 待审卡，直接读本地产物包）：
   guji text near-wenyi scan <书id> --vols … --vol-width <3|2> --cv <cv 仓> --out <目录> --from-pack <产物根> -w <工作区>
   # 已上线老册（读线上待审单）：
   guji text near-wenyi scan <书id> --vols … --vol-width <3|2> --cv <cv 仓> --out <目录>
   ```
   挑两类：页面带 grp 的异义型；**不带 grp 但库首位与整理本字落在同一异义字对里的格**（前漢書有 418 格）。不挑：切分类、缺字、符号、乱码、异体型。
2. **出材料**：
   - 未出 v0.1 新册：`guji text near-wenyi prep --dir <目录> --staging <暂存目录> --pre-launch [--products <产物根>]`（不查 D1 `pending_live`）。
   - 已上线老册：`guji text near-wenyi prep --dir <目录> --book-text <book-text 目录> --ws <书id> [--products <产物根>]`（或老脚本 `templates/near-groups/majority_pipeline.py`）。
   每组一个目录，出 A（正序）、B（倒序）、C（乱序）三份盲判材料；`cells.json` 里 `cell` 写成 `册:页:列:格`。
3. **三路盲判**：三个独立子会话（主线程直接开），**至少用两个不同模型**（同一模型判几遍只算一路，写入时会拒），各只读自己那份 `blind*.txt`、写同目录 `out*.json`（每条 `{idx, char, conf, both, isname, why}`）；不联网、不看图、不看别路输出；每路一次可读多组文件。
4. **汇总**：`… agg --dir <目录> --models <A路模型>,<B路模型>,<C路模型>` → `majority_in.jsonl`。不用再手工剔行：人名地名、两读都通、含中低把握、三路不同字的格，写入器都不放，只记备注。
5. **写事件**（缺省干跑，确认后 `--apply`）：
   ```
   GUJI_WORKSPACE=<书工作区> GUJI_ACTOR=<署名> python -m guji_manager.feedback.majority <目录>/majority_in.jsonl \
       --groups <逗号分隔授权组> --batch R-<书>-<主题>-<月日> --ws <书id> --products <产物根> --apply
   guji db sync -w <工作区> --only feedback/events/<批>.jsonl feedback/notes/<册>.jsonl
   ```
   条件：过上面的门槛、字在授权组和本格候选内、无人裁／AI 钉、不是异体对、前后字搭配硬检查不矛盾（如「子日」后接引语应为曰）。覆盖旧低置信批用 `--upgrade-batch <旧批>`。
6. **异体组待审格**写归一字：库首位在组内、整理本在组内或缺、AI 字不在组外、非切分缺陷时，`basis=canon`、`channel=script`，批次名 `C-<书>-canon-<月日>`。
7. **读回**：中心库只读 SQL（curl）
   `select batch,count(*),count(distinct u) from text_decision where ws=? and batch like ?`（用 `curl`，python urllib 会被拦成 403）；重取 `/api/pending` 看待审数。
8. **放行后核对**：大太、几凡、傅傳、十干等字对错率比混用字高，拿人裁金标回放核对（用户 12-13 取消了按批盲抽查）；错了按批次 `ruling_void --kind confirm --batch <批>` 撤。

## 登记新字对（别凭感觉加否决对）

- 新异义字对（不用问用户）→ cv `config/near_groups/shape_pairs.json`（只进登记表，不挂看图方法）；再加进 manager `majority.GROUPS`。
- 新异体对 → `shape_pairs.json` ＋ `type_override.json` 记 `variant`；是否暂归一另走 `registry.py` 的 `PROVISIONAL`（**先问用户**；改了会让 `char_decide` 指纹变、各册产物过期）。
- 混用字 → `wenyi.json`（要用户拍板）。
- 改完 `python scripts/build_near_groups_v2.py`（`--check` 验）、`pytest tests/groups tests/clustering`、`python scripts/check_near_conflicts.py` 查各表有没有矛盾，推 cv dev。判同字还是不同字的标准、各表谁是真源，见[总览](../../../knowledge/形近字组/总览.md)第六、七节。

## 找下一波

SCADA「形近字逐组推进」和看板 `near_group_board.sh <cv 仓> <输出目录>`（只读，见[看板与监测](../../../knowledge/形近字组/看板与监测.md)）；缺口 `near_group_book_audit.py`；分类建议 `near_group_classify.py`；高频新字对＝待审格里「库首位≠整理本字」按次数排、不在同一组的。私用码（整理本是 PUA 字）是码位问题，不是字组。

## 坑

- `u` 不一定全书唯一：前漢書同一 u 在不同册是不同格，事件键是（册，u）。
- 事件 `channel` 只能取 console／web_vote／opinion／script／llm／vision，不在里面会被严格模式拒写；册号补零（全唐文 3 位、前漢書 2 位）。
- `guji db sync --only` 会顺带推本地其他未推事件。
- cv `config/model-registry.json` 别用 `guji model registry` 整体重写，手工插条目。
- 看板把带 fold 的 near 组错标「已归一」的问题已改（只 variant 型算）；侯候是异义不归一。
