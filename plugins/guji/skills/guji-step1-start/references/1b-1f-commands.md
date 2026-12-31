# 1b–1f 命令与核法速查

本页配合 [SKILL.md](../SKILL.md)。命令只列名字与已知参数，**其余参数现查 `-h`**。凡标「写」的动作先看 SKILL 的授权段。带 `<册>` 的命令一般要 `-w <工作区>`，不靠环境变量猜工作区。有些命令缺省指向殿本（`96mid1ogzk`），别的书必须显式给：`pending-stats` 的 `--ws`／`--text`、`pipeline job submit` 的 `--book-id`、`feedback swap` 的 `--text-id`。

## 1b 开仓

| 做什么 | 命令／做法 | 核 |
|---|---|---|
| 建书仓（云会话建不了组织仓） | 用户手建空仓，或 ai-team `process/repo_create.py`；克隆后 `guji start new <书id> --title …`（`guji start new -h` 确认存在；没有就照[书仓目录规范](../../../knowledge/1-新书启动/书仓目录规范.md)手建，别照上一本手抄，`.gitignore` 要含 `_packs/ reports/ perf/`） | 新会话只看 README 能接着干 |
| 放行规则 | 把 `../../guji-step1-start/references/settings-allow.json` 合并进书仓 `.claude/settings.json`（去重、不删原条目），推 main | — |
| 目录模式 | 先定（[text_layout](../../../knowledge/1-新书启动/目录模式text_layout-册卷怎么分.md)） | — |
| 进中心库（写） | 先写最小 `books/<册>.yaml`（`db init` 与 `source pull` 都要）；`guji db pull` → `guji db init --dry-run` → `db init` → `db push` | `guji db status`：behind 0、unpushed 空 |
| 任务库登记 | 书 ID → 仓登记在 manager `jobs/spec.py` 的 `WS_REPOS`，或每张单写 `ws_repo`／`--ws-repo` | `job submit --dry-run` 仓地址对 |

`db init` 后字形库真源没有 `meta.book_edition`：在数据目录 `output/glyph_store/meta.jsonl` 写一行 `{"key": "book_edition", "value": "<书id>"}`，再 `guji glyph-db rebuild -w . --store <该目录>`；不要用 `glyph-db set-edition --apply`。`db push` 缺省不推字形库账本，要推加 `--with-glyph`（先 `--dry-run`）。`db pull --force` 会拿中心库的 `workspace.yaml` 盖本地，改了先 push。

## 1c 原图与书影

| 做什么 | 命令 | 核 |
|---|---|---|
| 对开页拆页 | `guji start source spreads` | 拆页核对图逐张看；窄条页（h<2000 或 w<1500）单看，别丢真整叶 |
| 登记原图（写） | `guji start source commons`（或 `ia`、`register`），先 `--dry-run` 再登记 | 页数对得上 |
| 国内书影（写） | `source cos-tier`：先 `--out` 看体积，再 `--upload`；同资源已传过用 `--adopt` 补账 | `source cos-check` 过 |

Commons 在云端必 429：首选在**自己书仓**加一次性 GitHub Actions 取图（sha1 对 imageinfo，artifact 传回）；在别人仓里加会被拦，先问。R2 原图指针用**工作区 id** 写，不用别名。

## 1d 整理本与页钉位

`guji start corpus init／build` → 手工对 3–4 开认出「页↔半叶」规则 → 脚本钉全书（`scripts/make_page_pins.py`）→ `guji start page-edges` 全量扫 → `corpus verify`。参校本是 OCR 稿的先清书眉版心。不配逐列格位表，小注格会被当大字格，约 1/4 列对位退回。缺页写册配置，不顺移页号。语料总号追加用 `corpus pin --global-ver`，别 `init`。

## 1e 版式与参数

1. 取图试跑（沙箱、不带 `--text-id`，带了会自动写库发站）：设沙箱 `GUJI_PRODUCTS_DIR` 与 `GUJI_AUTO_BACKFILL=0`；`guji start source pull`；`guji pipeline <管线> <册> --pages dev_set --to cell_shrink --no-pack`；`guji pipeline product overlay` 看叠图。
2. 版式沿用判据：列线落字缝、版框包住全文才算一样；无界行、双栏、字号不一＝cv 需求，报 CV 线。
3. 量版式：列数、每列字数、格距按本书实测写。序文大字页要在册 yaml 写 `expected_cols_pages`（`border_detect`、`column_geometry` 等各处）与 `chars_per_line_pages`（cv v0.9.8 起）。短列页（目录、职名）声明 `roster`。
4. **四周单边框的书必须写 `cell_shrink.inner_frame_cut: false`**（params 下）；核：`guji book show <册> -w <工作区> --effective | grep inner_frame_cut`；已跑过的从 `cell_shrink` 重跑。
5. 页型普查 `guji start pagekinds`；二值 `guji pipeline binarize` 看体检。
6. 借库：只借人裁刻例（`scope: human` 或 `human+auto`），钉快照号，借库设置要推进中心库；补缺字用 `human+auto`。
7. 书级开关缺省关，关时产物逐字节相同；交单前确认跑批分支认得全部键（[书级开关与跑批分支](../../../knowledge/1-新书启动/特殊情况/书级开关与跑批分支.md)）。

## 1f 先行册试跑与冷启动

1. `guji pipeline cache warm`，首跑单**不写 `--base`／`--from`，加 `--no-base-check`**，一路跑到 `char_decide`（只到 `cell_shrink` 不重算 `align_ref`）。放行 ≤约 20% 不要原样重跑，查借库、页钉位、切分。
2. 分流 `guji pipeline triage`，再 `guji review-pages`（`layer`、`char sheet`、`cold-items`、`cold-pages`、`hard-items`）。**别 `char sheet` 全出**：每字头约 3 个代表格，缺省 `--per-char 3`；多册先行册按字去重合出一份，或只做一册。四层页从上到下：快速审阅单→高置信→低置信→难认字（[速审页自动发布](../../../knowledge/2-自动化流程/速审页自动发布.md)）。整批标红 >2% 或单页 >5% 就停，查选字条件。
3. 收结果写事件，`guji events lint`；`events route` 先 `--dry-run`，`unbound`、`errors` 为 0；route 后**不要** `glyph-db rebuild --no-replay`。
4. `guji pipeline glyph-db selfcheck` → `snapshot` → `snapshot-upload`（加 `--execute` 才真传）→ `pin-verify`，册配置写 `glyph_pin`。
5. 从 `glyph_match` 起 `--force` 重跑；第二轮只出没放行的格；快审后改切分按 u 重绑人裁。
6. 出口自判：`templates/exit-check`（`exit_check.py --out exit.json`，`--special` 单列特殊页型）；col_exact 无金标册走 [col_check](../../../knowledge/1-新书启动/切分验收抽查页col_check-用法.md) 与[无金标口径](../../../knowledge/1-新书启动/新书切分验收口径-无金标册.md)；`templates/g1-health` 出体检页。冷启动一条龙见 `templates/glyph-coldstart`；`page-edges` 要并列报扫描页数／总页数。
7. 开关建议：`guji feedback pending-stats --ws <工作区id> --text <书ID> --out <目录>` → `guji start suggest --cells <目录>/cells.tsv --out <目录>`；建议不自动写，点头后才 `--apply … --accept <号>`。
