---
step: 1f, 2b
applies_to: all
updated: 2026-12-09
source: 后汉书（988g25ri0x）先行册 01/02/10/25 切分验收，Sheldon 12-09 点完 150 列；WYG 线
---

# 切分验收抽查页（col_check）：什么时候用、怎么出、怎么用结果

一页 Artifact，把抽中的整列原图叠上产物的切分格框，**人点切错的格**，点击存进 Artifact 的 db（集合 `review_colcheck`）。它是「无金标册」切分硬闸证据的**人看版**，口径见 [新书切分验收口径-无金标册](新书切分验收口径-无金标册.md)（那篇的 AI 盲标是另一条路，二者可并用，不要混成一个数）。

## 什么时候用
- 新书（没有 cut-bench 金标、没整理本逐格对位）要过出页前切分硬闸，`guji pipeline seg hardgate <册> --record` 缺 col_exact 证据时。
- 切分算法或书层参数大改（换 cv、换组配置、批量钉子）后，想要一个统计意义上的「整册切分对不对」，而不是只看机检旗。
- 不用于：找具体切错的格去修（那个看 `seg check` 列清单与待审页）；也不替代单字判断（单字永远不送人点，见 [已定不用再问的模式化操作](../4-反馈迭代/已定不用再问的模式化操作.md)）。

## 怎么出页（顺序）
1. 册产物包先标 main（或至少是要验收的最终包）。验的是**最终**产物，改了钉子要先整册重跑、过 roundcheck 再抽。
2. 抽样：按层随机抽整列，固定种子并记下。后汉书例：全部有字列（不含 blank 格）分「正文列／夹注列」两层，正文 100＋夹注 50，种子 1209，四册合抽。夹注层不要并进正文层稀释。样本单（种子、层、id 列表）进书仓 `经验/实验记录/`。
3. 出列图：整列按原图裁，**叠 row_segment 的 `quad_page`（切分格），不是 cell_shrink 的缩框；跳过 blank 格**。**cv 的 x 是离页面右缘的距离，画图用 `W−x`**。脚本：`plugins/guji/templates/col-check/mk_colcheck.py`（路径按本机改）。
4. **发给人之前先自检**：拿一页正常页（不是被抽中的坏列）叠图，肉眼确认框和字对得上、没镜像。12-09 首版漏了这一步：x 当左起坐标画，整页镜像，用户点的 8 页全作废，白耗了他的时间。
5. 出页：`guji review-pages build col_check --items items.jsonl --book <书ID> --out page.html`，Artifact 要带 db 能力（`declare_capabilities {db:{}, user:{}}`）。items 每列：`id`（册:页:列）、`img`、`cells[{key,kind,box}]`、`note`（正文列／小注列）。
6. **压点击次数：每屏排 12 列、列图缩成约 100px 宽横排（右→左）**，150 列只要翻 13 屏。原版一页一列要点一百多次，用户直接反馈过。用 `plugins/guji/templates/col-check/regroup_screens.py in.html out.html 12 100` 改紧凑版；`item.id` 不变，发新版本不丢已点的结果。屏宽够可以到 15 列。

## 用户怎么点（页上也写了）
- 蓝框＝正文格，橙框＝夹注格。切错的格点一下标红（两字并一格、一字被劈、框明显歪）；再点取消。整列看不清点「看不出」。
- 没点的列，点「本页没问题，下一页」时记作全对（`how=page_ok`）。所以**用户翻到的页才算审过**：读结果时只算有记录的列。
- 这一轮只确认格数对、大致切分对；字与字连笔处切点准不准、框带不带框线不算错。

## 读结果、算统计
- 读 db 集合 `review_colcheck`：列文档 id 形如 `i_01-3a101-3a1`，字段 `label`（ok／bad／unsure）、`bad`（标红的格 key，如 `10:127:7:6`）、`how`（click／page_ok）；另有每屏一份 `s_b<书ID>_p<屏号>`（用时、页内 id 清单）。Artifact 侧用 db_list（Claude 会话里用 `mcp__claude-artifacts__db_list`），不要靠 Sheldon 复制 JSON 备份。
- 坏列数 = `label=bad` 的列。col_exact = 1 − 坏/总；报 **Wilson 95% 下界**，不报点值（表见无金标口径篇第 4 条）。分层各报各的。
- 12-09 后汉书结果：150 列（正文 100／夹注 50）坏 4 列 → 97.3%，Wilson 下界 0.933，**没到 0.95**。四列：02:77:1（页首「欽定四庫全書」大字题）、10:127:7、10:5:3（正文列局部格并／劈）、25:25:8（夹注列末格劈开）。下一步：真错的钉子修掉 → 整册重跑 → roundcheck → 再抽一批新的随机列（不要只复查坏列；坏列修好不改变统计），或把样本扩到下界够用。
- 下界不够时如实写下界，不凑数；也不要因为不够就去 `--skip-seg-gate`。

## 记证据
`guji pipeline seg hardgate <册> --record --pack <最终包标签> --col-exact <下界或点值，按命令要求> --seg-check <seg check 输出目录> --zoom <≥1> --zoom-note "col_check 抽 150 列，种子…，坏 4 列，Wilson 下界 0.933" --by <谁>`。写明样本单、种子、列数、坏列数、下界。

## 坑（照着避）
- 坐标镜像（见上）。叠图前必先自检。
- 画了缩框、空格：用户看到的是「缩得很狠、一堆空格」，其实是页的错不是切分的错。
- 一页一列：点击次数太多，用户会直接说「要点一百多次」。默认就出 12 列/屏。
- 重发新版本用同一个 Artifact（`publish_files` 带 `slug`、`base_version`）：旧点击留在 db，id 相同自动恢复。
- 二十四史同版式整套书当一个 group：抽样时多册合抽，分层按正文／夹注，不按册各抽一套；册间同质性看一眼再合并。

## 点名几列／几格请人看（不是抽样）与页级一问（12-16，Agent，用户令：用已有页型，别再手搓页）
- **就这几列请人看哪格切错**（seg check／reconcile 点出的「需钉子」列、脉经环墨候选格等）：用 `plugins/guji/templates/col-check/mk_colcheck_ids.py --packs <产物根> --imgs <原图根> --ids ids.txt --out DIR`，ids 每行 `册:页:列` 或 `册:页:列:格号`（给到格号的会在列标题写「请看第 N 格」，其余格照常叠框当上下文），再走 `review-pages build col_check` ＋ `regroup_screens.py`。产物根要按册分目录（`pack fetch` 的结果），原图目录名要和册号对上（脉经册 2 的图在 `data_full/02`，需要 `ln -s 02 data_full/2`）。叠图自检同上，别把机检旗印在卡上。
- **整页要不要按页声明版式／页型（页级一问，不是点格）**：用已有的 `seg_cause` 页型，不新做模板。每页一张卡：`{key:"册:页", vol, page, cause_name:"整页版式是否特殊", advice, detail, flags:[], pre:"看不出", cells:[{id:"册:页:整页", reason:"整页", img:页图(≤900×1350 灰度 JPEG),big:true}]}`（`big` 要 manager seg_cause 1.3.0，否则只显示 72px 高的小图），选项沿用「特殊页型（要按页声明）／切对了不是切分（正常页，不用声明）／切分错／看不出」，在 `--hint` 里写明这个对应。新唐书 vol12 的 36 页（29 页整页型嫌疑＋GM1 的 7 页漏声明页型）就这样出。36 页约 9 MB，每屏 3 页。
