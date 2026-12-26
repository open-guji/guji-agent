---
step: 2c, 4a, 4b
applies_to: all
updated: 2026-12-25
source: 康熙字典第4册 12-18 少例字快审（v1 按整理本字归卡被用户退回；v2 按图识别首位归卡，24 页 192 卡 609 格，用户点完 591 格确认、8 格有问题，入字形库 591 例）
---

# 审阅页 Artifact：怎么出、怎么发、怎么读回、读回后怎么用

**什么时候读**：要给用户（或 Book 队列）出一份「点选」页——快审、少例字、形近对、切分抽查——并把点的结果收回来变成事件、字形库刻例、重跑。页型清单与版式规则见 [人标页与审阅页规则](../人标页与审阅页规则.md)；本页只讲 **审阅页发布读回全链路** 与准入门槛。

## 零、准入门槛与标准模式：高准紧凑 `char_grid` 快审 vs 网站待审（2026-12-25 用户定稿，以后同类照此做）

1. **只对「极高预测准确率（≥95%+）」且适合快速扫过的批次出独立审阅页**，并统一采用紧凑型 **`char_grid` 快审页**：
   - **筛选标准（首次入库字范式）**：字形库 `exemplars.jsonl` 中 **0 例** + `glyph_ocr1 ≥ 0.99` + 与现行 `book-text` 一致 + `cut_gate < 0.3` + **出页前人工/AI 逐格拼联系表核图 100% 对版**。
   - **页面形态**：`guji review-pages build char_grid --per-page 48 --font-dir <cv>/fonts`（每一小格 = 1 张 `cell_shrink` 紧框图 + 1 个预填字，零冗余、不占整屏；用户只需点极少数错格，然后点「本页其余都对」一键整页通过）。
   - **托管与读回**：统一用 [`plugins/guji/scripts/review_host.py`](../../../scripts/review_host.py) 发布到自有后台 `https://data.open-guji.com/review/<slug>`（脱离 Claude Artifact，直存私有 R2，发前自动真库写/读/删自测，自动补齐 HTML5 `<!doctype html>`/`viewport` 适配手机端）。读回用 `review_host.py pull --coll <集合名>`，再经 `guji review-pages char ingest --reviewer <人> --batch <批> --level human` 写带框带 `u` 的人裁事件，经用户放行表 `tools/dianjiao/ai_hold/首次字放行.tsv` 入库。
   - **实测对照（康熙字典第 04 册 2026-12-25）**：
     - 反例（`rare-items` 按参校字出 `char_card`，无备选按钮、每字 1–2 格）：20 格仅 **11 确认（55%）**、6 `unknown`、3 `seg`，用户明确反馈「手输太麻烦，不如留网站待审」。
     - 正例（上述高准条件 + 紧凑 `char_grid`，1 页 48 小格 / 45 个 0 例新字）：用户一次扫完 **48/48（100%）零错零改通过**，并拍板「非常的好，以后类似的情况就都这样做」。
2. **低准确率、无备选按钮、每字仅 1–2 格的零散待审格，严禁出独立审阅页**：直接留在**网站待审队列**，利用网站的候选字按钮与整簇点选处理。
3. **细节踩坑（12-25 新增）**：
   - 前端 `Date.toISOString()` 会写入毫秒级 ISO 时间戳（如 `2026-12-25T22:32:19.999Z`），`guji-manager` `land_web.py` 已修（`a42a4f7`，改用 `fromisoformat()`）。
   - `review_pages build` 输出的 fragment HTML 缺 `<!doctype html>` 和 `viewport`，`review_host.py` 已自动补全（`0e34ab4`）。
   - 写 `human` 事件用 `provenance("human", "<账号>", "console"|"web_vote")`，`channel` 合法值仅 `console/web_vote/opinion/script/llm/vision`。
   - 新页面改集合/改筛法时务必换新的 `--coll`（避免旧点击串入新页）；`D.coll` 与 `--coll` 必须一致。

## 一、归卡铁律：卡按「图像证据」归，不按整理本字归

一字一卡（`char_card`）的卡头是「这一卡的字」，卡里 3 个样例格要靠它判「三张图是不是同一个字」。**卡头和归卡的键必须来自图像**：3f 外部单字 OCR 首位（`glyph_ocr` 步产物 `cands[0]`）、字形库匹配首位、或字形向量聚类。**整理本字（`pre`＝参校位）不能当键，只能当注记写进 `kind`。**

原因：进这类页的格，本来就是「整理本字和图对不上」才没放行。按整理本字归卡，一卡里 3 张图经常根本不是一个字，用户没法判（康熙字典第4册 v1：228 字 637 格，用户只点了两页就退回，「三个图形其实都不是一个字，聚类不对」）。

