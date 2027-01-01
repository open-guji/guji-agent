---
name: guji-step2-pipeline
description: 古籍第二步「自动化流程」（guji pipeline）的分步向导与路由（2b 切分→guji-step2b-cut，2c 入库→guji-step2c-glyphlib，2d 形近字→guji-step2d-near-groups）：2a 跑一轮、2b 切分、2c 少见字入库、2d 形近字与出口判停。用户说"第二步""自动化流程""2a／2b／2c／2d""跑一轮""交单""标 main""降人审""切分错""少见字入库""字形库快照""形近字""判停""收口单""precheck""submit-round""round-check""待审分层"时用。逐轮的具体步骤见本页 references/rounds.md；新书从头开用 guji-step1-start；2d 过闸后文意判字、标点专名与 3d 出 v0.1 用 guji-step3-text，收单落票用 guji-step4a-compress。
---

# 第二步　自动化流程（2a–2d）

**这页是可直接照做的手册**：一轮怎么转、待审归哪个小步、什么时候停下问用户、交单前后的检查都在本页；长命令表在 [references/round-commands.md](references/round-commands.md)。依据：[第二步主流程](../../knowledge/2-自动化流程/主流程.md)、[常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md)、[第二步实战经验](../../knowledge/2-自动化流程/第二步实战经验.md)；规格以 manager `wiki/自动化流程/迭代流程.md` 为准。命令参数现查 `-h`。

## 分工

一批一般 10 册，批内一轮一轮转；每轮是一次 2a，里面按待审原因派活给各小步：

| 小步 | 做什么 | 用哪个 skill |
|---|---|---|
| 2a | 跑一轮：收修复、钉版本、交单、收轮检查、标 main、分析派活 | 本页＋[references/rounds.md](references/rounds.md) |
| 2b | 切分（含对位、页钉位） | [guji-step2b-cut](../guji-step2b-cut/SKILL.md) |
| 2c | 少见字入库、字形库快照 | [guji-step2c-glyphlib](../guji-step2c-glyphlib/SKILL.md) |
| 2d | 形近字看图一轮（**AI 驱动**；放行仍要分类器、库或整理本证据）＋出口判停闸（`--gate-only`）与导本地暂存 | [guji-step2d-near-groups](../guji-step2d-near-groups/SKILL.md) ＋本页第四节 |

- **前一小步没稳不做后一小步**（切分一动，格号、刻例、人裁锚都要迁）。后面发现前面的问题（2d 看到半字、列错位）：登记并回到那一小步，随下一轮统一重跑，不在后面补字掩盖；切分修复攒批，一轮最多一次。
- 靠文意才能定的字、标点、专名与 **3d 出 v0.1** 全部归第三步（3a–3d，见 [guji-step3-text](../guji-step3-text/SKILL.md)）。混用字组（己已巳、日曰、千干、戍戌）只按文意，2d 不判。
- **第二步在 2d 出口判停即结束（2026-12-30 定）**：不落 `book-text`、不发待审上网；过 `--gate-only` 并跑 `guji text stage-export` 导出本地暂存后，交第三步做 3a–3c 与 3d 出 v0.1。1f（先行册出口）和 2d 出口判停各有各的目标，互不替代。
- cv 的步名（layout、cut、read、decide）与小步号互不影响，说 cv 的步写 cv 步名。

## 入口检查（开轮前）

1. 先行册过了第一步出口（1f），G1 已点头；这批是哪几册；目标人审率（用户定过的值，没定过缺省 0.3%，G1 卡上确认）。
2. **已出 v0.1 的册剔出整册轮**：默认不整册重跑，改格走待审单（`guji-step4a-compress`）；确有批量或重大修复才做页级回放（从 `char_decide` 起，见 [v0.1后不重跑](../../knowledge/4-迭代/v0.1后不重跑改走待审单.md)），做完报。
3. 没有别的会话在跑同一批：`guji pipeline job ls --book-id <书ID>`；别人正在冻结期先和那条线对齐。
4. 版本：`guji --version` 落后先升，不问（总则第二节）；册配置的 `cv_version` 是硬闸，不加 `--allow-cv-mismatch` 绕。
5. 先 `guji db pull`、书仓 `git pull`，`GUJI_WORKSPACE` 指到本书。

## 一、2a 一轮的七步

