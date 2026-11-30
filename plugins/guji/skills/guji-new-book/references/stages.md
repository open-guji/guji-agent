# 分小步做法（1a–1f）

每步写：做什么、怎么核、什么时候停。命令只列名字，参数用 `-h` 或 `guji_command_lookup` 查。标「写」的动作先看 [shared/授权.md](../../shared/授权.md)。规格在 manager `doc/1-新书启动/README.md`，教程在 `wiki/新书启动/`。

先行册选 2–3 册：一册正文最典型，一册特殊页型最多，可选一册另一种体裁。一册攒的字形太少。

## 1a 元数据

文档：`wiki/新书启动/元数据.md`。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 开书单：书、版本、资源、先行册、`src_w`（文淵閣整套 1600，其他缺省 3840） | 写进 `开书进度.yaml` 头部（1b 开仓后） | 版本、整理本有歧义：一张决定卡，带推荐 |
| book-index 查 Work、Book（题名异体都搜），缺的建、重的并；写 | 仓里的 schema 校验通过；Book 只挂一个最新原图资源 | 版本选择有歧义 |

## 1b 开仓

文档：`wiki/新书启动/开仓.md`。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 建仓：`guji-workspace` 组织下一书一仓，仓根即工作区，`workspace.yaml` 的 `id` 用书 ID；云会话用 ai-team `process/repo_create.py` | `add_repo` 后有写权限 | 仓还没建或没权限 |
| 仓根：`README.md`、`.gitignore`、`开书进度.yaml`（授权记进 `approvals:`） | 新会话只看 README 能接着干 | — |
| 书仓代码：`guji start code release` 出 `k1` | 版本号 `k<N>` 记进册配置；书仓提交 `.central.json` | 要改 cv 共用代码 |
| 任务库登记：manager `jobs/spec.py` 的 `WS_REPOS`，或每张单带 `--ws-repo` | `job submit --dry-run` 里仓地址正确 | 改 manager 要走它的 PR |
| 进中心库：`guji db init`（先 `--dry-run`）→ `db push`；写 | `db status`：behind 0、unpushed 空 | 库里已有同名工作区 |

## 1c 原图与书影

文档：`wiki/新书启动/原图与书影.md`、`wiki/原图登记与取图.md`。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 原图以 Wikimedia Commons 为根；对开页 `guji start source spreads`；`source commons`（或 `ia`、`register`）先 `--dry-run` 再登记；写 | 页数对得上；拆页核对图逐张看过；**拆页表 h<2000 或 w<1500 的窄条行逐张看过**（版框检测失败会丢真实整叶）；折痕不明显的页单列 | Commons 上没有文件、需要上传 |
| 国内书影 `source cos-tier`：先 `--out` 看体积，再 `--upload`；写 | `source cos-check` 通过（小注密的书 IoU 偏低时看摆位分，按书配 `cos_iou_min`） | 书影对外发布属于单独要问的事 |
| R2 原图指针 `source/by-ws/<工作区id>/<册>.json` 用**工作区 id** 写 | `guji start source pull` 能取到图 | — |

不必一次登记全书：先行册加其后约 10 册，铺开时逐批补。登记完记下扫描的特点（水印、灰度、缺页）。同一资源已经传过 COS 的册，用 `cos-tier --adopt` 补账。云端直连 Commons 常 429：走 GitHub Actions 下载。

## 1d 整理本与页钉位

文档：`wiki/新书启动/整理本与页钉位.md`、`冷启动快审流程.md`（页钉位规则实例）。整理本和原图同时找。

| 做什么 | 怎么核 | 停下 |
|---|---|---|
| 优先逐列整理本（一行一列、带半叶头、小注分左右）；`guji start corpus init`；附书（同册另一部书）按书范围截掉 | 卷数、叶数、每列字数和版式对得上 | 找不到逐列本；多个候选 |
| **逐列格位表 `layout_slots` 必配**（不配小注格被判成大字格，汉书约 1/4 列对位退回） | 对位退回列降到 <0.1% | — |
| 页钉位：先手工对 3–4 个开认出「页 ↔ 整理本半叶」规则，再脚本全书核对；缺页写进册配置，不顺移页号；目录页等整理本没文字的页另造参照或不钉 | 一一对应、不多不少；每卷首尾页锚定看过 | — |
| 语料底库版本与 cv 对齐再钉（cv 0.7.114↔b34，0.9.x↔b35）；已有总号追加用 `corpus pin --global-ver`，不要 `init` | `corpus verify` 干净 | 底库版本不对 |
| 做完 `db push`；写 | `db status` | — |

## 1e 版式与参数

文档：`wiki/新书启动/版式与参数.md`、`开书体检.md`、`借库写法.md`、`书级开关与跑批分支.md`；`doc/参考/册配置.md`。