按图识别首位归卡（v2）：

| | v1（整理本字归卡） | v2（OCR 首位归卡） |
|---|---|---|
| 归卡键 | 整理本字 | `glyph_ocr` 首位，概率 ≥0.8 |
| 收入条件 | 库里该字例数 <3 | 库里**该首位字**例数 <3，且 ≥2 格（或 0 例） |
| 用户反馈 | 退回，只点了 2 页 | 全部点完（24 页 192 卡），「正确率高多了、审阅很方便」 |
| 结果 | 点「其他」19 格 | 591 格确认，不对 8 格（切分 5、其他 3），另 8 格是被判不对的卡的跟随格 |

- v1 里用户已点的 6 个格，OCR 首位与用户点的字 **6/6 一致**。出页前就该拿手上有的人裁回测一遍归卡键。
- 3f OCR 的底：03 册 395 个人裁格单用首位 79.2%（`ocr_fuse` 0.01 的 3c 融合 80.3%）；取概率 ≥0.8 的格，同卡纯度远高于此，实测够用。
- **整理本字与图不同的格占 90%**（v2 确认的 591 格里 532 格整理本字≠图上字）。这类格记的是「图上是这个字」（忠实原图），整理本的读法留给参校差异、形近字组、3a 去处理；不要因为整理本不同就把格退掉。
- **出页前必做纯度检查**：每卡取 2–3 张图拼成联系表（按卡一组，卡头字标红），自己扫一遍，同一卡里字形不一致就改归卡键或提概率阈值，再发。

## 二、完整流程

下面以康熙字典第4册为例（册号 04，书 ID 988mhdsvsz）。

1. **备数据**：取目标册 main 包（`guji products pack fetch 04 --label <包名> --to <根> --force`，缺省取 main）；原图 `guji source pull 04 --to <目录>` 或书仓 `data_full/04`；`guji font fetch`（否则生僻字页上显成码位）。
2. **选格**：从包的 `char_decide/pNNNN.json` 取 `admit=false` 的格；OCR 首位取 `glyph_ocr/pNNNN.json` 的 `columns[].chars[].cands[0]`（`[字, 概率]`）；库例数数 `output/glyph_store/exemplars.jsonl`（按字计行数）。按首位字归并，排序：0 例的字在前，其次格数多的卡。已经点过的格要排除（`--exclude`）。
3. **裁图**：`guji review-pages crop --cells ids.txt --shrink-dir <包>/cell_shrink --pack-dir <包> --pages-dir <原图目录> --page-name '{page}.png' --out crops`，读回 `missing` 要为 0。只用 cell_shrink 字框，不手写 quad_page 裁图。
4. **纯度联系表**：见第一节，自己看过再发。
5. **出页**：items.jsonl 每格一行 `{id, pre(卡头字＝图识别首位), pre_conf(high/mid), img, kind("图识别 X｜整理本 R｜库例n")}`；`guji review-pages build char_card --items items.jsonl --book <书ID> --out card.html --per-card 3 --allow-missing-u --skip-seg-gate "<理由>" --font-dir <cv>/fonts`。同时写 `card.cards.json`（卡片清单，**第 8 步展开结果要用，留着**）。
6. **发布审阅页（优先走自有后台，脱离 Claude Artifact）**：
   - **原生 Open-Guji 托管（推荐，支持全部 18 套模板与 `cluster-judge`）**：
     ```bash
     eval "$(python3 <guji-dev-secret>/gsecrets.py export --names GUJI_DATA_TOKEN)"
     python3 plugins/guji/scripts/review_host.py publish card.html --slug <ASCII-slug> --coll <集合名>
     ```
     脚本会自动注入兼容垫片（旧页也无缝生效）、上传至 `data.open-guji.com` 私有桶（`BACKUP_PRIV`，零 D1 写费）、签发 HMAC 浏览器链接（页面与链接不暴露原始令牌），并自动跑一次「真后台写测试条 → 读回核验 → 删除清理」自测；自测通过打印的 `https://data.open-guji.com/review/<slug>?coll=...&exp=...&sig=...` 可直接在任意浏览器打开，点一下即直存后台。
   - **旧 Claude Artifact 路线（备用）**：给 card.html 加 `<title>` 和 `<meta name="claude:search" content="…">`，存成 `index.html`，`publish_files` → 再 `declare_capabilities {"db":{}}`。
