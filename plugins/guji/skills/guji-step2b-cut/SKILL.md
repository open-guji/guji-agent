---
name: guji-step2b-cut
description: 第二步 2b 切分（含对位、页钉位）的做法：切分硬闸、seg check／gate／premain、钉子与重切、人裁切线与整列抽查页、盲标验收、待审里 seg_defect 怎么核。用户说"切分错""并格""劈字""整列错位""seg check""钉子""重切""切分闸""切分未定""col_exact""环墨""bleed""alt_cols""切分复核""盲标验收""col_check""切分验收""seg pin""recut""切分不回退闸"时用。一轮怎么走用 guji-step2-pipeline；形近字用 guji-step2d-near-groups；入库用 guji-step2c-glyphlib。
---

# 2b 切分（含对位、页钉位）

**这页是可直接照做的手册**：顺序、判断表、阈值、停下来问的条件、常见坑都在本页；钉子坐标细节、无金标验收与 col_check 的完整命令在 [references/seg-commands.md](references/seg-commands.md)。依据与数据：[第二步主流程](../../knowledge/2-自动化流程/主流程.md)、[切分复核钉子与重切](../../knowledge/2-自动化流程/特殊情况/切分复核钉子与重切.md)、[切分快筛](../../knowledge/2-自动化流程/特殊情况/切分快筛.md)。命令参数以 `guji pipeline seg -h` 为准，下面写的是已核过的形态。

**切分最先清**：一动，格号、刻例、人裁锚都要迁；所以 2b 没稳不做 2c、2d。结构类毛病（漏切、并格、拦腰劈）必须在 2b 清；装饰类（邻字残笔、框线进框）不挪框，交发前清格，不动格号。

## 入口检查

- 要核的包是**最终产物**（要标或已标 main 的包）；分析一律用上线那一版的包，否则格号对不上。
- 新书／新册先确认 book id 登记在 manager `review/seg_defect.py` 的 `SELFCHECK_BOOKS`（文渊阁写本册已登记，用史記口径）；seg check stderr 出现「认不出书…按殿本口径跑」就是没登记，CLIP／带框会大量误报。
- 先 `guji source pull` 取原图（`seg check` 无原图拒跑）；环境要有 torch／权重，缺了会报错退出，`--allow-incomplete` 才越过，结论算不完整，**不拿它当过闸依据**。
- 册名：开书、换册 yaml、迁人裁前跑 `guji uid check-vol`（`02` 对 `2` 反复出事）；交单前 `guji pipeline job precheck` 也查册名并存。认册只有 cv `core.volume_alias` 一份实现，别自己猜 02≡2。
- 本机有 `GUJI_WORKSPACE` 指到本书；没设，钉子会写进 cv 仓路径。

## 一轮的顺序

```
先量 → 看图定根因 → 按层修（便宜到贵）→ 重跑读回 → 硬闸 → 不回退闸 → 标 main
```

### 1 先量

1. `guji pipeline seg check <册…> -w <工作区> [--skip 01:39-52] --out <目录>`：几何快筛、漏切、钉子格号核对、版式对格号、待审原因码归类；出 `列清单.tsv`（处置）、`需看图_*.png`、`report.md`、`格几何.tsv`。十册约 6 分钟。`--skip` 只给不归本筛的页（职名页、年表页、卷端网点页、整页御题印）；册配置 `page_kinds` 声明 roster／table／cover 的页自动记「非正文页（不处理）」。报告里「整页型嫌疑」节（同页 ≥3 列结构类）是单列钉治不了的整页问题：先查页型声明、整页版框、列网，再交 CV2。退出码 0＝无格号不符、无需钉子；3＝有，看报告。
2. 报告每类怎么办：

| 类 | 意思 | 怎么办 |
|---|---|---|
| 格号不符 | 钉子没生效或与切分对不上 | 必查 |
| 版式不符 | 实出格数与版式格位表不同 | 多半是整理本把列首列尾字归邻列（框对）；少数真漏切、多切，看图 |
| 需钉子 | 几何上有结构嫌疑（漏切块、夹注半格并格） | 逐列看图，真错按第 3 步分层修 |
| 原因码·看图 | 只有 A 码、列里没有○ | 多是○被认成别的或整理本缺字，框都对；也混有真切错，要看 |
| 已钉·复核 | 钉子列又报结构嫌疑 | 看钉子框要不要收紧 |
| 对位（○） | 圈号对位 | 不归切分，交对位／参校（GM2） |
| 公用清格 | 只有装饰类 | 不逐格修，交发前清格 |

