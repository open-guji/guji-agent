---
name: guji-near-group-flow
description: 添加、优化形近字组的统一流程，所有书都照它走：字组怎么定义和登记、整行选字页怎么出和读回、用什么算法和脚本训练、按对按模型怎么定门槛、模型放哪怎么发布、书里怎么调用、怎么接监测、某本书待审里形近字的专项诊断。用户说"添加形近字组""优化形近字组""新增字组""加字对""调形近字门槛""重训形近字模型""给某本书加字组""分析待审形近字""哪些形近字要重训""门槛曲线怎么调"时用。
---

# 形近字组统一流程（添加、优化都照这里走）

> 用户 12-29 定：以后所有书的形近字组都按这一套处理。书线可以往里加自己的字组、调自己的参数，但步骤、脚本、文件位置都用这里的，不另起一套。
>
> 本页只写**顺序、用什么、产出放哪、改哪里、谁拍板**。规矩的来龙去脉在总文件夹 [形近字组](../../knowledge/形近字组/README.md)（先读[总览](../../knowledge/形近字组/总览.md)），字段和参数以 cv、manager、guji-scada 仓的文档为准，这里只链接。和旧的速通页（[fast-track](../guji-step2d-near-groups/references/fast-track.md)，12-07 的簇页和 `family_flow` 做法）冲突的地方，以本页为准。

## 〇、这次是哪种活

| 要做的 | 从哪节开始 |
|---|---|
| **添加**：新字对、新字组，或给已有组加一个字 | 一 → 十，全走 |
| **优化**：已有组加样本、重训模型 | 四 → 十 |
| **只调门槛**，不重训 | 六（运行时那一层）→ 九 → 十 |
| 改两个字的关系（同字↔不同字）、拆组、并组 | 一、三，然后看要不要重训 |
| 一本书要加自己的字组或参数 | 先读第十一节 |

## 一、定义：这对字是什么关系

- **定义全局只有一份，所有书共用。**两个字是同字还是不同字，真源是 hanzi 仓 `config/dicts/variants.pairkind.tsv`，cv 的登记表由它生成。书只能决定有没有模型、门槛多少、有没有特例，**不能自己定义关系**。
- 分三类（详见[总览](../../knowledge/形近字组/总览.md)第二节）：
  - **异义**：换字句意变（通假、古今字也算）。按图从严，没把握的交文意。永不归一。
  - **异形（异体）**：同一个字的不同写法。按书上刻的形录，按图可放宽。
  - **混用**：图上分不开，只按文意，AI 不看图。**新增混用组要用户拍板**。
- **关系按「对」定，不按「组」定**：一组里可以既有异义对又有异体对。
- 同字还是不同字，Claude 自己查教育部《異體字字典》、汉典、字统网判，不逐对问用户（用户 12-28）。标准见[总览](../../knowledge/形近字组/总览.md)第七节。
- 同字只说明不改句意，**不等于要归一**。真归一、暂归一一律问用户。
- 三字以上的同字连通块（如 関闗關𮤚）在登记表顶层派生字段 `families` 里，只给选字页和训练用；注册组成员（cv `groups/registry.py`、`registry.json`）改了会改判法、让书过期，要和梳理线程一起动。
- 查一对字在一本书里现在怎么判：`guji policy near <书> <两字>`。

## 二、找：下一批做哪些组

1. 看 SCADA「形近字逐组推进」，或跑 guji-scada `scripts/near_report.py`（按组、按书出各步表和门槛曲线）：哪组待审多、放错多、卡在哪一步。
2. 拉待审单逐格归类、按组归并排序。脚本在本仓 `plugins/guji/scripts/near_pick/`（用法见其 README）：`pull.py` 拉开着的待审单和裁定 → `classify.py --cache <目录>` 逐格归类（现行包取自 guji-scada `build_near_steps.py --cache`）→ `rank.py --done <以前的逐格结果> --covered <已覆盖组>` 按组归并，另出「没登记字对排序」。
   - 字对怎么取：首选≠整理本时取「首选＋整理本」；首选＝整理本时取前三候选里第一个登记了的对。
   - 扣掉已上过页、已写入、已关单、正在训的格。
   - 按剩余待审格数从多到少排，同字异写和不同的字分开排。
