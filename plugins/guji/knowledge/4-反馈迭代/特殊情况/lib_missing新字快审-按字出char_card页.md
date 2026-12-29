---
step: 4a
applies_to: all
updated: 2026-12-25
source: 汉书 12-15 lib_missing 新字快审（82 字 219 格，用户点完 81 字对、1 字改）；康熙字典第4册 12-18（按整理本字归卡被退回，改按图识别首位归卡后一次点完）
---

# lib_missing 新字快审：按字出 char_card 页

**归属（12-15 复盘）**：这套是 **2c 的出口**，新册 2a 第一轮标 main 后就该做，不是 v0.1 之后的 4a 活；汉书拖到 v0.1 后才做是流程漏洞，已加硬闸（`guji feedback launch prepare`）。老册遗留才在 4a 补。

**什么时候用**：待审里 `lib_missing`（整理本有字、字形库该字零样本，`detail` 为 `all_zero:字`）的格，一批里同一个整理本字常有好几格。机器无从匹配，要人看一眼定字，定了才能回库（回库归 CV3/GM2，书线只出页、收结果，不直接落字）。常规做法见 manager wiki 的[字形快速入库](https://github.com/open-guji/guji-manager/blob/main/wiki/自动化流程/字形快速入库.md)，本页是其中「整理本有字、库没样本」这一支的数据准备。

## 一、先分档（只靠文本证据，不判字）

> **12-18 更正（康熙字典第4册）**：下表「按整理本字归并」只适用于整理本字**可靠**的零样本新字（汉书 lib_missing/all_zero）。**凡是整理本与图常对不上的格**（replace_align、参校差异、少例字），**一律按图识别首位归卡，不按整理本字**，否则一卡里 3 张图常不是同一个字，被用户退回。键怎么取、纯度怎么查、全流程见 [审阅页 Artifact 全流程](审阅页Artifact-出页发布读回落库全流程.md)。
>
> **12-25 更正（用户拍板「以后类似情况都这样做」）**：对**零样本首次入库字**，先用 `glyph_ocr ≥ 0.99` + 书文一致 + `cut_gate < 0.3` + 联系表预核筛出**极高准确率（≥95%+）**集合，直接出紧凑型 **`char_grid` 快审页**（1 页 48 小格，一格一图一字，用户扫完点「本页其余都对」即可快速入库；康熙 04 册实测 **48/48 = 100%** 通过）；**低准确率、无备选按钮、每字仅 1–2 格的 `lib_missing` 零散格不再出独立 `char_card` 页**（康熙 04 册实测仅 11/20 = 55%，手输太慢），直接留在**网站待审**用候选按钮处理。
>
> **12-29 更正（康熙字典第 5 册实测，用户拍板）**：① **同字聚类优先于打散快筛**——重复字较多时仍应按字聚类出 `char_card --per-card 3`（高频字排前；≥4 格卡片前 3 张按「最接近中心 + 中位 + 最离群」排布防止异形藏漏），康熙 05 册 `526` 格 / `315` 字由 `526` 缩到 `455` 展格，且多格类内纯度 `91/93` 全部 `cos ≥ 0.80`。② **双路高置信证据可批量直录**——当整理本 `ref` 与外部全字符集 `glyph_ocr(3f)` 一致且置信 `≥ 0.95`（如有第二参校本更佳）、并排除 `near_form` / `variant_pair` / 异义字与框重/切坏格时，康熙 05 册 `346` 格 `≥0.99` + `180` 格 `0.95–0.99` 抽样预核 **`96/96 = 100%`**、用户通览全对，后续新书/新册可按 **双路一致（`level=ai`、`basis_class="整理本同字"`，不冒充 `human`）** 批量直入，仅冲突/低置信上审阅页。③ **存档集合坑**：`review_host.py` 托管时若 `--coll` 与 HTML 内 `D.coll` 不同，旧版垫片会向错误集合发请求静默 `403`；`acfa5c1` 已修为强制使用 URL 签名的 `coll`。

从各册待审明细（round-check 的 cells.tsv，列有 `pending_reason`、`ref`＝整理本字、`top`＝机器首选、`tok`、`detail`）取 `pending_reason=lib_missing` 的行，按整理本字归并：

| 档 | 条件 | 怎么处理 |
|---|---|---|
| A | 同一整理本字 ≥3 格，机器首选始终是同一个字，无 near_form 标记 | 出页，高置信，排最前 |
| B | ≥2 格，无 near_form | 出页 |
| C | 单格或带 near_form | 单格字另批；近形的先查形近字组，不上本页 |

**形近的要先挂形近字组**（用户 12-15 指出：𨽻 应该有形近字组）：整理本字与机器首选是形近真字（浙／折、舂／春、熏／重、住／任）或罕用字有近形字时，不要当孤立新字快审，先按[形近字组-从待审格分析](../形近字组-从待审格分析.md)判是否进组，进组的走形近线。

## 二、数据准备（云会话从零）

1. 装环境：`uv venv --python 3.12`；`uv pip install -e "open-guji-cv[torch,dev,datastore]" -e guji-manager --extra-index-url https://download.pytorch.org/whl/cpu`；`export GUJI_WORKSPACE=<书仓>`（不设则 products、source 都找不到册配置）。
2. 册配置：`guji db pull --only books/ --no-rebuild`（只拉配置，不拉整库）。
3. 产物包：每册 `rm -rf products/<册>` 后 `guji products pack fetch <册>`（取★main 包；含 `cell_shrink`，约 100–200 MB 一册）。
4. 原图：`guji source pull <册> --to /home/user/img<册>`（页图 `<页>.png`）。
5. 字体：`guji font fetch`；build 时加 `--font-dir <open-guji-cv>/fonts`，否则生僻字显成码位，页顶红条提示缺字体。

## 三、裁图：只裁格本身，用 cell_shrink 字框

不要手写 quad_page 裁图（会带进邻字和栏线，人当成切分问题；还踩过坐标镜像，见[按格号取原图](按格号取原图-坐标系与夹注半格的坑.md)）。用：

```bash
guji review-pages crop --cells ids.txt --shrink-dir "$WS/products/{vol}/cell_shrink" \
  --pack-dir "$WS/products/{vol}" --pages-dir '/home/user/img{vol}' --page-name '{page}.png' --out crops/
```

格号写成 `<册>:<页>:<列>:<序>`（夹注半格带 a/b，如 `24:113:1:17a`），`ids.txt` 一行一个。出图后看 `missing` 为 0。

## 四、出页、发布、收结果

items.jsonl 每格一行：`{id, pre(整理本字), pre_conf(A 档 high、B 档 mid), img(裁图路径), kind("机器首选X")}`。

```bash
guji review-pages build char_card --items items.jsonl --book <书ID> --out card.html \
  --per-card 3 --allow-missing-u --skip-seg-gate "<理由>" --font-dir <cv>/fonts
```

- `--per-card 3`：同字一卡看 3 格、其余跟随，页上有「本页其余都对」批量键，点一格存一格；不要自己手写 HTML（手写版无批量选项、样式不统一，被用户退回，12-15）。
- 书有字格身份账而这些格查不到 u 时加 `--allow-missing-u`；切分硬闸要越过就写理由（会记进 `seg-hardgate/skipped.log`）。
- 发布带 `capabilities {"db":{}}`；已发过的同一链接**原地重发**，别另开新页。
- 结果在 db 集合 `review`：逐格文档 `c_<格号>`（`v`＝`unclear`/`seg`/`pick:<字>`），页文档带 `cards:[{char, pick, cells, bad}]`；整卡对则 `pick==char`，被改字的卡 `pick` 是新字。读回后：`pick==整理本字` 的字可交 CV3/GM2 回库；`pick` 不同的字是整理本疑错（汉书 冇→有，原图是普通「有」），转改字流程；`unclear` 的格留待审。
- 发给用户前自己要实点一格读回，确认 db 存上；页顶红条「没连上后台存档」时先别标。

## 五、数字（汉书 12-15）

565 个 lib_missing 格、399 个整理本字；A 档 11 字、B 档 71 字，共 82 字 219 格上页，约 9 页。用户一次点完：81 字整理本字对，1 字改（冇→有），9 格看不清。

## 六、为什么到 v0.1 之后才做，该提前到 2c（汉书 12-15 复盘，HS 字形线；GM2 另有流程复盘）

这批字（库里零样本、整理本有字）本该在字形快速入库那一步（新书启动阶段、2c 之前）清掉。汉书实际拖到 v0.1 出了才做，能查到的原因：

1. **没有人对「库里零样本的整理本字有哪些」出清单**。待审原因码 lib_missing 按格散落在各册 round-check 里，要到汇总才看得出 82 个字就占了 219 格；开书体检只报放行率，不报「零样本字头数」。
2. **顺序被切分和 3a 压后**：12-12 定了「先出 v0.1 → GM3a → 再判字」，12-14 又定「先别做字形，先把切分做好」，字形入库一直排在切分之后。
3. **3a 只判登记形近字组，lib_missing 不在其内**，所以 3a 跑完这批格原样留着；以为「3a 做完就清了」是错的。
4. **文渊阁借库让缺口看起来小**：借了 glyphlib-wyg-v1 后多数字有例，剩下零样本的字少而散，没人觉得值得单独出一轮页。
5. **做法没写下来**：快审页要 char_card、裁图要 cell_shrink、数据备法分散在 manager wiki 多处，本页之前没有。

**以后怎么做**：新书开书体检（1f）一并出「零样本整理本字头表」（本页第一节的分档），在 2c 切分稳定前后用 char_card 出一轮快审，字入库后再重跑，而不是等待审压到 v0.1 才补。

## 七、文渊阁整套合成一页、不分书（用户 12-27 定）；备料脚本与踩坑

**口径**：文渊阁整套共用一个字形库，少见字（库里零样本的新字）**不按书分页**：把各书 ★main 包里的 `lib_missing` 且 `all_zero:字` 的格并起来，同一个字只出一张卡，整套合成一个页，一次点完。由 WYG 宋书线统一出（晋书、汉书、后汉书、三国志后面新出的字交给它合并）。

**做法**（脚本在 ai-team `domain/CV/WYG/少见字备料-文渊阁整套-1227/`）：
1. `lib_missing_scan.py <产物根> <前缀>` 扫各册 ★main 包的 `char_decide`（只需 `--steps char_decide` 取包），得每格与按字汇总表；
2. 分堆用**图像证据**，不用 AI 看图：取包的 `rare_candidates` 步（字体渲染候选字比格图的 emb 分数，`rare_rank.py`），整理本字排第 1＝「像真新字」上页；排第 2 以后或不在候选＝「疑似认错」（整理本与图对不上，如曇／雲、員／貝），留网站待审。宋书实测 237 格里 121 格排第 1；
3. 裁图用 `review-pages crop`，取包用 `fetch_imgs.sh`（只取 cell_shrink 与页图）；每卡 3 张图拼联系表自查（单格完整、同卡字形一致）；
4. 合并时格号会跨书撞号，items 的 id 前面加书代码（如 S/H/J）；`--book` 随便给一本；`--allow-missing-u`；
5. **坑（12-27，白点了一轮）**：`review-pages build` 出的页里 `D.coll` 缺省是 `"review"`，页面实际往 `review` 集合写，而 `review_host.py publish --coll X` 签发的链接只允许写 X，浏览器写入被 403，点选全丢，而 publish 的自测只测链接自己的集合，**发现不了**。发布前必须把 html 里 `"coll": "review"` 改成与 `--coll` 相同的名字再 publish，并用真浏览器点一格、`review_host.py pull --coll X` 读回有一条、再删掉测试点（`DELETE /v1/review-docs/X/<id>` 用同一个签名链接），才算自测通过；
6. 集合里用户点的结果读回：`review_host.py pull --coll X --out-dir 目录`，每格一个 `c_<id>.json`（`v`＝`pick:<字>`／`seg`／`unclear`／空＝页 ok 跟随），页文档带 cards。
