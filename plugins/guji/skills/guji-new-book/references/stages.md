# 分小步做法

按 manager 小步号（1a–1f、2a–2d、3a–3d）分节；每步写：做什么、怎么核、什么时候停。命令只列名字，参数用 `-h` 或 `guji_command_lookup` 查。标「写」的动作先看 SKILL.md 第 3 节。

先行册选 2–3 册：一册正文最典型，一册特殊页型最多，可选一册另一种体裁。一册攒的字形太少。

## 1a 元数据

文档：`wiki/新书启动/元数据.md`。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| book-index 查 Work、Book（题名异体都搜），缺的建、重的并；整理开书单（书、版本、资源、先行册、`src_w`）；写 | 仓里的 schema 校验通过（`check_schema.py`、`check_v2.py`）；Book 只挂一个最新原图资源 | 版本选择有歧义；有多个版本或整理本候选时出一张决定卡 |

先行册选 2–3 册：一册正文最典型，一册特殊页型最多，可选一册另一种体裁。一册攒的字形太少。

## 1b 开仓

文档：`wiki/新书启动/开仓.md`。原图登记在工作区下，所以开仓排在 1c 之前。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 工作区：仓根即工作区；`workspace.yaml` 的 `id` 用 book ID；`guji start new` 一次出齐 `.gitignore`（含 `_packs/ reports/ perf/`）、README、`开书进度.yaml`、经验文件（没有该命令就手建，不照上一本手抄）；`db init` 要先有最小 `books/<册>.yaml` | 新会话只看 README 能接着干 | 仓还没建或没权限（云会话建仓用 ai-team `process/repo_create.py`） |
| 书仓代码：需要改切分时在 `code/` 里改，`guji start code check`、`release` | 版本号 `k<N>` 记进册配置 | 要改 cv 共用代码 |
| 进中心库：`guji db init`（先 `--dry-run`）→ `db push`；写 | `db status`：behind 0、unpushed 空 | 库里已有同名工作区 |
| 任务库登记：要上执行机时，书 ID → 仓登记在 manager `jobs/spec.py` 的 `WS_REPOS`，或每张单写 `ws_repo` | `job submit` 的 `--dry-run` 里仓地址正确 | 改 manager 要走它的 PR |

不必一次登记全书：先行册加其后约 10 册，铺开时逐批补。

## 1c 原图与书影

文档：`wiki/新书启动/原图与书影.md`、`wiki/原图登记与取图.md`。原图和 1d 的整理本同时找。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 原图：以 Wikimedia Commons 为根；对开页 `guji start source spreads`；`source commons`（或 `ia`、`register`）先 `--dry-run` 再登记；写 | 页数对得上；拆页核对图逐张看过；折痕不明显的页单列；窄条页（h<2000 或 w<1500）逐张看过 | Commons 上没有文件、需要上传 |
| 国内书影：`source cos-tier`，先 `--out` 看体积，再 `--upload`；写 | `source cos-check` 通过 | 书影对外发布属于单独要问的事 |

原图登记完记下扫描的特点（水印、灰度、缺页）。同一资源已经传过 COS 的册，用 `cos-tier --adopt` 补账，不重传。

## 1d 整理本与页钉位

文档：`wiki/新书启动/整理本与页钉位.md`。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 整理本：优先逐列整理本（一行一列、带半叶头、小注分左右）；`guji start corpus init／build` | 卷数、叶数、每列字数和版式对得上 | 找不到逐列本；多个候选 |
| 页钉位：先手工对 3–4 个开认出「页 ↔ 整理本半叶」规则，再脚本全书核对，不多不少（`scripts/make_page_pins.py`）；查半叶分界、缺卷名栏、缺页，缺页写进册配置，不顺移页号；目录页等整理本没文字的页型，要么另造参照，要么不钉；钉完看每卷首尾页的锚定 | 页钉位无不一致；`corpus verify` 干净；语料钉号与 cv 版本对齐（`corpus pin`） | 做完 `db push` 前（写） |

## 1e 版式与参数

文档：`wiki/新书启动/版式与参数.md`、`开书体检.md`、`借库写法.md`、`书级开关与跑批分支.md`（同在 `wiki/新书启动/`）；`doc/参考/册配置.md`。

1. **取图试跑**（manager 记在 1f，量版式要用，1f 复用同一套命令）：`guji start source pull`；`guji pipeline <管线> <册> --pages dev_set --to cell_shrink --no-pack`；`guji pipeline product overlay` 看叠图。管线名按沿用的套书定（`wiki/自动化流程/跑CV管线.md`）。试跑设沙箱 `GUJI_PRODUCTS_DIR` 和 `GUJI_AUTO_BACKFILL=0`，不带 `--text-id`（带了会自动收尾：写库、发站）。
2. **判版式**：和已有套书一样就沿用，只改书的标识。
   - 列线落在字缝、版框包住全文，才算一样。
   - 无界行、双栏、字号不一：现有套书跑不了，是 cv 需求。写清哪里不行报 CV 线（cv 需求），同时先做别的册。
