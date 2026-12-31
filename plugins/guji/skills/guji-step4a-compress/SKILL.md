---
name: guji-step4a-compress
description: 第四步 4a 待审压缩（循环）：对齐包与单、pending-stats 分层、校标签、按待审原因码分桶、按桶做（缺件、切分、撤库复核、缺字、文意类与形近字三路盲判、异体对、参校差异）、写事件推库读回、报数、出口自检。用户说"4a""压待审""待审怎么降""待审原因码""pending-stats""分层""分桶""land""出包收尾""收单""落票""换包""格号变了""钉子还是重跑""待审口径""报数""形近字对登记""形近字待审""多数票""大套书分档"时用。人在网站点清剩余格用 guji-step4b-clear；字形库自检 4c；参校本对照 4d。
---

# 4a 待审压缩（循环）

**这页是可直接照做的手册**：顺序、命令、判断表、停下来问的条件都在本页；做形近字桶的完整命令在 [references/near-groups-majority.md](references/near-groups-majority.md)；为什么这样、数据与教训在 [4a 分析与依据](../../knowledge/4-反馈迭代/4a-分析与操作流程.md)。命令参数现查（`guji feedback -h`），逐步命令表在 `guji-iterate` 的 [proofing](../guji-iterate/references/proofing.md)。总图见[第四步主流程](../../knowledge/4-反馈迭代/主流程.md)，这条线的指示见 [GM4 线](../../knowledge/4-反馈迭代/GM4线-指示与经验.md)。

**4a 做的是什么**：把 2b–2d、3a 的做法用在**待审格**上（对象从整册产物变成待审格），改动写事件或对待审格局部重放，不整册重来；**不是退回**。**出口**＝C01 与 unknown 为 0、每个原因码都有落点、剩下全是要人点的格，交 4b（用户 12-13 定）；大套书不要求归零（[分档推进](../../knowledge/4-反馈迭代/大套书分档推进与4a闭环.md)）。

## 入口检查

- book-text `text_version` 在 0.x（≥1.0 走 4e）；该册已在 book-text main，待审单已上线（第二步的事）。
- 书线交来第三步残留清单（TSV，放书仓 `reports/`）：仍开着的待审格、专名 `new_candidate`／`ambiguous`、未过验收线的类别。
- 一书只留一条写库线；别的会话正在收同一批票先对齐。

## 一轮的顺序

```
对齐 → 分层（缺件先清零）→ 校标签 → 分桶 → 按桶做 → 写事件·推库·读回 → 报数 → 出口自检
```

一轮一两个小时内收口一个桶；每桶先小批证明**放错字 0、变坏 0**，再批量。

### 1 对齐包与单（多数时候不用做）

- 核「待审单版本＝现 main 包」。最新包标 main 时已自动收轮检查，已上过站的册自动 `land`，**不用手动换包**（manager `round-check` 会报「待审单落后 main」）。
- 只有补跑出了新包而单没刷新：`guji land <册> --text-id <书ID>` 先出计划再 `--apply`；批量加 `--no-publish`，并设 `GUJI_AUTO_ONLINE_LISTS=0`（发站全站统一发，规划线是唯一发站方）。格号变了只走 `guji feedback swap …`（格级对照表）。
- 落票归定时收单线，书线不手跑 `collect`；自己写了事件后 `guji db sync`。
- **取现网数**：`/api/pending?book=<书id>&vol=<册>` 的 `cells`（约 1 分钟缓存），逐册相加。**开工先重取，别沿用旧数**。

### 2 分层（先看缺件）

