---
name: guji-step2c-glyphlib
description: 第二步 2c 少见字入库与字形库维护的做法：库里缺刻例的字头怎么补、快审页、冷启动一条龙、快照与钉版本、撤库与键漂、lib_missing／stage_missing 待审怎么重标 land。用户说"少见字入库""字形库快照""库里没有这个字""刻例""lib_missing""all_zero""own_zero_borrow_has""stage_missing""glyph.db""撤库""键漂""冷启动""g 钉版本""char_card""新字快审""单边倒字对"时用。一轮怎么走用 guji-step2-pipeline；切分用 guji-step2b-cut；形近字用 guji-step2d-near-groups。
---

# 2c 少见字入库与字形库

**这页是可直接照做的手册**：出口、顺序、判断表、停下来问的条件、坑都在本页；快审页的数据准备／裁图／出页命令、入库发布与冷启动的完整命令在 [references/](references/)（[lib-missing-char-card.md](references/lib-missing-char-card.md)、[publish-and-maintain.md](references/publish-and-maintain.md)）。依据与数据：[第二步主流程](../../knowledge/2-自动化流程/主流程.md)、[字形库维护与刻例](../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)、[实战经验-2c](../../knowledge/2-自动化流程/特殊情况/实战经验-2c-字形库.md)。命令参数以 `guji glyph-db -h` 等为准。

## 出口（12-15 复盘，用户定）

**新字压到过关线才过 2d 出口**（这也是 2c 的验收；2027-01-01 用户改，原为清零——个别认不出的字本步清不掉，压到低水平即可）：`lib_missing` 且 `detail=all_zero:*` 的格数，`guji text launch prepare … --gate-only` 会数，**单册 ≤15 格且同一字 ≤5 格过，超了退出 2**（`--first-entry-max-vol`／`--first-entry-max-char` 可调；`--first-entry-routed <文件>` 列已转走的格号——转 2d 形近字、转改字或 3a、收口单写了去处的，不算 2c 残余；`--allow-first-entry` 仍为人定放行，收口单写明；要 manager ≥0.8.235，更早版本是「非 0 就退出 2」，≤0.8.229 这个数恒为 0）。**整批还要 ≤ 本批待审的 1%**：单册闸看不到整批，跑 `python3 plugins/guji/scripts/first_entry_batch.py <工作区> [--routed <同一份转走清单>]`（读各册 `reports/<册>/_v01/` 的 summary.json 与 cells.tsv）。**每个残余格必须有去处**并写进收口单：已入库／转 2d 形近字／转改字或 3a（整理本疑错）／认不出留待审，没去处的格数为 0（闸数不了这条，收口单核）。单字超 5 格说明是系统性问题（如汉书 𮪍／騎 25 格），先定口径（形近字或码位归一），不要靠放宽线。留在待审的残余格不要带进待审单上线拖成 4a，要挂明去处。每批新册 2a 第一轮标 main 后**当天**出一次按字归并的快审页（做法在 references）。`own_zero_borrow_has` 走 `guji glyph-db backfill`，不用人点。

## 入口检查

- **切分稳了才补字**：补了会被重切作废。2b 的出口（切坏格 0、格号不符 0、切分硬闸过）未过先回 2b。
- `guji db pull`（**不加 `--no-rebuild`**）确认 `behind=0`，备份本机 glyph_store；设 `GUJI_ACTOR`。
- 手上的包是该册 ★main 包，`pack list` 看清；缺包的册先 `guji products pack fetch <册>`。

## 一轮的顺序

```
先量 → 分档 → 剔掉不属于本页的 → 出页（人点）→ 入库 → 钉版本 → 重跑核
```

### 1 先量

待审里 L01／L03／L04／L05／R03 占多少；`lib_missing` 先看 `detail`：

| detail／现象 | 意思 | 做法 |
|---|---|---|
| `all_zero:字` | 本书与借库都没有该字刻例 | **真补样本**：快审页（第 2–3 步）；是 2c 出口 |
| `own_zero_borrow_has` | 本书没有、借库有（后汉书、三国志大头） | 先查**执行机 glyph.db 读到的借库是否完整**（版本旧、读不到），不当缺样本补；真要补走 `glyph-db backfill` |
| 同字已补过刻例仍待审 | 多半开关或读库问题 | 查开关（如 `consensus_as_unsure`）和库读取，**不再补** |
| `lib_unrecognized` | 库认不出 | 看是缺样本还是形近误读；形近的转 2d |
| C01 stage_missing | 产物缺步 | 见下「重标待审」 |