```
收修复 → 发版钉版本 → precheck → 交单 → 收轮检查（含逐格比对）→ 标 main → 分析派活 → 记轮次
```

| # | 做什么 | 核对 | 停下 |
|---|---|---|---|
| 1 收修复 | 列每项修复：改了什么、从哪步起跑、影响哪些册页。书级开关缺省关；算法类修复附 `guji bench` 翻转清单（**放错字 0、变坏 0**），没有就不合进本轮 | 起跑步＝ `guji pipeline status <册> --pages all` 的最早过期步 | 要新开放行类别、改码位口径＝改方案，问用户 |
| 2 发版钉版本 | cv 有改动先发正式版（不在 dev 上跑）；册配置钉 cv、书级代码 k、字形库 g、语料号，推中心库；宣布截单时刻 | `guji pipeline job precheck --books … --cv … --code … --glyph-pin …` 退出 0（含册名并存检查） | precheck 退出 1 不交单 |
| 3 交单 | `guji pipeline job submit-round --book-id <书ID> --vols … --cv … --why …`（缺省干跑、`--go` 才交；`--pin` 钉执行机版本；`--ledger` 记单号）；`--why` 写清要回答什么 | 干跑里书 ID、书仓、页范围对；`guji pipeline job show <号>`；**跑完不通知，要自己查** | — |
| 4 收轮检查 | 整轮单缺省自动做（执行机存包后对 main 逐格比：改字、新放行、新退回、人裁有没有丢；切分不回退闸；标 main 前硬检查；待审分层）。手工补：`job submit --kind roundcheck` 或本机 `guji pipeline round-check` | 结论通过；各步页数非 0；产物不是和 main 一字不差 | 有改错、人裁／绑定丢失、检查不通过：**不标 main，先修**；看图认为无害要放行，先给用户看列清单 |
| 5 标 main | 整轮单缺省检查通过且没人裁掉格就自动 `pack promote`（`--no-finish` 关，`--finish-no-promote` 先看再标）；手工 `guji pipeline products pack promote … --label <标签>`，联动记轮次、字格身份账、上过站的册自动 `land` | `pack list` 的 ★ 在新包上；线上条目数＝中心库 open 数 | 包不是正式版 cv 出的会被拒，不要自行 `--why` 放行 |
| 6 分析派活 | `guji feedback pending-stats --ws … --text <书ID> --prev <上份 summary.json> --out <目录>`；从格数最大的类开始，**每类抽 20–30 格看图**再派 | `unknown` 要查清；报数写明口径 | — |
| 7 记轮次 | 包标签、待审 A→B、各小步增减、失败与耗时、基线（日期、cv、册配置版本）；每轮至少记一条经验 | 台账有记录 | — |

**第 4 步不能省**：新包把旧 main 已放行的字改成别的字、人裁掉格、整册 0 页却记成功，都不报错，只有逐格比对和闸能发现。**新包对旧 main 比，不是反过来**；报红先核方向和两个包的时间。

两种轮，**不混跑**：

| 轮 | 动了什么 | 从哪起跑 | 代价 |
|---|---|---|---|
| 便宜轮 | 只改裁定、白名单、码位、放行规则 | `char_decide` | 可多转 |
| 贵轮 | 切分、对位、语料、字形库快照 | 最早受影响的步（改字形库／对位参数／人裁→`glyph_match`；切分钉子／行切→`row_segment` 整册；清格→`cell_shrink`） | 攒批，一轮最多一次 |

**只重跑受影响的页是缺省做法**（落人裁、AI 裁定只影响几页时，不整册进队列）。

## 二、待审原因归哪一小步

| 待审里看到 | 归 | 先做 |
|---|---|---|
| S01–S04、seg_defect、整页整列成片错、对位类、页内待审 ≥5 格 | 2b | `seg check`；整页整列成片的切分问题在第二步就拦下，不出 v0.1、不上站 |
| `lib_missing`（`all_zero`）、L01／L03／L04／L05／R03、C01 stage_missing | 2c | `all_zero` 是 2c 出口，出 v0.1 前压到过关线（单册 ≤15、同字 ≤5、整批 ≤1%，认不出的字可留，须写去处）；`own_zero_borrow_has` 先查执行机读库 |
| 形近组、异体对、刻形字对、单边倒字对 | 2d（AI 看图）／补库 | 见 2d skill；单边倒字对多是库覆盖缺口，补参校字一侧 |
| 混用字组（己已巳、日曰、千干、戍戌）、需读文意 | 3a | 不在第二步判 |
| 夹注半格（己已巳／日曰） | 留人审 | 书级 `vis_ruling_half` 没开不放，要放须先有看图裁定 |