```
guji pending-stats --ws <书ID> --text <书ID> --vols 1-120 --book <书名> --out <目录>
```
`--ws` 是书 ID 不是路径（写错出 0 格）；`--book` 取书级文意字组；不用本机 pull 的库。**先看 C01 与 unknown 是否为 0**：
- C01 非 0 → 补件（升执行机 glyph.db、补字组模型／提示词、修参校路径），从 `char_decide` 重跑；**不进人审**。脉经例：41 格 stage_missing 是 land 没带 glyph.db，`guji db pull -w <书仓克隆>`＋`guji pipeline products pack fetch <册> -w .`＋`GUJI_ACTOR=… guji land <册> -w . --text-id <书ID> --no-pull --no-publish --apply` 即清零。
- unknown／空标签非 0 → 规则漏了，报 GM2 补规则，该格先不处理。
- 现网标签是旧判据（看不到 C01／X06 行、并格新判据）→ 先从 `char_decide` 局部重标，其余数字暂不当基线。
- 页内待审 ≥5 格先按页体检（`templates/page-scan/`），≥5 格的字对按对修（`templates/near-groups/pending_near_scan.py`），别一律重跑（[待审分诊](../../knowledge/4-反馈迭代/待审分诊-按类决策.md)）。

### 3 校标签（占比反常的码必做）

格数前五的码各抽 20 格看图，问「标签说的根因对不对」；<80% 就是这个码要改：先在[原因码页](../../knowledge/4-反馈迭代/待审原因码-校准与每码下一步.md)第五节记一条再改判法，不等攒够。**切分类只信人核**（AI 读小图判「一半误报」是错的，脉经 12 格人核 11/12 确有切分错）。

### 4 分桶

每格归一个去向，派活表见下节；每个原因码谁做、出口见[原因码页第三节](../../knowledge/4-反馈迭代/待审原因码-校准与每码下一步.md)。**形近字格别只信看板**：看板只统计页面带 grp 的格；原因是 `variant_pair`／`near_form_guard`／`ref_ocr_diff`／`lib_sparse_dissent` 的格不带组，要按（库首位，整理本字）查 v2 登记表反查（`majority_pipeline.py scan` 已含）。

## 分桶与做法（每格一个去向）

> 所有「放行」都是 AI 级 confirm 事件，过 `release_gate`；**人裁不覆盖、不撤**。

| 桶 | 原因码 | 做法 | 要点 |
|---|---|---|---|
| 缺件 | C01 | 补件→从 `char_decide` 重跑，收单 | 不进人审、不进网站 |
| 切分 | S01–S05、seg_defect、L05 | [2b](../guji-step2b-cut/SKILL.md)：钉子→重切→`seg check`；整页对不上先 1d 重对位；并格按 jiazhu 拆左右 | 并格判据：宽高比 (1.6,3.0] 且框高 ≥0.7×本页同类中位数；扁字（一入八寸）不是并格；seg_defect 里可能混着撤库重审／外来墨降级残留，先分 X06；起手先 `guji seg check <册>` 再 `guji seg reconcile <册> --check <目录>` 对账（盲区＝seg check 少判据或标签非几何，放行漏＝按册抽 12–20 列看图定查准），见[切分问题检测](../../knowledge/2-自动化流程/特殊情况/切分问题检测-盘点与流程优化-2026-12-15.md) |
| 撤库复核 | X06 | 比当年撤的库标与现字：同＝撤错，恢复库例并放行；异＝撤对，只放行现字；拿不准交书线标注 | QTW 29 格：26 放行、1 留网站、2 本在待审 |
| 缺字／没认出 | L01、L02、L04 | [2c](../guji-step2c-glyphlib/SKILL.md) 入库：按簇首例人裁入库，重跑由库放 | 先补库后放比放宽规则稳；`lib_missing/all_zero` 新字本是 2c 出口，v0.1 前清零 |
| **文意类** | H01，形近 Z/N/V 里的**混用字**与**异义字对**，R02 的 `ref_absent` | **3a 文意三路盲判，三路全同且都高把握才放，AI 不看图**；其余退待审 | 形近字固定做法见 [references/near-groups-majority.md](references/near-groups-majority.md)；R02 开放填字已停用（12-19，AI 只在登记形近组里选，组外格留人审） |
| 形近异体 | V01、异体对 | **只登记成异体，不处理，自然留待审**；字形特别像且字少才暂归一（先问用户）；有空逐对训练 | 异体对不走三路盲判 |
| 参校差异 | P01、P02 | `near`→第二文字证人（`templates/ref-witness/`）**只给人点的格排序，不放行**；`ref_frag`→勘误层；`codepoint`→码位表；`shift`→CV2 重切；`no_top`→人审 | **AI 二选一已停、网站二选一卡已撤**（用户 12-13）；没有可放行子类 |
| 参校缺字 | R01、R04 | R01：`box`／`dropped` 先判是不是字，`pua` 是码位问题不是字组；R04 找第二文字证人，没有就人审预填库首选 | 圈号符号 L06 开 5-b 符号字表放行 |
| R02 参校无字 | R02 | `ref_unaligned`→页级补位（1d）后重标；`ref_absent`→3a 文意 | 全唐文 12-14：R02 458 格里 `ref_absent` 445；两路文意只放 AI 字＝机器首选的格，其余留人审并挂 ai_notes。没有 `pending_reason_kind` 时用 `templates/pending-triage/ref_gap_kinds.py` 算 |
| 遮挡、标点专名 | D01／D02、A01–A03 | D01 按印章遮挡规则放；D02 人审；A 类留到标点阶段 | |
| 人裁类 | X01–X05 | 网站人审（交 4b） | |