### 2 分档（只靠文本证据，不判字）

从各册待审明细（round-check 的 cells.tsv：`pending_reason`、`ref`＝整理本字、`top`＝机器首选、`detail`）取 `lib_missing`，按整理本字归并：

| 档 | 条件 | 处理 |
|---|---|---|
| A | 同一整理本字 ≥3 格，机器首选始终同一字，无 near_form | 出页，高置信，排最前 |
| B | ≥2 格，无 near_form | 出页 |
| C | 单格或带 near_form | 单格字另批；近形的先查形近字组，不上本页 |

自有样本分档补库（`scan`）：先补 =0、<4 的字头，每字头约 3 个代表格；<8 的次之。

**归卡的键用图像证据，不用整理本字**（12-18 康熙字典第4册）：未放行格本来就是整理本与图对不上，按整理本字归卡，一卡里 3 张图常不是同一个字。改按 3f OCR 首位（概率 ≥0.8）归卡、库里该首位字例数 <3 才收，卡头写首位字、整理本字写进注记；出页前拼联系表看纯度。做法与全流程（出页、发 Artifact、读回、落事件、推库）见 [审阅页 Artifact 全流程](../../knowledge/4-迭代/特殊情况/审阅页Artifact-出页发布读回落库全流程.md)。

**不上快审页的格**：形近组字头；日曰己已巳等混用字（按文意，归 3a，**不判字形**）；印章遮挡格；小注 a／b 半格（红率 40%）；整理本字与机器首选是形近真字（浙／折、舂／春、熏／重、住／任）的先挂形近字组。

### 3 出页（人点）

页型一律 `guji review-pages build <页型>`，不手写 HTML：

| 页型 | 用在 |
|---|---|
| `char_card`（`--per-card 3`） | 按字出卡，lib_missing 新字，一字一卡看 3 格、其余跟随，有「本页其余都对」批量键 |
| `char_grid` | 快审（默认全对只点错）、库首选预填的核对页（无参校格用 `templates/lib-confirm-page/`） |
| `lib_audit` | 刻例标错改字或撤库的簇审 |
| `ref_check` | 参校对照 |

- 顺序：快审 char_grid → 高置信 → 低置信 char_card → 难认字（整列图＋上下文＋整理本句）。每页 ≤15 格或 15 分钟。
- **裁图只用 cell_shrink 字框**（`guji review-pages crop --shrink-dir …`），不手写 quad_page 裁（会带邻字栏线，被当切分问题，还踩镜像）；命令在 references。
- **点没点≠审过**：形近格被默认 OK 入库放错过字；没点的格不算审过，形近格逐格对图。
- 第一次进库的字点页是人的事，每批新册**集中出一次**；AI 预判（level=ai）只用于入库前缩小人审范围，不当文意放行证据。
- 发布带 `capabilities {"db":{}}`；已发过的同一链接原地重发；发给用户前自己实点一格读回，页顶红条「没连上后台存档」不发。
- 自动速审页：切分验收过线（Wilson 下界 ≥0.95）才自动出页发布，见 [速审页自动发布](../../knowledge/2-自动化流程/速审页自动发布.md)（`scripts/review_gate.py`）。

### 4 读回、入库、钉版本

1. 读回：db 集合 `review`，`c_<格号>` 的 `v`（`unclear`／`seg`／`pick:<字>`）；`pick==整理本字` 的字交回库；`pick` 不同＝整理本疑错，转改字流程；`unclear` 的格留待审；`seg` 回 2b。
2. 人裁事件**必须带锚**（`u` 或框）：入库前 `GUJI_PRODUCTS_DIR` 指向出页那一版产物（`guji pipeline products pack fetch <册> --label <包>`）；只带格号的 confirm 重切后判 `unanchored`，一条不采信。
3. 入库与发布，顺序一步不跳（命令见 references）：`db pull` → `push --dry-run` 只增不删 → `push --with-glyph` → `glyph-db snapshot --pin N` → `snapshot-upload`（先 dry-run 再 `--execute`）→ `pin-verify` → 册 yaml 钉新 `g` → 下一轮从 `glyph_match` 起跑。**upload 之前不要 GET blob 地址**（含 pin-verify、curl 探路；404 会被缓存 4 小时，传完 verify 仍报缺）。
4. 写完事件**整跑一次 `guji db sync -w .`**，等推完（看 `push.rev_to`）再交单；只 `--only feedback/events/…` 不推字形库改标签，执行机拉到旧标签（白跑过一次）。