单个原因用 `guji_pending_reason` 查；完整分层见迭代流程第四节。**从格数最大的类开始。**

## 三、每轮派活前：用 pending-stats 与 benchmark 驱动

1. 分层看大头，每类抽 20–30 格看图确认做法在本书版式上成立；**先量法，后改算法**——一周里最大的几处「提升」都来自量法（标签挂旧格号、bench 判字口径与产线不一致、执行机缺 torch）。
2. 每条修复：缺省关 → `guji bench ab` 出翻转清单 → 放错字 0、变坏 0 → 再跑 2–3 册 → pending-stats 记基线。
3. 提放行规则前先用人裁回放算错率；人审有选择偏差，不能拿人裁估总体错率，量错放要对放行格随机抽查。
4. 待审只有一个口径：open 条目扣已落定的格（等于网站 `cells`）；出 v0.1 前没有线上单，量产物包并写明哪个包。`--ws` 写错会返回 0 格不是清零。

用法页：[待审统计与benchmark用法](../../knowledge/2-自动化流程/待审统计与benchmark用法.md)。

## 四、2d 出口判停与导暂存

1. 判停三问与**收口单自核**：剩余每类只能是「放行／留人审／算法再处理」，还有「算法再处理」（含切分残留），或 2c 首次入库 `all_zero` 超过过关线（单册 >15、同字 >5、整批 >1%），就不进第三步；线内的残余格留人审，收口单写去处。
2. `guji text launch prepare <册> -w <工作区> --label <2d★main 包> --gate-only` 判停（退出码 2＝有一项没过；**不写 `book-text`、不发待审上网**）。查四项：算法再处理、首次入库、本册切分硬闸证据通过且量的就是这个包、生效配置挂了按对分类器。四项一起查、一起报；**要 manager ≥0.8.229**：更早的版本首次入库恒为 0（读错了字形库文件），前两项一不过还看不到后两项。越过分别用 `--force`、`--allow-first-entry`、`--allow-no-hardgate 理由`、`--allow-no-pair 理由`，写明依据并报一行。
3. `guji text stage-export <册> -w <工作区> --label <2d★main 包>` 导出本地暂存（`reports/<册>/_staging/`），交给第三步（[guji-step3-text](../guji-step3-text/SKILL.md)）做 3a 文意判字（含仅重跑 `char_decide` 升后 3a ★main）、3b 标点、3c 专名与 **3d 出 v0.1**。

命令名与分段随版本变，以 `guji <步> commands`／`-h` 为准，查不到的段按人工步骤做并说明。

## 五、每步验收（按数据判，不凭感觉）

每批过 2d 出口前后各跑一次（只读，一部书一次）：

```
python3 <插件目录>/scripts/step2_accept.py <书 ws> -w <工作区> --near-steps <guji-scada>/guji_scada/near_steps.json [--vols 01 02] [--json 结果.json]
```

退出码 0＝三步都过，1＝有步不过，2＝读不到数据（缺＝未证明，不算过）。要装 guji-manager，令牌 `GUJI_DATA_TOKEN_READ`。

| 步 | 过的标准 | 数从哪来 | 不过先做什么 |
|---|---|---|---|
| 2b 切分 | 每册有切分硬闸证据、复核通过、量的就是现行 ★main 包 | 工作区 `seg-hardgate/`、中心库 ★main | 按 2b skill 第 5 节补量并重记；换了包只复核改过的列，再按新包重记 |
| 2c 少见字 | 每册现行 ★main 包里第一次进库的新字（`all_zero`）≤15 格、同字 ≤5 格，整批 ≤1%（`first_entry_batch.py`） | 2d 出口闸的 `reports/<册>/_v01/summary.json`（没跑闸＝没数过） | 出按字归并快审页（2c skill） |
| 2d 设置 | book_prompt、l2 jys、pair_clf、stages.pair 齐 | 中心库配置（`near_groups_readiness.py`） | 按 2d skill 通用缺省补 |
| 2d 放得准 | 自动放行 ≥99.9%、AI ≥99%、每个按图方法 ≥99%（已核 ≥30 格才评），没有「放行有错」的组；`flow_shape` 只作旁证，只报数不评 | guji-scada 形近字快照（每周算一次） | 按 guji-near-group-flow 处理该组；看看板按模型的建议门槛 |

