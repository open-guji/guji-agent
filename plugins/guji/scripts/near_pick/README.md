# near_pick：形近字组的找组、整行选字页、读回、试训

流程与规矩见 skill [guji-near-group-flow](../../skills/guji-near-group-flow/SKILL.md)；这里只讲脚本怎么跑。
各仓默认是本仓旁边的兄弟目录（open-guji-cv、guji-scada、guji-manager、book-text），可用 `NEAR_CV`、`NEAR_SCADA`、`NEAR_MANAGER`、`NEAR_BOOK_TEXT` 改。
在一个工作目录里跑（中间文件进 `d2/`），用装了 cv 依赖（torch、sklearn、fontTools）的 Python。中心库读令牌由 guji-scada 从环境变量取，本仓不碰令牌。

| 步 | 命令 | 产出 |
|---|---|---|
| 1 拉数 | `python pull.py` | `d2/pd_、nt_、ev_<书>.json`（开着的待审单、备注、裁定） |
| 2 归类 | 先跑 guji-scada `scripts/build_near_steps.py --cache <目录>`，再 `python classify.py --cache <目录>` | `d2/A.pkl`（每格 k、字对 p、登记类 cl） |
| 3 排序 | `python rank.py --done <以前的 逐格结果.tsv …> --covered covered.txt --out <目录>` | `d2/rank.json`、`下一批字组排序.tsv`、`没登记字对排序.tsv` |
| 4 取格 | `python collect.py --tag p6 --from-rank` 或 `--from-pairs 没登记字对排序.tsv --min 5` | `d2/p6.json`、`d2/p6_PR.json` |
| 5 裁图 | `python crop.py --tag p6` | `crops_p6/<序号>.png` |
| 6 嵌入 | `python embed.py --tag p6` | `d2/p6E.npy`（glyph_sim_wyg） |
| 7 分行 | `python rows.py --tag p6`（字组）／`--all`（新字对，全部摆出）／`--revisit p5 --groups …`（补看上一页没展示的格） | `d2/p6_rows.json`、`page_p6/s/*.jpg` |
| 8 候选 | `python cands.py --tag p6` | 写回 rows 的 `v` |
| 9 出页 | `python mkpage.py --tag p6 --title "整行选字：…"` | `page_p6/index.html`、`行到格对照.tsv` |
| 10 读回 | artifacts `db_list` 集合 `r`（as_file）→ `python readback.py --tag p6 --dump <文件> --out <目录>` | `点选存档.json`、`逐格结果.tsv`、`d2/p6_answers.json` |
| 11 试训 | `python train.py --result <逐格结果.tsv …> --out 结果.json` | 每组按册留出：给字、错、门槛，没展示的格有把握多少 |

- 第 9 步发布：artifacts `publish_files`（`index.html` 加 `s/*.jpg`），再 `declare_capabilities` 声明 `{"db":{"rules":[{"path":"","read":"owner","write":"owner"}]}}`。页面库集合 `r`（行）和 `group`（组）。
- 字体：全字庫正宋體（Debian 包 `fonts-cns11643-sung`，OGDL-TW），`--sung` 指它的 ttf 目录；缺字退回 cv 仓的 Jigmo。不要用日式字形（Jigmo、I.Ming 做主字体都不行，用户 12-29）。
- `collect.py` 也取每字最多 30 个已有人裁格，只作参考；异体对训练**不用**这些标签，只用选字页「看过」的格。
- 第 11 步是草案，只看分不分得开；正式模型用 cv `scripts/build_pair_clf.py`。
- 一页别超过约 1,500 格；按格数从多到少排，用户可以随时停。
