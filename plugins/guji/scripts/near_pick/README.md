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
| 6 嵌入 | `python embed.py --tag p6 [--model glyph_sim_base_v1]` | `d2/p6E.npy`（文渊阁默认 `glyph_sim_wyg`；康熙等非文渊阁书须显式传 `--model`） |
| 6½ 预标 | `python auto.py prior --tag p6 --bank 标注库_wyg.npz`（先 `auto.py fonts --tag p6` 算字体原型，可省；第一次用先 `auto.py bank-init`） | `d2/p6_prior.json`：每格预标写法与把握、每组分流 |
| 7 分行 | `python rows.py --tag p6 --prior`（按预标分行、只摆把握最低的格＋簇代表；不加 `--prior` 照旧按整理本分）；`--audit p5`（上一页自动给的抽检行）；／`--all`（新字对，全部摆出）／`--revisit p5 --groups …`（补看上一页没展示的格） | `d2/p6_rows.json`、`page_p6/s/*.jpg` |
| 8 候选 | `python cands.py --tag p6 [--model glyph_sim_base_v1]` | 写回 rows 的 `v` |
| 9 出页 | `python mkpage.py --tag p6 --title "整行选字：…" [--inline-images]` | `page_p6/index.html`、`行到格对照.tsv` |
| 10 读回 | artifacts `db_list` 或 `review_host.py pull --coll <集合> --jsonl dump.jsonl` → `python readback.py --tag p6 --dump <文件> --out <目录>` | `点选存档.json`、`逐格结果.tsv`、`d2/p6_answers.json` |
| 10½ 传播 | `python auto.py propagate --tag p6 --result 逐格结果.tsv --bank 标注库_wyg.npz --out <目录>`，再 `auto.py bank-add --tag p6 --result 逐格结果.tsv --bank …` | `传播结果.tsv`（没展示的格：模型判、把握、自动给/留待审/抽检）、`传播汇总.json`、`d2/p6_audit.json`；看过的格进标注库 |
| 11 试训 | `python train.py --result <逐格结果.tsv …> --out 结果.json [--c 8.0]` | 每组按册留出：给字、错、门槛，没展示的格有把握多少 |

- 第 9 步发布：
  - **Claude Artifacts**：`publish_files`（`index.html` 加 `s/*.jpg`），再 `declare_capabilities` 声明 `{"db":{"rules":[{"path":"","read":"owner","write":"owner"}]}}`。页面库集合 `r`（行）和 `group`（组）。
  - **Open-Guji 原生 R2（`review_host.py`）**：`mkpage.py` 必须加 `--inline-images`（`review_host.py publish` 只传单文件 HTML，不会传 `s/*.jpg`），再用 `python3 ../review_host.py publish page_p6/index.html --slug <slug> --coll <coll>` 发布并做写/读/删自测。读回用 `review_host.py pull --coll <coll> --out-dir ./res --jsonl dump.jsonl`（需要 `GUJI_DATA_TOKEN_READ`；`near_group_table.py --check` 同样需要该读令牌）。注意 `review_host.py` 的 DB 垫片当前把 `r/` 与 `group/` 写入同一平面 `coll`，`readback.py` 通过 `if d and "id" in d:` 区分行文档。
- 字体：全字庫正宋體（Debian/Ubuntu 包 `fonts-cns11643-sung`，OGDL-TW，`sudo apt-get install -y fonts-cns11643-sung`），`--sung` 指 `/usr/share/fonts/truetype/cns11643`；缺字退回 cv 仓的 Jigmo。不要用日式字形（Jigmo、I.Ming 做主字体都不行，用户 12-29）。
- `collect.py` 当前只覆盖 `common.WYG` 且依赖远程 `guji-scada` 缓存（`A.pkl`）；未上线或暂停的卷（如康熙 05 册）需从本地 `products/<卷>/char_decide/` + `<卷>.cord.json` + `data_full/<卷>/` 取格和裁图，并与 `05.char.json` 对齐。
- `collect.py` 也取每字最多 30 个已有人裁格，只作参考；异体对训练**不用**这些标签，只用选字页「看过」的格。
- 第 11 步是草案（默认 `C=8.0`，与 cv `pair_clf.LR_C` 对齐；门槛仍为统一 0 错快筛），正式模型与按 `diff`/`same` 分设门槛用 cv `scripts/build_pair_clf.py --per-pair-thresholds`。
- 一页别超过约 1,500 格；按格数从多到少排，用户可以随时停。

## 少让用户点：auto.py（2026-12-31）

- 每组一个逻辑回归：本书用户点过的格（权 1）＋标注库里别的页、别的书同写法的格（权 0.5，异体只收用户点选）＋ 19 套标准字体 × 3 种笔粗的渲染（权 0.3）。已标的 6,265 格上：每形标 2 格≈原来每形标 8 格。
- 传播：没展示的格过门槛（异形 0.98、异义 0.995）才自动给；本组人标格留一判错且把握过门槛 → 整组不自动给；每组抽 10%（2–6 格）进下一页 `rows.py --audit`，抽出错整组撤回。回放：没展示的格约一半自动给、0 错（照整理本放会错 21–24%）。
- 异义对按图给字仍走 cv `build_pair_clf` 的按对门槛；auto.py 的结果是给字草案，落字照梳理线程的批次规矩。
- 标注库、字体原型缓存在项目文件夹 `形近字/自动化-1231/`（`标注库_wyg.npz`、`fontproto_glyph_sim_wyg.npz`，后者拷进 `d2/` 就不用重算）。字体要 `fonts-cns11643-sung fonts-noto-cjk fonts-noto-cjk-extra fonts-hanazono fonts-arphic-ukai fonts-arphic-uming`，缺的套跳过。
- 实验数字与对照（OCR、视觉大模型都只是弱票）：ai-team `domain/CV/形近字/自动化-1231/README.md`。