**取数小批法**：只 pull 涉及册（`guji db pull --vol <册…> --no-glyph`；不带 `--vol` 会拉整库约 25 分钟）；逐格上下文只稀疏检出需要的 book-text（`--filter=blob:none --sparse` ＋ `sparse-checkout set --no-cone 'Book/v/k/0/<书ID>/default/*.char.json'`，整仓 11G）；cells.tsv 已带 `u`。取图用 cv `crop_cell_by_key`（`box='char'`，右上原点）或 `guji text crops`。

### 文渊阁四书的终判覆盖（12-15）

系列层分类器 `pair_clf_wyg`（组 wenyuange v19，`final:true`）已对前漢書、三國志、後漢書放开终判（史記留 @9，书层直接写 `stages.pair`）；**各册 5a（`char_decide`）按指纹过期，要重跑**，重跑后待审会再降一批——**先看板对比再分桶**。终判只对档 3、无归文意、各对一致才定字。书层 `stages.pair` 逐键盖过组层（只写 `model` 时组层的 `final` 仍生效）。

## 5 选改法

**钉子（写事件）＞局部重跑＞整册重跑**；只改判字名单只对待审格单跑（[不重跑改走待审单](../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md)）。改缺省会让产物过期，先 `code_equiv` 核对（[改缺省与 code-equiv 核对](../../knowledge/4-反馈迭代/特殊情况/改缺省与code-equiv核对.md)）。版本、组配置攒成一档再重放，在途单先停再升版。

## 6 写事件、推库、读回

1. 写 confirm 事件：带 `u`（取现行账 `guji uid show`）与 `level`／`by`／`channel`；`channel` 只能取 console／web_vote／opinion／script／llm／vision；AI 级过 `release_gate`。配对一律（书，册，u）；前漢書同一 u 在不同册是不同格。
2. **12-16 起人裁／confirm 改走新表 `text_decision`**（`/v1/decision/submit`），命令以[撤事件与推库闸第三节](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)为准，切换后别再往 events 追加 confirm。
3. `GUJI_ACTOR=<署名> guji db sync [--only <路径>]`，核 `unpushed=0`（`--only` 会顺带推本地其他未推事件）。
4. 事件写了格没离开待审：查[一条规则](../../knowledge/4-反馈迭代/特殊情况/AI级裁定要写confirm事件才离开待审.md)四条（kind=confirm、（册，u）、v 在落定集合、level 对）；写 `ctx_ruling` 不落定。
5. **读回**：中心库只读 SQL 数 `text_decision` 批次格数（用 curl，python urllib 会 403；令牌 `GUJI_DATA_TOKEN_READ`，云端要 `SSL_CERT_FILE=~/.ccr/ca-bundle.crt`）；重取 `/api/pending` 看 `cells`；对不上 `guji pending-parity`，再 `guji pending-settle`（先不加 `--apply`）。
6. **撤**：只撤 AI 级——`ruling_void --kind confirm --batch <批>`，先 `--dry-run`，不带 `--sync`；撤后条目要重开才回网站。land 前仍挂着 AI confirm 的条目会被当已放行关掉，要重开复核先撤 AI 事件。