3. **量版式**：列数、每列字数、真实格距等按本书实测写，**不抄别的书的数**。字少的页自动估的格距容易偏小，先量再写。
3a. **四周单边框的书必须在书层声明 `cell_shrink.inner_frame_cut: false`**（params 下）。缺省开时，列首字的上横、列尾字的下横跟框线整页对齐，会被当内框线抹掉：「二」读成「一」且高分自动放，「尚」「家」「篆」少了上部被送审（2026-12-07 北行日錄实测，全册 54 格翻转全在列首，cv 各版本都这样，cv 不加通用护栏）。核法：`guji book show <册> -w <工作区> --effective | grep inner_frame_cut`；已开过的书从 `cell_shrink` 起重跑。
4. **页型普查**：正文、目录、职名、表、书衣、印章页、空白页；`guji start pagekinds` 对账。每个新页型出叠图给用户看（只告知）。印章、空白、版框细线一律记空。
5. **墨层与二值**：默认二值化（书配置 `ink: {}`），`guji pipeline binarize` 出体检，看可疑区。
6. **参照与页钉位**：已在 1d 做完。这里只核对册配置里打开了页钉位（`align_ref.page_pins`），页型与钉位对得上。
7. **字形库**：本书库为主。借库只借人裁刻例（`scope: human` 或 `human+auto`），钉快照号，只作备选。空库冷启动先借整库作候选。借库设置要推进中心库，否则 `db pull` 会冲掉。
8. **开书体检单**：参校本错率、页型占比、套书、借库、码位策略、预计起步率、建议目标人审率。建议目标人审率缺省 0.3%，随 G1 体检卡确认，不单独停。
9. 书级开关缺省关，且证明不开时产物逐字节相同。交任务库前确认跑批分支认得册配置里的全部键，旧版本会静默忽略。

过关：每个新页型有叠图给用户看过（只告知）；`guji start pagekinds` 无漏；用户定了目标人审率。整页、整列成片的切分错在叠图里能看出来就先修，`seg check` 作为第一步出口在 1f 末尾核。

## 1f 先行册试跑与冷启动

文档：`wiki/新书启动/先行册试跑与冷启动.md`；`wiki/自动化流程/字形快速入库.md`（四种快审页的唯一准绳）、`wiki/新书启动/冷启动快审入库.md`、`wiki/快审分流.md`、`wiki/新书启动/终审判读与开关建议.md`；入库、快照钉号细节在 `wiki/自动化流程/少见字入库与OCR候选.md`。