7. **用户点**：页上每卡看 3 格，点「本页其余都对」跟随格一并算对，点格子按「切分有问题→改字→看不清→对→取消」循环（卡头区可整卡改字）；点一下存一下，可随时关页再点。
8. **读回**：
   - **原生托管读回（只需只读令牌 `GUJI_DATA_TOKEN_READ`）**：
     ```bash
     python3 plugins/guji/scripts/review_host.py pull --coll <集合名> --out-dir res/ --jsonl all.jsonl
     ```
     每份文档直接落地为 `res/<id>.json`，随后照旧跑 `guji review-pages expand --cards card.cards.json --results res/ --out dec.jsonl` 或 `cluster-judge/check_cluster.py`。
   - **旧 Claude Artifact 读回**：`db_list`，`collection: review`，`limit: 1000`，`as_file: true`，存成 jsonl，每行 `{id, data, version, updatedAt}`。
   - 文档三种：**格文档** `c_<册>-3a<页>-3a<列>-3a<序>`（`data.v` ＝ `other`｜`seg`｜`unclear`｜`pick:<字>`，带 `card`、`u`）；**卡文档**（`data.card`、`ids`、`pick`、`u_of`）；**页文档** `c_b<书ID>_p<页号>`（`data.cards:[{char, pick, n, bad, cells}]`）。
   - **读不到一份文档不等于没点**：逐项文档是后台去抖补写的，页关得快会丢尾巴；`expand` 会用页文档里的 `page_items` 补齐。
9. **落事件**：`ok`＋`follow` 的格写成 `{"book":"<册号>","ok":[[格号,字]…],"bad":[格号…]}`。**`book` 写册号（04），不是书 ID**。`GUJI_WORKSPACE`、`GUJI_PRODUCTS_DIR`（指向出页那一版包的根，里面要有 `04/cell_shrink`，否则「找不到框」整批不写）。先 `guji review-pages char ingest result.json --reviewer <点页人账号> --batch H-<人>-<日期>-<名> --level human --dry-run`，数字对了去掉 `--dry-run`。人点的页，`level=human`、`channel=console`；AI 自判才写 `ai`。输出里 `glyphdb_admit.added` ＝ 新入字形库的刻例数。
10. **推库**：`guji db sync -w . --with-glyph --no-admit --dry-run`，看 `per_table` 只有 insert/update、**delete 全是 0**，再正式同步；`GUJI_ACTOR` 要设。本机缺字体或模板的话，在 cv 仓目录里 `guji font fetch`、`guji model fetch`。
11. **后续**：回库后从 `glyph_match` 起重跑（`--from glyph_match --base <包名>`），比放行率；剩下低把握（概率 <0.8）的格留下一轮；视放行与 4c 自检结果判断要不要重训。点选结果目录和 `dec.jsonl` 存进书仓 `经验/`。

## 三、改版重发的规矩

- **归卡键没变、只修页面**：同一个 Artifact 原地重发（`publish_files` 带 `slug`、`base_version`），旧点击留在 db，id 相同自动恢复。
- **归卡键变了、格集合变了**（例如 v1→v2）：**另开一个新 Artifact**。同一格号的旧文档（`c_<格号>`）会被新页当成「已点过」，把 v1 的错点带进来。旧页作废并告诉用户。
- 不改已发页面的版本说明：旧页留着当记录，在 memory 或书仓日志里写明已作废。

## 四、踩过的坑

1. **没声明 db 就发**：页面能打开，点了不存。先 `publish_files` 后 `declare_capabilities`，再实点读回。
2. **book 写成书 ID**：`char ingest` 报找不到框。写册号。
3. **`GUJI_PRODUCTS_DIR` 指错版本**：框与出页那版不一致，重切后判 unanchored。用出页那一版的包。
4. **用户改字的卡**（`pick` ≠ 卡头字，康熙第4册 㑹→會、倪→俔、仿→彷、㑛→倲）：这是整理本字与图不同的异体或形近字，**按形近字组方法处理**，不要直接 ingest 成 confirm；先登记形近对再落。12-18 这 57 格没 ingest，待形近字组线。
5. **「其他」不是切分错**：点「其他」＝这张图不是卡头字，下一轮归卡会重新归它；「切分有问题」才是切分类，回切分钉子。
6. **读回数量对账**：卡数、格数、`expand` 各状态之和，要和 `card.cards.json` 的卡/格数对上，再说读回完成。

## 五、相关

[人标页与审阅页规则](../人标页与审阅页规则.md)（版式、取图、落事件口径）、[lib_missing 新字快审](lib_missing新字快审-按字出char_card页.md)（零样本新字的分档与 2c 出口）、[速审页自动发布](../../2-自动化流程/速审页自动发布.md)（char_grid 快审）、[col_check 抽查页](../../1-新书启动/切分验收抽查页col_check-用法.md)（同一套 db 读回）。