## 7 报数

```
<书> 总待审 <N>（较上次 ±<Δ>）口径：线上 cells／包（未上站） <日期时间，洛杉矶时间>
```
减量拆三栏：**改标**（判据变了，旧码→新码）、**对账关单**、**真减少**（新判断、新放行、人点）；再附按桶余量和出口三数（C01、unknown、无落点码数）。未上站的册报包口径并注明，不与线上数混加。

## 8 出口自检

- [ ] C01、unknown 为 0
- [ ] 每个原因码有落点：已修／已按对应小步做完／确定留人（异体对、无第二证人的 ref_ocr_diff、人名地名等）
- [ ] 现网 `cells` 与中心库对账一致，报数含三栏
- [ ] 形近字桶已反查不带组的格，放行批已抽样无错
- [ ] **交用户上站审阅前加做 5 项前置体检**（详[康熙 04/05 框检切分与 GM4a 前置体检](../../knowledge/4-反馈迭代/康熙04-05框检切分与GM4a前置体检-2026-12-30.md)）：
  - 框检与抹框优先整框 `exact_poly_erase: true, end_fallback: false`＋`_snap_frame_y`（`#3083`），关 `split_inner`／`recall_x_tol:24`；逐格 `frame_strip` 禁兜底（金标 25% 伤笔画 vs 0%）
  - `ring_read` 与 `circle_recall` 分开判：**未经该册看图抽检不得开 `circle_recall`**（康熙 04 册 21/21 误伤 `亻`；05 册 `ring=None` 15+ 误伤 `刂/力/卩` 且劈坏 `剶`）
  - 跑 `seg_detect.py` 全册扫查，**复核时并排看「原页框＋实际 `char_patch`」**（`FOR/Fend/Lh/Lv` 读原列图，会误报已擦净的框杠，但能抓出吃下字、宽夹注与残角）
  - 查 `char_decide/_revgate_dropped.json`（防静默丢人裁，如 04 册 42 条）与 `pending_reason=None`（如 05 册 553 格 `seg_defect` 未打码）
  - 核 GM3a–3c 完整度：`book-text` 是否齐 `char/punct/entity` 且版本跟上 `char.json`，形近 `variant_pair` 是否已反查 `v2.json` 并补标 `variants.pairkind.tsv`（05 册 258 格缺标，19/20 头部对已在 `v2.json`）
- [ ] 剩余全是要人点的格 → 交 [4b](../guji-step4b-clear/SKILL.md)

## 要问用户

流程内的事（标 main、land、推库、撤 AI 事件、发站、已授权组的三路放行、新增异义字对登记）直接做、做完报一行（总则第三节）。**要问**：新放行档或新阈值、**新增混用字组**、码位真归一／暂归一、花钱超 30 美元、不可恢复的批量永久删除。单个字拿不准不问，挂网站待审。

## 坑