3. 待审里 S01–S04、对位类先看分层：`guji feedback pending-stats …`（用法见 [待审统计](../../knowledge/2-自动化流程/待审统计与benchmark用法.md)）。非正文页（年表、考證）单列，不进正文人审率。

### 2 看图定根因（不看缩略图下结论）

- **坐标右上原点**：`quad_page`、`bbox_page`、`vline_overrides` 的 x 是离页面右缘的距离；叠图用 `W−x`，裁图 `x' = W−x`。**先拿一张正常页验证画法**，再下结论（镜像曾让用户点的 8 页全作废）。优先调 cv 的统一取图函数（`crop_cell_by_key`），不自己拼坐标。
- **复核要 ≥1 倍原图、逐格、带上下邻格**；0.42 倍整列图、缩略图只能定位，不算复核。
- 先对照**现行 main 包**再修：人标的「切分错」按当时产物出，约 3/4 可能现行包已切对。分「已修／真错／只是字错」。
- 看图切格用 `crop_cell_by_key`；`char_decide.alt_cols` 里的列终稿用备选切分，**按格号取框要走 `alt_cut.pick_columns`**（只有产物目录或单个 json 用 `page_alt_cols`），不要把主切和备选并成一张表按号查。

### 3 按层修（由便宜到贵，层越高改得越少）

| 层 | 做什么 |
|---|---|
| 页型声明 | 册 yaml `page_kinds: roster`（短列、目录、职名表）、`cover`（只有藏书印的空白页）、text（碑誌、夹注密页，不按列配参照） |
| 书层配置 | 版框／列线：`border_detect.hline_hints`、`vline_overrides`（假竖线、整页偏相，见 [border-hints](../../templates/border-hints/README.md)，未经云端复测的 override 不进册配置）；`period_prior`／`column_grid` |
| 书级代码 `k` | 书仓 `code/`（如 `patch_clean` 发前清格、`jiazhu_step`）；书专有的锚（卷题写法）要改成本书的 |
| 格位表 | 短列、帝名列、宽高比>1.5 的夹注两字没拆：在格位表 override 写 `cuts`＋`col_h`；只在中心库上做增量改，不从 book-text 全量重生成 |
| 单页单列钉子 | `guji seg pin <册:页:列>`（号是**列内顺序号**，不是 slot 号；seg check 报的是 slot 号） |
| 公用算法（CV2） | 系统性问题报 CV2，不自己改共用代码；个别格不改算法参数 |

钉子要点（命令与坐标换算见 references）：

- 钉前先 `guji seg pin <册:页:列> -w . --out DIR` 出叠框图看方向（有复核写「界线下移」实际应上移的）。
- 手钉 y 是**列内坐标**，复核报页面绝对 y，差约 650–700 且不是常数；先在 1 倍原图量绝对 y，再用同列相邻两格的（列内 y，绝对 y）对分段线性换算。
- 合并前用墨纵向剖面算一字高，合并后格高应≈同列常见格高；差 1.5 倍以上多半合错。
- 整列钉必须带 `geom`（`input.column_basis.geom`），缺 geom 的 cv ≥ v0.10.35 缺省拒切本页；老钉用 `scripts/pins_geom_backfill.py` 补，不写 `manual_nogeom: allow`。
- **改列线（`vline_overrides` 增删）会让列号整体移位，有整列钉的页别改列线。**
- **页钉要么全册逐页钉，要么不钉**；text 页上不能再有半叶钉（v0.7.10 起），另出去掉 text 页钉的 `page_pins_seg.jsonl` 给 `row_segment.page_map_pins`，以后改钉位两份都改。
- 末格真非字（墨团、空白）`--delete`；中间的印章、墨团格框不错，别钉，留待审判非字。噪点格用 `--kind 1=blank`，不能 `--delete` 删到 0 格。

### 4 重跑读回（不读回不算钉好）