1. **取图试跑**：`guji start source pull`；`guji pipeline <管线> <册> --pages dev_set --to cell_shrink --no-pack`；`guji pipeline product overlay` 看叠图。试跑设沙箱 `GUJI_PRODUCTS_DIR` 和 `GUJI_AUTO_BACKFILL=0`，不带 `--text-id`（带了会自动收尾：写库、发站）。
2. **判版式**：和已有套书一样就沿用，只改书的标识（列线落在字缝、版框包住全文才算一样）；同册多部书、表页多的书用配置组（`groups:`），逐册 `book show --effective` 前后零差才推库。无界行、双栏、字号不一：现有套书跑不了，是 cv 需求，写清哪里不行，停下问用户。
3. **量版式**：列数、每列字数、真实格距按本书实测写，**不抄别的书的数**。
4. **页型普查**：正文、目录、职名、表、书衣、印章页、空白页；`guji start pagekinds` 对账；表页 `page_kinds.table`，半文半表 `table_cols`，短列页（目录、职名表）`roster`（按正文跑会报「弹性 DP 无解」）；每个新页型出叠图给用户看（只告知）。
5. **墨层与二值**：默认二值化（`ink: {}`），`guji pipeline binarize` 出体检。
6. **选 cv 版本、书级代码**：新书钉最新正式版；**非史記不钉 0.7.x**。从别的书拷来的书级代码里书专有的锚（卷题写法等）改成本书的，`code release` 出新 `k`。
7. **借库**：本书库为主；借库只借人裁刻例（`scope: human`），钉快照号，只作备选；借库设置要推进中心库。
8. **开书体检单**：参校本错率、页型占比、套书、借库、码位策略、预计起步率、建议目标人审率。**停下，用户定目标。**
9. 书级开关缺省关，且证明不开时产物逐字节相同。交任务库前确认跑批分支认得册配置里的全部键，旧版本会静默忽略。

过关：`guji pipeline seg check` 没有整页、整列成片错；页钉位无不一致。叠图坐标约定见 [shared/看图.md](../../shared/看图.md)。

## 1f 先行册试跑与冷启动

文档：`wiki/新书启动/先行册试跑与冷启动.md`、`冷启动快审入库.md`、`wiki/自动化流程/字形快速入库.md`（四种快审页的唯一准绳）、`wiki/快审分流.md`、`wiki/新书启动/终审判读与开关建议.md`。

1. **借库首跑**：`guji pipeline cache warm`，跑到 `seed_admit`。放行率很低（约 20% 以下）时不要原样重跑，回头查借库、页钉位、切分。首跑单不写 `--base`／`--from`，加 `--no-base-check`；看产物 `_manifest.jsonl` 的**最后一行**。
2. **出快审页**：先分流（`guji pipeline triage`），再按层出页（`guji pipeline review-pages`）。发布页面前问用户。
3. **四种页从上到下**：快速审阅单 → 高置信 → 低置信 → 难认字。第一层整批标红超过 2% 或单页超过 5% 就停，先**按页聚合错标**（集中在少数页的是切分或页型问题，回 1e 或 2b）。
4. **收结果**：审了多少收多少；人点过的才记成人裁。
5. **进字形库**（写）：`events route` 先 `--dry-run`，`unbound` 和 `errors` 应为 0。`db push` 缺省**不推**字形库账本（`--with-glyph` 才推），`db sync` 缺省会推。**route 之后不要跑 `glyph-db rebuild --no-replay`。**
6. **快照与钉号**：`glyph-db selfcheck` → `snapshot` → `snapshot-upload`（加 `--execute` 才真传）→ `pin-verify`，册配置写 `glyph_pin`。
7. **重跑**：从 `glyph_match` 起带 `--force`。库变了只标漂移，不会自己重跑。
8. **第二轮**：只出还没放行的格。不对的多半是切分问题，先回 1e 修，再出页。
9. **改过切分后重绑人裁**：人裁按 u 重绑，不按格号；落空的人裁要解释清楚，超过开书授权上限（每册 ≤20 条）就停。
10. **开关建议**：`guji pipeline pending-stats --ws <中心库工作区 id> --text <书 ID> --out <目录>` 出诊断信号，`guji start suggest --cells <目录>/cells.tsv --out <目录>` 出建议；用户点头才用 `--apply <册 yaml> --suggestions <文件> --accept <号>` 写，`sample` 类先抽样看图。
11. **核第一步出口**，发一条汇报（放行率表、每页型叠图、人审用时），不用等回复就进 guji-pipeline。

**第一次进库的字必须人裁**（用户 11-03 定）；先行册每册约 1–2 小时。