- 补跑出包后待审单不自动刷新，先收单再外推数字。
- 标 main 对上过站的册会自动 `land` 并发站（[收单推库发站的坑](../../knowledge/4-反馈迭代/特殊情况/收单推库发站的坑.md)）。
- 册名别名（改过册号的书）：旧名写进新册 yaml 的 `aliases`，推库后跑一次 `pending-parity`。
- 册号补零：全唐文 3 位，前漢書 2 位。
- 推库不设 `GUJI_ACTOR`、事件缺 `u` 会被拒；先 `guji uid stamp <文件> --write`。
- 子会话不能再开子会话，三路盲判要从主线程直接开。
- **报数必须回读线上 `/api/pending-index` + `/api/pending`**：别只拿 `pending_live - text_decision` 估算；Worker `pendinglive.ts` 对 `recheck=1` 硬规则 `e.level <> 'ai'`、对 `a/b` 夹注硬规则 `jiazhuHoldSql` 会拦住 AI 级隐藏（全唐文实测差 647 格；不擅自伪造 `level='human'`，须用户明确授权后升级并挂 `supplement_of`）。
- **切分卡先查 `u` 跳号与原列上下文**：如 `u` 前后连续中硬插大号 `u` 且 `cands` 全横画＝重切幽灵格（应删格）；`recheck` 只是布尔状态位，会覆盖 90% 的真实 `pending_reason`，须回溯原原因重分桶。
- **抓到 1 处真错字立刻全卷同类回扫**（含不在待审单里的格），先合入 `book-text` `dev` 再现拉实字写 `confirm`（守 `GUJI-886` `ai_check`）；子格 `a/b` 的 `extra._ev.target.slot` 必传 `null`。
- **切/框检回归别只信指标，必看真实 `char_patch` 像素**：`seg_detect` 对原列图算 `FOR/Fend`，会误报已擦净的框杠；反过来 `circle_recall` 在无看图校验时会劈穿笔画（如 `05:107:3:21 剶`）。
- **集中爆发的 `garble_gate` 先查参校占位符**：康熙 05 册 `265/269` 全是 `𠀤` 命中 `shadow_veto`（`cov=0.991–0.996`），系 Kanripo 补字码而非真乱码。
- **工具环境坑**：`guji-data` `changes` 分表（`ch_*`）需 `guji-manager >= 0.8.221`＋`#2565`；受限网络装不了 `onnxruntime` 时，开了 `glyph_ocr` 的册会拒跑 `guji pipeline`（exit 2）；改了 `variants.pairkind.tsv`／`never_group.json` 等文件后及时 `guji corpus build` 消除指纹漂移。

## 脚本与入口

| 要做什么 | 用什么 |
|---|---|
| 分层、按页体检、逐格分路 | `guji pending-stats`、`templates/page-scan/`、`templates/pending-triage/` |
| 形近字：反查、盲判、写事件 | `templates/near-groups/majority_pipeline.py`；看板 `scripts/near_group_{status,compare,board.sh}`；缺口 `scripts/near_groups_readiness.py` |
| 对账 | `guji pending-parity`、`guji pending-settle` |
| 推库闸、撤库体检 | `scripts/sync_void_precheck.sh`、`templates/sync-void-check/` |
| 人点的页 | 交 4b：`guji review-pages build …` |

## 经验页

[4a 分析与依据](../../knowledge/4-反馈迭代/4a-分析与操作流程.md)、[原因码](../../knowledge/4-反馈迭代/待审原因码-校准与每码下一步.md)、[形近字组总览](../../knowledge/形近字组/总览.md)、[压待审通用做法](../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md)、[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)、[写事件与落票的坑](../../knowledge/4-反馈迭代/特殊情况/写事件与落票的坑.md)、[落字四步](../../knowledge/4-反馈迭代/落字到book-text四步与F0-L0成因码.md)、[全唐文 061–120 压审总结与前置根治](../../knowledge/4-反馈迭代/4a-全唐文压审总结与前置根治-2026-12-28.md)（W0–W6 七波法、脚本台账、6 条坑、形近字/文意/Pipeline 前置矩阵）、[康熙 04/05 框检切分与 GM4a 前置体检](../../knowledge/4-反馈迭代/康熙04-05框检切分与GM4a前置体检-2026-12-30.md)（整框抹除 vs 逐格切框、`circle_recall`/`ring_read` 分离、`seg_detect` 局限、`_revgate_dropped`、`variant_pair` 缺标反查与 GM3a–3c 核对）。