3. **不出页的**：切分坏（回 2b）、缺刻例（回 2c）、私用码（建对照表）、没整理本、靠文意的（混用字、刺剌这类）。
4. 不在登记表里的字对按第三节先登记；`near_group_table.py --check`（需导出 `GUJI_DATA_TOKEN_READ`）会报「分类器里有、登记表没有」的对。

## 三、登记：新字对、改关系（梳理线程的现行步骤）

1. hanzi 仓 `config/dicts/variants.pairkind.tsv` 加行（V 同字／C 不同字，写谁定、哪天、为什么）；判成不同字的，`config/variants/never_group.json` 也记一条。
2. 抄进 cv 同名文件（保留 cv 第一行表头）。只在分类器里出现的对，另加 cv `config/near_groups/shape_pairs.json`。异义对要走文意放行的，再加进 manager `feedback/majority.py` 的 `GROUPS`（`p:<两字>`）。
3. cv 仓依次跑：`python scripts/build_near_groups_v2.py`、`python scripts/check_near_conflicts.py --write`、`python -m open_guji_cv.groups.catalog`、`python -c "from open_guji_cv.core import corpus_files as c; c.build_registry()"`；`pytest tests/groups tests/clustering`。新 V 行把两个语义类连起来时 `tests/groups/test_pair_kind_unionfind.py` 会红：查证确是同一个字，就加进 `same_word` 并写出处。
4. cv `CHANGELOG` 写一条，注明要配新底库；推 dev。发版由梳理线程排。
5. 本仓跑 `python3 plugins/guji/scripts/near_group_table.py --write`，更新[字组与模型总表](../../knowledge/形近字组/字组与模型总表.md)。

登记表一变，各书会过期，SCADA 前后两份也不再可比（第九节）。

## 四、标注：整行选字页

形近字组的训练样本**只用用户在整行选字页上点过的格**。

**出页**（脚本在 `plugins/guji/scripts/near_pick/`，`--tag` 是这一页的代号）：

1. `collect.py --tag <页> --from-rank`（或 `--from-pairs 没登记字对排序.tsv --min 5`）取各组的格和已有人裁 → `crop.py` 裁字图 → `embed.py` 算嵌入（文渊阁用 `glyph_sim_wyg`；康熙等非文渊阁书**必须显式传 `--model`**，如 `glyph_sim_base_v1`，和训练用同一个模型）。未上线或暂停的卷（如康熙 05 册），`collect.py` 暂不覆盖远程外本地包，需直接从 `products/<卷>/char_decide/` + `<卷>.cord.json`（注意：`cell_shrink` 的 `bbox_page` 在康熙 03/05 存在水平镜像，用 `.cord.json` 坐标最稳）取格。
2. `rows.py`：每组按整理本字分行，按数量用 KMeans 拆成 1 到 4 行，每行挑最可疑的 10 张；`--all` 把格全部摆出（新字对），`--revisit <上一页> --groups …` 把上一页没展示的格全部摆出、预选用户上次定的写法（补看）。
3. `cands.py` 给每行配候选：本组字、登记表 `families`、同族写法，字形加码位，按像不像排，不列兼容汉字；异义对、新字对就是两个字本身。（非文渊阁书同样传 `--model`。）
4. `mkpage.py --title …` 生成 HTML 和 `行到格对照.tsv`。字体用全字庫正宋體子集（`--sung` 指 `/usr/share/fonts/truetype/cns11643`，Ubuntu 可 `sudo apt-get install -y fonts-cns11643-sung`），缺字退回 Jigmo（用户不要日式字形）。**用 `review_host.py` 发布到 Open-Guji R2 时必须加 `--inline-images`**（否则 `s/*.jpg` 无法加载）。
5. 发布页面（**硬性规则：严禁把本地独立 HTML（`localStorage` + 手动导出 JSON）直接交给用户标注**——没有后台自动存档，沙盒预览还会静默拦截下载，极易丢失标注）：
   - **默认 / 首选：Open-Guji 原生 R2（`data.open-guji.com`，`scripts/review_host.py`）**：`review_host.py publish page_<页>/index.html --slug <slug> --coll <coll>`（单文件上传，`mkpage.py` 必须加 `--inline-images`；自动注入 DB 垫片并做真库写/读/删自测，**看到 `SELF_TEST_OK` 后才能把链接发给用户**）。
   - **备用：Claude Artifacts**：仅在带 DB 能力时使用，`declare_capabilities` 声明页面库，owner 读写。集合：`group`（id 是组号，`done`、`rows` 快照）与 `r`（id 如 `p6_0_1`，`to` 是写法或「混着」，`x` 是点出不对的第几张，从 0 起；**只有改过的行才有文档**）。