1. **借库首跑**：`guji pipeline cache warm`，跑到 `char_decide`。放行率很低（约 20% 以下）时不要原样重跑，回头查借库、页钉位、切分。
2. **出快审页**：先分流（`guji pipeline triage`），再按层出页（`guji review-pages`：`layer`、`char sheet`、`cold-items`、`cold-pages`、`hard-items`）。页面出好直接发布给用户，不先问（人要做的事合成一次发，见 people）。
3. **四种快审页从上到下**：快速审阅单 → 高置信 → 低置信 → 难认字。各页的选字和验收线照文档。快速审阅单整批标红超过 2% 或单页超过 5% 就停，查选字条件。
4. **收结果**：审了多少收多少。写成事件后 `guji events lint`。人点过的才记成人裁；机器判断不能写成用户裁。
5. **进字形库**（写）：裁定事件推上库不会自动进库。`events route` 先 `--dry-run`，`unbound` 和 `errors` 应为 0；之后按文档同步。`db push` 缺省**不推**字形库账本，要推得加 `--with-glyph`（推前备份本机 `glyph_store` 和 `glyph.db`）；`db sync` 缺省会导出并推账本，还把待落库的人裁落进字形库（`--no-glyph` 不碰）。**route 之后不要跑 `glyph-db rebuild --no-replay`。**
6. **快照与钉号**：`guji pipeline glyph-db selfcheck`（清边告警就先修归一）→ `snapshot` → `snapshot-upload`（加 `--execute` 才真传）→ `pin-verify`，册配置写 `glyph_pin`。
7. **重跑**：从 `glyph_match` 起带 `--force`。库变了只标漂移，不会自己重跑。
8. **第二轮**：只出还没放行的格。不对的多半是切分问题，先回 1e 修，再出页。快审后改过切分，人裁按 u 重绑，不按格号（见 [pitfalls](pitfalls.md#改切分)）。
9. **开关建议**：`guji feedback pending-stats --ws <中心库工作区 id> --text <书 ID> --out <目录>` 出诊断信号，`guji start suggest --cells <目录>/cells.tsv --out <目录>` 出建议。建议不会自己写；用户点头才用 `--apply <册 yaml> --suggestions <文件> --accept <号>` 写，`sample` 类先抽样看图。
**脚本化工具（templates/，SGW 全上古文验证；自己跑不到的流程先看这里，别重造）：**
- **字形库冷启动一条龙**（选格→排除表→盲读闸（核「标签字与图是否一致」才准入库，不是二选一放行，也不判混用字组文意）→入库→snapshot→upload→verify，含「upload 前不要 GET、CDN 负缓存 4 小时」的坑；缺字批必须先形近聚类）：[templates/glyph-coldstart](../../../templates/glyph-coldstart/README.md)
- **粗上框条 hint / 偏列页自动 vline_overrides**（整页错相、列线偏，书层自己修，不等 CV）：[templates/border-hints](../../../templates/border-hints/README.md)
- **出口自判**（读整册包算放行率、正文率、原因码分桶、col_exact，对出口线并指出下一步修哪一桶）：[templates/exit-check](../../../templates/exit-check/README.md)
- **G1 体检页**（exit.json → 自包含 HTML，作 Artifact 发用户）：[templates/g1-health](../../../templates/g1-health/README.md)

10. **核第一步出口**（SKILL.md 第 1 节），发一条汇报（放行率表、每页型叠图、人审用时），不用等回复就铺开进 2a。

## 2a–2d 铺开与 3a–3d 出 v0.1

文档：`wiki/自动化流程/迭代流程.md`（现行主文）、`wiki/新书启动/新书首次走任务库.md`、`wiki/自动化流程/收轮检查单.md`、`wiki/文意与知识/出v0.1.md`、`doc/3-文意与知识/出v0.1与导入book-text.md`。每一轮（2a）怎么走用 `guji-iterate` skill；第三步用 `guji-step3-text`。

- **每批约 10 册**，套用先行册的配置、书级代码、字形库。
- **前一小步没稳不进后一小步**：2b 切分 → 2c 少见字入库 → 2d 形近字（不用 AI）。**2026-12-30 起 2e 出 v0.1 已取消并整体迁至 3d**：2d 出口只做判停闸与本地暂存，不写 `book-text`、不发待审上网；等 3a–3c 全部做完再在 3d 一次落 `book-text` v0.1 并交 4a 发剩余待审上网。
- **交任务库**：单子前 `guji pipeline job precheck`，核每册实际生效的版本钉；`job submit` 先 `--dry-run`。任务跑完不会通知，要自己查。本机在跑的册不要同时交单。
- **每轮只统一重跑一次**：修复攒齐、钉版本、交单、取包比对、`seg gate` 和 `seg premain`（`round-check`）过了才标 main；写。
- **放行字变了的格看原图**；人裁丢失必须解释清楚。
- **中心库一书一两个会话推**。分线并行时由总览会话统一推库和交重跑。

**2d 出口判停 → 3a–3c → 3d 出 v0.1**：

1. **2d 出口判停**：判停三问与收口单自核，跑 `guji text launch prepare <册> -w <工作区> --label <2d★main> --gate-only`（有「算法再处理」或 2c 新字未清零时退出码 2；不写 `book-text`、不开待审）。
2. **导出本地暂存**：`guji text stage-export <册> -w <工作区> --label <2d★main>`（落 `reports/<册>/_staging/`）。
3. **3a 文意判字 → 仅重跑 `char_decide` → 刷暂存**：用 `near-wenyi scan --from-pack` / `prep --staging --pre-launch` 或 `wenyi-batch prep --staging --pre-launch` 完成文意判字并推库；仅重跑 CV 末步 `char_decide`（CPU，切分与 `u` 不动）升后 3a ★main；重跑 `guji text stage-export` 刷新暂存并用 `near-wenyi readback --staging` 核对。
4. **3b 标点与 3c 专名**：直接在刷新后的 `_staging` 目录产出 `<章>.punct.json` 与 `<章>.entity.json`，过 `guji text punct/entity check`。
5. **3d 出 v0.1**：`guji text launch prepare <册> -w <工作区> --label <后3a★main> --book-text <检出> --title <章题> --staging <暂存目录>`（默认要求 3b+3c 齐备，确需跳过加 `--skip-punct-entity`）。它复核判停闸、校核标点专名、一次改这个 book-text 检出（先确认干净、在 `dev` 上）并跑本地检查。不推东西；`--promote "<理由>"` 会把包标 main。
6. 推 book-text（新书首次走 `dev`，按该仓规矩）；写。
7. **（4a）首发剩余待审上网（G2）**：按 `prepare` 结尾打印的步骤，`guji feedback land <册> -w <工作区> --text-id <书ID> …` 先看计划，`--apply` 才写（只把 3a 判完仍剩的待审格上网并挂 `ai_notes`；缺省发站，`--no-publish` 不发）。新书第一次先问用户。
8. 核：`guji pipeline close-check <册> --tier rough`、`guji feedback live-check`。上了网站再核页面能打开、书影能翻。
