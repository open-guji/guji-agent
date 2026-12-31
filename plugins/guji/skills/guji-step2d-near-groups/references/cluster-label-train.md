# 聚类 → 标注 → 训练分类器：整套流程

适用：**刻形能分**的一组字（同义两形都有，或不同义但看图有规律），样本不够或现有判法有错，要用本书人标把它训成能放行的分类器。首例全唐文 寇𡨥（12-03，2,103 格留出 0 错）、隷隸𨽾（12-06）。要读文意才能定的（日曰、己已巳）不走本流程，归 3a。

命令有两层：书仓脚本 `family_flow.py`（[templates/shape-family](../../../templates/shape-family/README.md)，十二个阶段）和 manager 包装 `guji family`（[形近字族命令](https://github.com/open-guji/guji-manager/blob/dev/doc/2-自动化流程/形近字族命令.md)，四个子命令，带状态检查和退出码）。**`guji family`（manager #1983）只是训练／登记流水，不改组表**：族的成员、类型要先由 CV3 在 cv `shape_pairs.json` 等输入表里加好（`send.py CV3` 提）。**优先用 `guji family`**；它没包的阶段（`ingest`、`emit`、`--remix`）直接调 `family_flow.py`。

## 零、准备：写 spec

`<书仓>/families/<族>.yaml`，照 [li.example.yaml](../../../templates/shape-family/li.example.yaml)。`guji family` 要求的必填项（缺一项 exit 2）：

| 键 | 写什么 |
|---|---|
| `name`、`chars` | 族名、族内字。族内字两两必须在 cv `near_groups/v2.json` 里且不是文意组；新成员先加 cv `shape_pairs.json` |
| `outsiders` | 「他」类样本怎么取：库 same＋整理本一致的非本族字（陪衬字，如 隶 逮 肄 康），要带来源册号 |
| `fold: volume_mod_5` | 留出按册号 %5 分折 |
| `p_min` | 放行把握下限（0.98） |
| `sim_model`＋`norm_stroke` | 必须与 cv 当前 `glyph_match.sim_model` 一致，否则 exit 2 |
| 可选 | `abstain`（样本 <`min_train` 的字当弃权类）、`min_train`（缺省 8）、`cand_score`（候选门槛，隷组 0.93）、`merge`、`doubt`、`pair_clf_context` |

## 一、找数据（自动）

`guji family cluster <书> <族>` 依次跑 `gold → scan → crops → cluster`：

- **gold**：只取人裁事件（`level=human`；后写盖先写），用 `u` 解析成现行格号。AI 单路、分类器自己的输出（`via: pair:…`）不收。
- **scan**：全书产物里挖「现判或前 3 候选含本族字、分数 ≥ `cand_score`」的无金标格。候选门槛要设，隷组 0.9 以下九成是别的字（雜報藏）。新首跑册的未放行格是新样本的主要来源。
- 没有无金标候选时 `cluster` 打印「无需聚类」、exit 0，在 `family_state.json` 写 `no_cluster: true`，之后 `train`／`register` 直接放行，不要求出页。
- 各册产物的 `sim_model` 不一致时 exit 2（嵌入不同，不能混训）；先统一到 cv 当前 `glyph_match.sim_model` 再跑。
- **样本不够怎么办**：跨书看同一对（字形库 human 刻例＋历次基准标签）；`guji pipeline groups replay`（人裁表×产物）、`guji pipeline promote mine`（从人裁挖形近对）；等新册出包再扫。

## 二、聚类定名页（人点一页，≤15 分钟）

规矩（Sheldon 11-24 起）：**先聚类，一类问一次是哪个字**，不逐格问。

- `cluster`：无金标候选按嵌入 kmeans（k≈n/12），每类列全部格（超 48 取近类心＋最离群 8 格），预选＝最近金标类心的字；选项＝本族字＋「混杂（要拆）」＋「都不是本族字」＋「看不清」。
- 出页：`guji family name-page <书> <族>`（内部是 `guji review-pages build pair_whitelist --items items.json --per-page 3`，页型 ≥1.3.3，模板 `group_decide.tpl.html`）。
- 页上**个别混进别字的格点一下变红＝剔除**（12-06），不要因几个杂格把整类标成混杂。
- 发布后 `declare_capabilities {db:{},user:{}}` 才存得上；改了点击逻辑先用 playwright 本地点一下。
- 给用户的页走 Book 排队，每批 ≤15 分钟；在消息里写清格数、类数和预计时间。
- **重新聚类后必须重新出页再发**：`guji family` 用 `cluster_id`／`page_cluster_id` 卡住（不一致 exit 3）。12-06 曾把旧页当新页发，用户全点了「都不是」。

**网站入口：按簇批量判（定稿 ai-team `domain/GM/GM2/family-votes定稿-2026-12-06.md`，GM2 实现，排在寇𡨥试跑后；以定稿为准）**
- `guji family cluster` 出 `clusters.json`：顶层 `cluster_id`（同 `family_state.json`）、`book`、`family`、`clusters:[{key,label,options,n,cells:[{book,key,u,img}]}]`；`cells` 只放页上展示的格（每簇 ≤48），其余格不写事件；没有 `u` 的格不上页。
- 网站票 `kind=cluster_vote`，键 `cl:<书>:<族>:<cluster_id>:<簇>:<voter>`，`payload={choice, excluded:["册#u",…]}`；`choice` 须是该簇 `options` 之一；`cluster_id` 对不上＝旧簇票作废（exit 3）。
- 落事件（**命令还没实现**，`guji family` 现在只有 cluster｜name-page｜train｜register；下面是定稿口径）：`guji family votes <书> <族> --from-inbox [--dry-run]`（校验→dry-run→写→读回）。只认会员票和用户本人号；事件 `level=human`、`channel=web_vote`、`by` 写原 voter、`source=web_cluster_vote`，批名 `H-web-<书>-<族>-<日期>`，`why` 记 cluster_id、簇名、voter。同一 voter 取最后一票；已落库后改票不自动撤事件，只列「需人裁作废」清单。读 web_inbox 复用 GM4 的 `--from-inbox` 读函数。
- 上线后聚类定名优先走网站；artifact 页只作过渡。

**页要小（用户 12-07 反馈，史記 陰隂／關闗 试跑）**：不要一次几十上百簇、每簇全展示。点前几页即训练；其余未标格重聚成**每组约 8 个大簇、每簇只展 12 格（8 近类心＋4 离群）**，整簇按所见定名。第 1 轮预选＝产物现判，点页OK只会确认多数字，**少数字簇（史記 陰、關）要第 2 轮不预选、页头写现判分布**才找得到。目标是「每个字几十个不同册、不同字形的样本」，不追求全量。

收票（artifact 页）：`family_flow.py ingest --picks picks.json [--outs out.json]` → `gold_cluster.json`（选了本族字的类）＋`remix.json`（混杂类和点红的格）。混杂类用 `cluster --remix`（小 k 重聚，类名前缀 R）再出一页。

## 三、训练与审标签（自动）

`guji family train <书> <族>`：`gold → crops → outsiders → train → clf → report`。

- 模型：同一个 5a 嵌入上的 K 类（本族正式类）＋「他」类逻辑回归。
- 留出：按册 5 折；给字门槛 max(`p_min`, 留出最高错 +1 对数几率)；「错」只算正式类判成另一正式类，判成「他」算弃权。
- 样本 <`min_train` 的字当弃权类：训练里留着，运行时不给字。不要硬凑一类。
- **审标签**：留出判错且把握高的格进 `audit.tsv`，放大看图——标签错就改标签再训（隷组 058:66:6:18、060:13:5:16 两格疑标错），模型错才动模型。聚类标签与留出预测相反的格先扣着（`hold.json`），不写事件。
- 改特征往往没用（CV3 隷组：嵌入、HOG、嵌入＋HOG 一样），**瓶颈是样本**。

## 四、登记与上线

1. **人裁事件**：`family_flow.py emit --cluster` 写 H- 批事件（`level=human`、`channel=console`、带 `anchor.u`）；对账「标签数 vs 已写事件数」补漏（寇𡨥 曾漏 35 格）。金标当天进 open-guji-dataset。推库前 `db pull`＋`push --dry-run`（无成批删除），推后读回。
2. **pair_clf**：`guji family register <书> <族>` 只把本族的对并进现行 `pair_clf.json`；**任一对退档就拒绝（exit 1）**。只用新金标重建样本会变少、会退档（隷隸 档 2→归文意），先补旧刻例再建。
3. **family_clf**：书配置挂 `family_clf: {path, group, sim}`，先只出证据。
4. **放字**：先 `action=evidence`；decide-bench 放错 0（CV4）后改 `admit`（`admit` 是现役行为，不用另开开关）；或进 `final_pairs`／`pair.final`。书配置开关过了闸直接开，做完报一行（skill「GM2 与 GM4 分工」末段）。
5. **回灌**：已出 v0.1 的册不重跑。分类器给字、与现行字不同、把握过门槛的格：抽 30 格看图 0 错后，按事件改字（level 如实写，不冒充人裁）；没过的出页让人点。下一波册跑包时直接生效。

## 五、每段的验收数

| 段 | 合格线 |
|---|---|
| 聚类页 | 页内类数、预选与 `items.json` 一致；一批 ≤15 分钟 |
| 验证集（标注者本人标时，免再抽查） | 每字按嵌入最远点采样挑 30 格（每册 ≤2）作验证集，其余训练；验证集 p≥p_min 给字 0 错即过；判反的低把握格多为整簇定名时的错标，先弃权不进金标 |
| 训练 | 按册留出给字错 0；正式类每类 ≥`min_train`（档 3 要给字 ≥30） |
| 登记 | 没有退档；`sim_model` 与 cv 一致、各册一致 |
| 上线 | 抽 30 格 ≥1 倍原图看 0 错；回灌后待审数按原因拆开对得上 |

## 六、还缺的（12-06）

- `pair_clf` 本身只认两两对；K 类＋他靠 `family_clf` 方法读（cv #2592）。
- 寇𡨥 正按 `guji family` 跑第二个字组验收（QTW，金标由 CV3 用已有人裁供），跑完的坑并进 [形近字族流程](../../../knowledge/2-自动化流程/形近字族建库训练与聚类定名页.md)。
- 已放行格「回头重判」还没有现成命令（manager 5a 文档第五节）。
- 字族样本跨书合并（同一族在殿本、史記也有）还没有统一做法。

## 七、固定流程：用户本人标注的暂归一字组（Sheldon 12-07 定，下次不再问）
适用：已登记暂归一（codepoints `X: Y`）、刻形能分的字组，例：史記 陰隂、關闗（首例，全程约 2 小时）。
1. 聚类出小页（每组约 8 大簇、每簇展 12 格、第 2 轮不预选）→ 用户点簇 → 读回。
2. 每字挑 30 格（最远点采样、每册 ≤2）作验证集，其余训练；验证集给字 0 错＝验收，不再另抽查。
3. cv 登记表缺字对先开小 PR 补 shape_pairs（投 dev，CI 绿自合）。
4. `guji family register --with-family` → decide-bench（`dyn.py`，史記 01/02/03；带与不带新 pair_clf 各跑一次逐格对比，要求无新增放错）→ `guji db push` 推 pair_clf＋family 文件，读回 0 改动。
5. 删 codepoints 的 `X: Y` 映射、推 config/codepoints.yaml、读回；**文字层改写（book-text 里按刻形改字）仍按「改已出版文本」走事件，先出受影响格数与清单**。
权限卡点：`guji db push` 会被自动权限检查拦，需在决定卡上让用户点一次；用户 12-07 起对这套流程不再逐步确认。

## 八、新进字组批量走聚类定名（全唐文第2批 17 组，GM4 12-08 试通，约 3.5 小时含等页）
脚本在 templates/near-groups/：sample_cands.py（候选压缩）、round3.py（找少数字簇）、mkgold.py（点选→gold_cluster）、evalfam.py（小样本留出）。
1. **候选先压缩**：scan 对常用字（天、日、子、北）出上万格，crops 要几十分钟。每组压到 ≤450 格：待审格全留＋未放行／少数字优先＋其余等距抽样（sample_cands.py）。17 组 crops 3 路并行约 40 分钟。
2. **页要小**：`CL_SIZE=30` 聚类（每组 ≤15 簇）、不预选、页头写现判分布。第1批只出含待审格 ≥2 的簇，一页点完即覆盖大部分待审格。
3. **第2批补少数字，第3批用「最像已标少数字」挑簇**（round3.py）：少数字（夭、晝、柢、柝）靠随机簇找不到，靠已标样本的类心找近邻再聚类。
4. **「都不是本族字」要让用户在注释写真字**：多数是别的常见字（此、書、盡、雖、爾、祇、抵、夫），并入「他」类；整簇都是别字的（迥迴 那簇是 𮞉、圅涌）说明候选收错，不是形近。
5. **小样本够用（用户 12-08）**：每类训练 5／10 格（最远点）、其余全测，8 组留出硬错 0；但 p≥0.98 几乎不给字，放行用 p≥0.9。登记不必凑 30 格。少数字 <20 格的对（柢祗 8）暂不进 pair_clf。
6. **文意优先的对不训练**：天夭、睢雎、汨汩、予子（用户 12-08 按日曰处理）；类𩔖 用户定暂归一。
7. **聚类标签≠现判的格不写事件**（7/1455 格），留给网页单格审；其余整簇标签写 H- 批人裁事件，99% 与现判相同，作用是让未放行的格离开待审。
8. **新组 action 缺省 evidence**：shape_pairs 登记后 pair_clf 只给证据，放字要 decide-bench（云端 4 核跑不动，走 `--job`）。
9. **踩坑**：①裁字块前要 `guji model fetch`（在 cv 目录跑），否则找不到 glyph_sim；②shape_pairs 加对后要跑 `python -m open_guji_cv.groups.catalog` 重生成字组总表，否则 cv-tests 和 manager-suite 都挂；③推 pair_clf 前别用旧副本，库里别人可能改过（StaleBase），先 `db pull --force --only config/groups/pair_clf.json` 再合并；已有的对（并幷、兩雨）不换，因新样本比旧少；④`guji db push` 没有 -j 参数，全唐文写库窗口 :40–:44／:06–:09 内推；⑤artifact 页一次最多约 35 簇 7 页。
⑥缺字块缓存时 `events route` 会静默 added=0，写完人裁事件要核对落库数（CV3 12-08 迥迴𮞉簇）；⑦decide-bench 单若被 corpus 清单挡（册钉的底库版本落后 cv 配置），找书层重钉 `guji corpus pin --vol <册> --global-ver <N>`，不要放宽护栏。