**少让用户点（2026-12-31 起默认，`auto.py`，用法见 near_pick README）**：

- 出页前 `auto.py prior`：用标注库（以前各页、各书点过的格）＋标准字体渲染给每格预标写法和把握；`rows.py --prior` 按预标分行、预选＝预标，每行只摆把握最低的 3 张＋簇代表；全是一种写法且有把握的组只摆一行 6 张让用户认。
- 每个写法**至少要用户认一次**（一行）：整理本和标准字体会一起偏向通行写法（鼓鼔皷 实验里自洽却错 16%），不问人放不得。
- 读回后 `auto.py propagate`：用看过的格训，传给没展示的格（异形 p≥0.98、异义 p≥0.995 才给）；留一自检出错的组不自动给；每组抽 10%（2–6 格）下一页 `rows.py --audit` 抽检，抽出错整组撤回。再 `auto.py bank-add` 把看过的格进标注库。
- 自动给的是**给字草案**，不当训练样本（不回灌标注库），落字照梳理线程的批次规矩；异义对按图给字仍以第六节按对门槛为准。

**读回**（用户说点完以后）：

1. Claude Artifacts 用 `db_list` 把集合 `r` 存成文件（as_file）；Open-Guji R2 用 `review_host.py pull --coll <coll> --out-dir ./res --jsonl dump.jsonl`。
2. `readback.py --tag <页> --dump <文件> --out <目录>` 合成 `点选存档.json` 和 `逐格结果.tsv`，每格分：看过／点出不对／没展示／混着或没选。试训：`train.py --result <逐格结果.tsv …>`（按册留出，默认 `C=8.0` 对齐 `pair_clf.LR_C`，统一 0 错快筛，只出草案）。
3. 产物放本地工作区 `reports/near_pick_<日期>/` 或项目文件夹 `形近字/整行选字-<日期>/`；给训练用的刻例随草案放 ai-team `domain/CV/形近字/<批>/`。

**样本规矩**：

- 用户没点「这组看完了」也按看完算（用户 12-29）。
- 进训练的只有「看过」的格，和「点出不对」后用户改过字的格。**没展示的格不能直接当样本**（同行没展示的约错 4%）；要给字走 `auto.py propagate`（过门槛、过自检、抽检）。
- 异体对**不用字形库的人裁标签**，那些常按通行字标、不跟刻形；只用用户点选。
- 用户定的写法和整理本不同的组（如 寃𡨚、繋繫、徴徵），不能照整理本放。

## 五、训练：算法固定，不再换