1. 钉子指纹不变时重跑会跳过：`guji pipeline … --from row_segment --pages <页> --force --no-pack --wait`；本机产物不是当前 cv 跑的，`--from row_segment` 报上游缺失就改 `--from border_detect --pages <页>`。
2. 读回 `row_segment/pNNNN.json` 每格 `quad_page` 的 y：该列格数没变、界线真动了且对上墨迹间隙、同页人裁仍是 human，才说钉好。
3. 推钉前跑 cv `scripts/seg_pins_check.py`；格数变了 `guji uid advance`，**人裁 lost 必须为 0** 再标 main。
4. 重切后：`guji recut-precheck -w <工作区>`（只读，有 ✗ 退出非 0）；老待审条目 `guji pending remap <册>`（先只列计划，确认后 `--apply`），不手工逐条撤老开新。局部页重切后新旧整页逐列比，逐格中心位移 >8px 的列出对照图。
5. 标 main 前跑 `guji pipeline seg pins-stale <书> -w <工作区> --products <包>`（列窗变＝过期，退出码 3）；列几何变了钉子会漂。

### 5 切分硬闸（出任何人看的页之前；统一口径）

三条**同时**满足，缺一不出待审页、字审页、试读页：

1. 整册 `col_exact ≥ 0.95`（有金标按最终包 cut-2d；无金标册见下表，要 Wilson 下界 ≥0.95）；钉列 `pinned_exact = 100%`。
2. `seg check` 全量跑完，需看图的列都有处置；被标的列不上字审页。
3. ≥1 倍原图逐格带邻格复核，写明倍率与逐格证据。

证据记 `guji pipeline seg hardgate <册> --record …`（写 `seg-hardgate/<册>.json`，`review-pages build` 自动查，不过拒出；2d 出口闸也查，且要求证据里的 `--pack` 就是过闸的那个 ★main 包，换了包要重记）。**换包后不用整册重验**：`guji products diff <册> --a <证据包根> --b <新包根> --pages …`，只复核 `columns.tsv` 里 `cells`／`geom` 有变的列，再按新包记证据并在 `--look-note`／`--zoom-note` 写明沿用哪个旧包的结论（汉书 12-31 实测：换包后每册切分变了的列中位 13 列，全书 3.3%）。**这就是 2b 的验收**：每册都要有，整批用 [第二步第五节](../guji-step2-pipeline/SKILL.md) 的验收脚本核。**不用 `--skip-seg-gate` 凑数**；确要越过必须写理由。闸读空不能算通过（`seg premain`、`align-gate` 开头印「读了什么：N 页」，0 页退出 2）。

**检测函数口径（不随机抽，用扫描器筛可疑列）可从扫描结果直接记证据**（manager 0.8.234 之后的版本）：

```
guji pipeline seg audit <册> -w <工作区> --products <包根> --scanners tail_overrun,unboxed,straddle,cellq --out <目录>
guji pipeline seg hardgate <册> -w <工作区> --from-audit <目录> --pack <包> [--allow 放行.tsv --look-note "看了什么"]
```

要整册扫；P0 命中逐条看图，切坏的钉或改后重扫，无害的列进放行清单。实测量级（12-31）：史記、四库总目每几万格才有 1 条 P0，其中约四成是篆书题页、噪点扉页或污渍，真切坏的是夹注末行字被腰斩、抬头字只框了半个、两字串格这类，两本成书上也有。非正文页的命中直接放行并写明。

**无金标册（新书）怎么得 col_exact**，两条路可并用但不混成一个数：

| 路 | 做法 | 关键数 |
|---|---|---|
| 盲标（AI） | `templates/blind-cut/`：分层随机抽整列→出不叠线 ≥1 倍带 y 尺的列图→盲标→`blind_compare.py` 比对→非 agree 列叠线裁决＋agree 抽查 ≥10%（≥10 列）→`report.py` | 先校准标注员：校准列 ≥30、字数一致率点估计 ≥98% 且 Wilson 下界 ≥0.90，才能当验收依据；不够只用来挑难例 |
| 人点 col_check | `templates/col-check/mk_colcheck.py`→`review-pages build col_check`，每屏 12 列，人点切错的格 | 正文层、夹注层分别估，两层都要过 |

Wilson 下界：约 100 列最多 0 坏、约 150 列最多 2 坏才到 0.95；**不够就如实写下界，不凑数**。夹注列自成一层分别报；抽样要固定种子随机分层。level=ai 的标注不进主金标、不当训练正例。查表与夹注层细则见 [references](references/seg-commands.md) 第九节。

### 6 不回退闸与标 main

标 main **只要不回退**，不要求清零：候选包与现役 main 各跑一次 `seg check`，再 `guji pipeline seg gate <候选目录> --base <main 目录> --ledger <切分根因台账> --book <书>`。