- 放行率不是验收项：图判弃权的格交 3a，不算错；放行率低只说明 2d 帮上的忙少。
- 不用中心库待审数 2c：待审单比现行包旧（12-31 汉书 99 格里 57 格现行包已不在待审）。
- 快照没收进这批时，准确率那行会「不过」（没有数据）。出口当下以判停闸为准，快照更新后补跑复核，结果记进经验／台账。
- 报数时带快照日期和包标签。

## 什么要问用户

项目内会话按 [总则](../../knowledge/总则.md)第三节：交单、标 main、发版、推库、写库、发站都是流程内操作，直接做、做完报一行（标 main 会联动已上站册自动 `land`，报结果时说清）；项目外用户按 `guji-overview` 的「写操作」先问。本步要问：

- G2（新书首次上网站）：用户点头，点头前其余都做完。
- 新放行类别、新阈值、码位口径（改方案本身）；码位真归一／暂归一一律问；新增混用字组；花钱超 30 美元；不可恢复的批量永久删除。
- 放行字变化里有改错、人裁丢失：不推，先修（不是问）。
- 一轮用户花的时间超过约 30 分钟：说明上游预选或金标没做好，先改上游。
- 被本机权限层拦下：不换命令绕过，原文报上级。

## 坑

- **交单前一律先 precheck**；交单后返工多来自册 yaml 钉子压过 book_defaults、起跑步写错、交单后别的线又推修复。
- 语料漂移（CorpusDrift）拦 glyph_match：不用 `GUJI_CORPUS_DRIFT=warn` 绕过；撤批 → `guji corpus build` → 改钉 → 重交。升组配置要先看最低 cv 与对应底库号（[批量交单前预检](../../knowledge/2-自动化流程/批量交单前预检-语料与组配置对版.md)），先交 1 册试跑过 prep 与 glyph_match，再整批。
- 全步 0 页也记成功：标 main 前核每步页数；整册包摘要与现 main 相同会被拒。
- bench 交单 `--dataset-ref` 要完整 40 位 sha；A/B 验收两臂各用独立 `GUJI_PRODUCTS_DIR`（见 [AB验收与bench交单](../../knowledge/2-自动化流程/特殊情况/AB验收与bench交单.md)）。
- 任务库收尾通知按 `GUJI_JOBS_WHO` 找人，不在花名册会静默放弃：交单后用 `send_later` 定 60–90 分钟兜底，到点接着取包、比对、标 main。
- 推库纪律：没有全量字形库的机器不推字形；交单到出包之间不推；StaleBase 先备份再合并，不覆盖。
- 动格线的修复会改列号，标 main 前逐册比新旧格号，否则人裁／票错位。
- 新 k 合回书仓 main 必须等本轮所有单跑完（执行机只跟书仓 origin/main）。
- 多线同改一份册 yaml：推前先 `guji db sync`，只叠自己那几行。

## 命令速记（现行写法）

- 公共命令不带步前缀：`guji uid`、`guji review-pages`、`guji events`、`guji bench`。
- `guji pipeline seg check` 缺原图、缺 torch／权重、格位表读不到会报错退出，`--allow-incomplete` 才越过；只取一个语料文件用 `guji db pull --only corpus/<文件>`。
- 测试里要读本机状态的标 `local_state`，`GUJI_LOCAL_TESTS=1` 才跑（改 manager 时用）。

## 经验页

主路径先看 [第二步主流程](../../knowledge/2-自动化流程/主流程.md)；再看 [常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md)（按 2a–2e 分节）、[第二步实战经验](../../knowledge/2-自动化流程/第二步实战经验.md)、[自动重算（A／B／C 级）](../../knowledge/2-自动化流程/自动重算（A-B-C级）.md)。新踩的坑先搜再记进 [经验收件箱](../../knowledge/经验收件箱/README.md)（`/guji:note`）。