### 5 新书零刻例：冷启动

`templates/glyph-coldstart/`：整册跑出的「对位一致」格自动扩库——选格（`select_cells.py`，排形近／异体表）→ 盲读闸（`gate.py`→读图→`compare.py`：**≥100 格、确认错 ≤1%** 才入库）→ `admit.py`（先 `--dry`）→ 发布 → 升 `glyph_pin` 头尾整跑。库里缺的字（刻例 0–3）风险最高：SGW g3 首张 30 格 7 个不符，全是形近对，cov 0.99 的也错——**cov 不能当裁决依据**，缺字批先做形近对聚类页再按页裁入。自动入库闸默认**不开**。

### 6 重标待审（lib_missing／stage_missing）

云端自取执行条件，不等执行机：`guji db pull -w <书仓克隆>`（带 glyph.db）→ `guji pipeline products pack fetch <册> -w .`（★main 包）→ `GUJI_ACTOR=… guji land <册> -w . --text-id <书ID> --no-pull --no-publish --apply`。D1 过载整批回滚，重跑幂等。重标后抽 C01、seg_defect 各约 10 格看图核（seg_defect 校准只信人核）。

### 7 单边倒字对（库覆盖缺口）

待审里「参校全是 A、库首位全是 B」的字对，多是 A 被 B 吞掉、自有例为 0。多册合并找 ≥20 格且一边倒的对，先对照库自有例数；每对拼 48 格联系图逐张看，**补参校字一侧**（补错边没用）；每字 ≤24 格按册轮转入库，钉新 pin、重跑、重扫。字形看不出区别的（苟茍、横橫）、参校用字与刻形不同的（于於）不补；日曰己已巳走文意。

## 什么要问用户

- **码位真归一／暂归一（一律问）**，攒成一张卡；新放行规则、新阈值；新增混用字组；不可恢复的批量永久删除。
- 推库闸报「作废 N 格人裁」：先查来源和 consumed 账，旧账重放就补账不强推；真要作废人裁才要用户点头，带 `--approve-voids`。
- 入库、推库、撤库、升钉、出快审页都是流程内的事，直接做、做完报一行；一次让用户点的页每批 ≤15 分钟。

## 坑

- 人裁一律按**册＋u**绑，不按格号；无框旧人裁重切后「自己比自己」，带 u 的人裁与现格图不符会被拦。
- 撤库、改库事件要记 consumed 账（`feedback/consumed/…`），否则后续 `db sync` 重放；缺产物包撤库事件**静默不落**——写事件前先 `pack fetch`，同步后核账本 evictions 行数。
- 借库刻例带进别书写法；跨书共用走组库（借法 `{from: glyphlib-<组>-vN}`，不写 pin、不写 `scope: human`），**不用 `glyph-db set-edition` 补**。
- `db pull --no-rebuild` 后推库会把旧 glyph.db 覆盖中心库（字形库缩水事故）；推前看 `glyph_exported` 与四表 delete，改标签带出等量 exemplars delete＋evictions insert 正常，其余 delete 停下查；没有全量字形库的机器绝不推字形。
- 数刻例要连 `instances` 表，且不算借来的。
- 键漂只报不拦，判据只挑候选，要看原页图定；判错标不用字体模板名次。
- 冷启动字形卡种子（`source=cold_start_char_card`）不算文意人裁。
- 同字生僻码位（Ext-B 以后）近平分：口径定了写进 `config/codepoints.yaml`，不整体降权。
- 外来墨 nb／ncc／loo 三个机检分都富集不出真外来墨，不当撤库依据。

## 脚本与页

`guji glyph-db ncc-check／ai-audit／keep-human／selfcheck／backfill／snapshot／snapshot-upload／pin-verify`；`tools/开书/字形快速入库_自动.py`（manager）；`templates/glyph-coldstart/`；`templates/lib-confirm-page/`；skill `glyphdb-audit`（库体检）。

## 经验页

[字形库维护与刻例](../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)、[实战经验-2c](../../knowledge/2-自动化流程/特殊情况/实战经验-2c-字形库.md)、[lib_missing 新字快审](../../knowledge/4-迭代/特殊情况/lib_missing新字快审-按字出char_card页.md)、[库外反证](../../knowledge/2-自动化流程/特殊情况/库外反证-整册上能救的格很少先对人裁和异体码位.md)、[常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md) 2c 节。