- **挡**（退出码 3，不标 main）只有：回退（候选的结构列在 main 里不是结构列）、新页级错（一页 ≥4 列且过半是结构列，main 那页没这么坏）。
- 格几何没变（格号集合一样、各边挪动 ≤0.05 格高）不算回退，是对位／放行／参校变了。
- main 就有的结构列不挡；未登记的请本书切分线登记根因或钉住。不管挡不挡都出 `切分未定.tsv`，下游先跳过这些列。
- 4a 起手对账：`guji seg reconcile <册> --check <seg check 目录>`（待审切分类 ↔ 列清单，出盲区／放行漏／别的原因压着，依据见[切分问题检测](../../knowledge/2-自动化流程/特殊情况/切分问题检测-盘点与流程优化-2026-12-15.md)）。
- 下游发现切分真错而 seg check 没报：登进根因台账、加进本书尺子（`guji pipeline seg ruler`），下次改判据要报这把尺子上的查全。

## 待审里 seg_defect 怎么核

- **校准只信人核**：脉经 12-12 抽 12 格，AI 读图判「一半误报」，人核 11/12 确有切分错；标签准，不因 AI 看图收紧判据。
- 常见真因：evict_review（库撤例）、并格（扁字误报要看 `wide_pair`）、bleed（邻字笔画跨格）、框偏／条带（环墨只能打旗）。

## 什么要问用户

流程内直接做、做完报一行：钉子、重跑、读回、推钉推库、标 main、重切后 remap。**要问／要报**：

- 切分问题系统性、要改公用算法：报 CV2，不自己改共用代码。
- 要越过切分硬闸（`--skip-seg-gate`）或下界不够仍想出页：不自行越过，报下界与缺口。
- 要新开放行类别、改码位口径（改方案本身）；标注员校准不到线却想把 AI 盲标当验收依据。
- 看图 AI 认为无害、却想放行放行字变化里的改错：先给用户看清单。

## 坑

- **镜像**：x 当左起坐标画（见第 2 步）。
- **缩略图下结论**：脉经册2 低倍判「误报」后出页，人点 28 格 19 格是切坏的。
- 切分金标确认页的出法与坑见 [实战经验-2b](../../knowledge/2-自动化流程/特殊情况/实战经验-2b-切分.md)。
- **环墨比单独当 gate 判据误报极高**（全唐文 12-10：剔线后查全 0.82→0.24）；只打旗，真错再 `guji seg pin`；框用 `cell_shrink.bbox_page` 紧框，不用 `quad_page` 整格。条带阈值用 0.25×正文字高。
- **bleed**：先量墨判能不能平移修（两字笔画相连修不了，交 CV2）；草稿槽号与包里格号不一致的列、卷首印章页别钉。`seed_admit/` 与 `char_decide/` 并存要核页数相加＝整册。

## 脚本入口

`guji pipeline seg check／gate／premain／align-gate／hardgate／pins-stale／pins-lint／ruler`、`guji recut-precheck`；模板：[blind-cut](../../templates/blind-cut/README.md)（盲标）、`templates/col-check/mk_colcheck.py`（[col_check 用法](../../knowledge/1-新书启动/切分验收抽查页col_check-用法.md)）、[border-hints](../../templates/border-hints/README.md)、[exit-check](../../templates/exit-check/README.md)、[page-scan](../../templates/page-scan/README.md)、[pending-triage](../../templates/pending-triage/README.md)、[ring-ink-scan](../../templates/ring-ink-scan/README.md)；`scripts/recut_remap_plan.sh`（重切后老待审与键漂清单，只读，再 `guji pending remap --apply`）；人看的页 `review-pages build` 的 `seg_cause`、`seg_cut`、`col_check`、`cut_check`、`glyph_quality`、`frame_shape`，一律用模板库不手写 HTML。

## 经验页

[切分复核钉子与重切](../../knowledge/2-自动化流程/特殊情况/切分复核钉子与重切.md)、[切分快筛](../../knowledge/2-自动化流程/特殊情况/切分快筛.md)、[实战经验-2b](../../knowledge/2-自动化流程/特殊情况/实战经验-2b-切分.md)、[新书切分验收口径（无金标册）](../../knowledge/1-新书启动/新书切分验收口径-无金标册.md)、[界行追踪](../../knowledge/2-自动化流程/特殊情况/界行追踪vline_track的A-B经验.md)、[常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md) 2b 节。