- **算法**：冻结的字形相似度嵌入＋每对一个逻辑回归。12-29 比过 20 种（SVM、近邻、树、换嵌入、DINOv2、微调 CNN……）都不更好，见[算法对比](https://claude.ai/artifact/DnuJf3yZ1hn2yhvS5rQJdW)。微调 CNN 不上线。
- **借还是自己训、各模型准不准**：先读[模型关系与借训判据](../../knowledge/形近字组/模型关系与借训判据.md)。同底座借权重；不同底座异义借标签和先验、每形标 2 格；异体不借模型，每个写法要人认一行。
- **模型绑着相似度模型**：文渊阁系列用 `glyph_sim_wyg`，全唐文、脉经各是一套，其余书用通用底座。不同套之间只能借做法和人裁标签，不能借权重。
- **命令**（cv 仓）：

```bash
python scripts/build_pair_clf.py --labels 刻例.json --emb 嵌入.npz --out <输出>/pair_clf.json \
  --per-pair-thresholds config/near_groups/v2.json --th-config 门槛设置.json --prev <现行>/pair_clf.json
```

  - `刻例.json`：`{"甲乙": {"<格 id>": "<刻的字>", …}}`，只收独立证据（用户点选、人裁、聚类后人定名）；**本分类器自己定的字不能收回来当刻例**。
  - `嵌入.npz`：`ids`、`E`，和书配置 `sim_model` 同一个模型。
  - 折按册分；`--prev` 比新旧档位，退档的对会列出来。
  - **微笔画附加特征（`extra="bar6"`）**：如康熙 `夶𡘋` 依赖 6 维底横特征；`pair_thresholds.rethreshold()` 已支持 `extra_emb`（未传时保留原条目不覆盖），但 `build_pair_clf.py` 命令行暂未透传 `--extra-emb`，重训含 `bar6` 的书级模型时需注意保留该对条目。
  - 规格见 cv `scripts/build_pair_clf.py` 文件头和 `doc/design/形近字组-按对分类器.md`。

## 六、门槛：每组、每个模型各用自己的

**原则**（用户 12-29）：异义按图尽量保准，没把握的交文意；异形可以放宽，不要求 0 错；每个字组、每个模型的门槛按标注定。

门槛有两层，规格全在 cv [`doc/3-识字/形近字对给字门槛.md`](https://github.com/open-guji/open-guji-cv/blob/dev/doc/3-识字/形近字对给字门槛.md)（代码 `open_guji_cv/groups/pair_thresholds.py`）：

| 层 | 写在哪 | 改了要做什么 |
|---|---|---|
| **建模时** | 门槛设置 json，`--th-config` 传入；按 缺省 → 种类（`kinds`）→ 字组（`groups`）→ 字对（`pairs`）逐层覆盖；字对层另收 `p_min`（钉死）、`off`（停用）。算出的门槛记在模型里各对的 `p_min` 和 `th` | 重建模型、发布（第八节） |
| **运行时** | 配置 `glyph_match.stages.pair.p_min`，如 `{大太: 0.995, 傳𫝊: "off"}`。写在系列组配置里（文渊阁写 `wenyuange`），书层按对深合并，写 `null` 撤掉组层的覆盖 | 发组的新版；写了的书识别会过期 |

- 缺省定法：异义＝折外最有把握的错＋`margin_diff`，概率不低于 `floor_diff`；异形＝错率不超过 `rate_same` 的最长前缀末格＋`margin_same`，留出错率超过 `stop_same` 的对停用；每形刻例少于 `min_per_form` 不给字。
- 只改门槛不升档：档 2 的对降了门槛也不终判。
- 调门槛前，先看 SCADA 按把握分档的计数或 `near_report.py` 的门槛曲线，知道放多少、错多少再改。
- 门槛设置 json 和它建出的组共用模型放在一起：文渊阁是 cv 仓 `models/pair_clf_wyg/th_config.json`（梳理线程 12-29 定），随模型一起提交、一起发布；书层不放建模用的门槛设置，书要改门槛用运行时的 `stages.pair.p_min`，并尽量写在组层。
- 文渊阁共用模型按新定法重建：等数据线程把第四页 109 组试训完，连同前几批草案（大太 遠還 明眀 嵗歳𡻕 鼓鼔皷 遷還 十千 束東 閣閭 高髙 考孝 將将 等）一次重建、一次发布，发布前先告诉数据线程。
- **要问用户**：改缺省参数，或给异义对钉一个比定法算出的更低的门槛。按定法算出来的门槛、给对停用，不用问。

## 七、验证：上线前必须过

1. **按册留出**（门槛在训练折里定，在留出册上量）：异义对给字 0 错；异形对留出错率不超过 `stop_same`。
2. **decide-bench**：用书层原样配置，带与不带新模型各跑一次，无新增放错（做法见[fast-track](../guji-step2d-near-groups/references/fast-track.md)第 9 段）。
3. 首轮放行每波抽 30 格看原图（≥1 倍），0 错。
4. 草案和数字放 ai-team `domain/CV/形近字/<批>/README.md`。

## 八、模型放哪、怎么发布、书里怎么调用

| 级 | 模型放哪 | 书里怎么用上 |
|---|---|---|
| **系列共用**（文渊阁） | 系列组中心库目录的一整套；组配置顶层 `shared_models: <N>` 指向它 | 书只写 `groups.config: wenyuange@N`，按对分类器、小模型、门槛覆盖就都带上 |
| **单本书** | 书的数据目录 `config/groups/pair_clf.json` | 书配置 `glyph_match.stages.pair: {model: config/groups/pair_clf.json, final: false}`；过了放错 0 的回放再改 `final: true` |
| cv 仓 `models/pair_clf_wyg/` | 文渊阁共用模型的源文件和门槛设置 `th_config.json`，改完随 `publish-models` 发成组的共用模型 | 不直接点名，经系列组带上 |

- **发布系列共用模型**：`guji config-group publish-models`，会把组升一版（如 `wenyuange@29` → `@30`），各书跟着重算。**发布前先告诉数据线程，一批只发一次**。改了 cv 代码还要发 cv 新版，组配置跟着升。
- 模型文件的找法：先本书的，再 `shared_models` 点名的那套，再系列组副本，最后 cv 仓；找到哪个整个用哪个，不合并。**书里留着一份旧文件会把系列的整个挡住。**
- 同系列一样的配置只写在系列组，不逐书抄（用户 12-28）；不逐书写 `book_prompt.json`、`stages.pair`、`groups.model`。书层列表用 `{"+": [...], "-": [...]}` 加减。
- 缺件不报错、只是不跑。开跑前、出 v0.1 前跑本仓 `plugins/guji/scripts/near_groups_readiness.py` 和 `near_group_book_audit.py`，全 ✓ 才算接上。
- 结果写进中心库 `text_decision`；人裁大于 AI。

## 九、用到书上、接上监测

1. **重算**：正在做的书先算；已出 v0.1 的只标过期，等下一轮（用户 12-28）。由书线排。
2. **已在待审的格**：不回头重跑，按[待审格补判](../../knowledge/形近字组/待审格补判.md)写事件、关单，每批有批次号，可按批撤回（`ruling_void --kind confirm --batch <批>`）。
3. 异义对按图没给字的，交 3a 文意判（门槛见[总览](../../knowledge/形近字组/总览.md)第五节）。
4. **监测**（guji-scada，说明全文在该仓 `docs/形近字逐组监测.md`；按模型那部分在 PR 30 分支 `near-steps-models`，合并前以分支为准。看法在[看板与监测](../../knowledge/形近字组/看板与监测.md)）：
   - 位置：口径 `guji_scada/near_steps.py`，造数 `scripts/build_near_steps.py`，数据 `guji_scada/near_steps.json`，看板「形近字逐组推进」（含「按图模型」表）。工作流 Near Steps Snapshot 每周一 04:20 PST 跑，手动触发：`gh api -X POST repos/open-guji-core/guji-scada/actions/workflows/near-steps.yml/dispatches -f ref=main`。
   - 查询：`python scripts/near_report.py --group <组号或字> [--book <书>] [--models] [--curve] [--below] [--json]`。
   - 粒度：每书×每小组×四步（字形首选、按图分类、自动放行、AI 识别）；另有每书×每组×方法×模型版本一行，带 11 档把握的门槛曲线，可读出任意门槛下的放行率和准确率。
   - 登记表从 cv 现行版自动读，不用另登；新书有书文和产物库 main 指针就自动纳入，暂停统计的书写进 `build_near_steps.py` 的 `EXCLUDE`。
   - **登记表一变，先触发一次出底数，再让各书重算，重算完再触发一次比**；登记表前后不同的两份不比较也不报警。
   - 换模型或门槛：看按模型表里新版本那行（按对分类器产物还没记版本，模型栏写「3a/字对」，看同一行前后变化）；调门槛前先跑 `--models --curve`。改了按图方法的证据键，要改 `method_entry` 并把 `CACHE_VER` 加一。
   - 口径：准确率＝放行格里对的比例（只在能核的格里算）；放行率＝放行格／进入格。报警 `NEAR-MODEL-BELOW`：模型在现行门槛下准确率低于按类目标。
   - 没定的：基准线（按图、AI 99%，自动放行 99.9%，满 30 格才评）和按类目标（异义 99.5%、异体 98.5%）用户都还没确认；AI 识别没按路分。

## 十、每加或优化一组，要改哪些地方

| 动作 | 改哪里 | 要不要问用户 |
|---|---|---|
| 定两个字的关系 | hanzi `variants.pairkind.tsv`（不同字另记 `never_group.json`）→ cv 同名文件 | 不用；混用字、真归一、暂归一要问 |
| 新字对进登记表 | cv `config/near_groups/shape_pairs.json` → 第三节那串脚本 → cv CHANGELOG | 不用 |
| 混用字 | cv `config/near_groups/wenyi.json`，`handling.json` 走文意 | **要** |
| 异义对授权文意放行 | manager `feedback/majority.py` 的 `GROUPS` | 不用 |
| 训练样本 | 项目文件夹 `形近字/整行选字-<日期>/`；刻例随草案进 ai-team `domain/CV/形近字/<批>/` | 用户点页即是标注 |
| 门槛（建模时） | 组共用模型旁的 `th_config.json`（文渊阁：cv `models/pair_clf_wyg/th_config.json`） | 改缺省参数要问 |
| 门槛（运行时） | 系列组配置 `glyph_match.stages.pair.p_min`；书特有的才写书层 | 降异义对门槛要问 |
| 系列共用模型 | `guji config-group publish-models`，组升版 | 发布前告诉数据线程 |
| 单本书模型 | 书数据目录 `config/groups/pair_clf.json`＋书配置 `stages.pair` | 不用 |
| 总表 | 本仓 `near_group_table.py --write`（不手改） | 不用 |
| 监测 | 登记表改了先触发一次 Near Steps Snapshot 出底数，书重算完再触发一次；暂停统计的书写 `build_near_steps.py` 的 `EXCLUDE` | 不用 |
| 用户定了新口径 | [形近字组总览](../../knowledge/形近字组/总览.md)加一行，同时改[总览](../../knowledge/形近字组/总览.md)和本页 | — |
| 本书特别设置 | [各书特例](../../knowledge/形近字组/各书特例.md)一行，来龙去脉写书仓 `经验/` | — |
| 新脚本、新页面 | [材料总目录](../../knowledge/形近字组/材料总目录.md)登记一行 | — |

## 十一、各书怎么接

- 新字对、新关系**一律进全局登记表**（第三节），不在书里另立。
- 书可以做的：训自己的模型（同一套相似度模型下）、写本书的门槛覆盖、登记本书特例。
- 同系列的书一样的东西，写进系列组，不要每本书各写一份。
- 书线按本页走，做完在[各书特例](../../knowledge/形近字组/各书特例.md)和监测里看得到即可。

## 十二、谁拍板

- **不用问**：查字典定同字不同字、登记新字对、用户点过的页当标注、按定法算门槛、验证通过后发布、按批写待审格事件。做完报结果。
- **要问**：新增混用组、真归一或暂归一、改门槛缺省参数或压低异义对门槛、改已出版文本前报受影响格数、v1.0 和冻结。

## 某本书的待审里形近字占大头时

先做诊断（定义与配置漂移、门槛曲线、缺标注、多字组串扰、旧人裁回滚），出 P1 候标清单，步骤见 [references/pending-audit.md](references/pending-audit.md)。
