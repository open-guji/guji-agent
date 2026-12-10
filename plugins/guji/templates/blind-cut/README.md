# 盲标列图工具（无金标册切分验收，CV2，2026-12-09）

口径见 `knowledge/1-新书启动/新书切分验收口径-无金标册.md`。本目录是工具：先出**不叠算法线**、≥1 倍原图、带 y 坐标尺的整列图，让标注员（AI 或人）盲标切点，再与产物比对。

| 文件 | 作用 |
|---|---|
| `blind_col.py fetch` | 只拉要的页原图到目录（`<页>.png`；要数据令牌，见项目管理指南「取令牌」） |
| `blind_col.py crop` | 出盲标图：每列 1 张或多张 png（`p<页>_c<列>_a.png`…，一段一张，不拼图），左侧尺刻度＝原图 y（每 50px 一刻、100px 标数）；写 `index.json`、`marks.template.json` |
| `blind_compare.py` | 盲标 marks.json 与产物/金标比对：字数、各界线偏差（缺省 ≤0.4 格距算一致） |
| `pick_calib.py` | 从 dataset cut-bench 金标挑校准列（固定种子） |
| `geom.py` | 读列几何：`gold:<cut-bench/书目录>`（校准）或 `pack:<产物根/书>`（新书，读 `row_segment/p<页>.json` 的 `quad_page`） |
| `calibration-1209/result.json` | 12-09 校准全部标注与比对结果 |

坐标：产物与金标一律 raw_page_px@top-right（x 从右往左）；`crop` 内部转左上原点裁原图。**y 方向两种原点同向，标注员读尺上的数就是产物的 y。** cell_shrink 的 `bbox_page` 是拉直空间的框，不能直接用，这里只用 row_segment 格的 `quad_page`。

## 新书（SGW 等）怎么跑
```bash
# 0) 环境：装 open-guji-cv + guji-manager（pip install ./open-guji-cv ./guji-manager pillow），取令牌：
#    eval "$(python3 <guji-dev-secret>/gsecrets.py export)"
# 1) 抽样页单（随机分层、固定种子）自己出；取原图
python blind_col.py fetch --book-id <书id> --vol <册> --pages 3,38,40 --raw-dir /tmp/raw/<书><册>
# 2) 出盲标图（列要的 页:列）。--geom pack: 指向工作区 products/<书> 或解开的产物包
python blind_col.py crop --raw-dir /tmp/raw/<书><册> --vol <册> --geom pack:<产物根>/<书> --cols 3:5,3:6,38:2 --out /tmp/blind/<书><册>
# 3) 标注员逐列看图，填 marks.json：{"页:列": {"n": 字数, "bounds": [首格上沿, 各界线…, 末格下沿], "unsure": false}}
#    雙行小注/空格/并格列填 {"skip": "原因"}（本法只管纯正文单字列，其余走人审）
# 4) 比对
python blind_compare.py --marks marks.json --geom pack:<产物根>/<书> --vol <册> --out result.json
```
同页各列的上下范围取同页所有列的并集再外扩 60px，不泄漏本列切到哪；列左右取本列格的外接框外扩 30%，所以图里带着邻列的边。`--panel-h` 缺省 900，标注员看图工具不缩小时可加到 1400；`--scale` 只许 ≥1。

比对结果的读法：`agree`＝字数一致且内部界线都在 0.4 格距内；`cut_diff`/`count_diff` 的列**叠线看图裁决**（产物线、盲标线都画在 1 倍图上），裁出真错的才算产物错；`unsure` 的列排人审。

## 12-09 校准（我＝Claude，盲标 20 列）
样本：`pick_calib.py` 种子 20261209；史記 42 册 7 列、脉经 1 册 7 列、全唐文 053 册 6 列（各书随机页、纯正文单字列、金标 human/checked、每页≤2 列；原定 24 列，每书后几列因看图量大没做，按页序截取非挑选）。
- **字数一致 20/20**（Wilson 95% 下界 0.84；20 列证明不了 ≥98%）。
- **切点一致 19/20**（≤0.4 格距）。内部界线偏差：史記 σ≈14px（格距≈120px）、脉经 σ≈11px（≈160px）、全唐文 σ≈8px（≈200px），均无系统偏移。唯一超差：史記 42:82:5 第 20 条界线（闕｜文，偏 0.44 格距），我读尺的界线落在白缝里，参照线落在「闕」字下部——史記金标是 checked(count) 级，切点＝当时算法线，**没有证据说是 AI 错**，也没有证据说是金标错，需要叠线看图才能定（没做）。
- 局限：①20 列、三本书，只够说明「盲标字数基本可靠」，不足以认证「AI 标注员 ≥98%」；②史記、脉经金标只核到字数级，切点比对是对算法线的一致性，不是对真值的准确性；只有全唐文 6 列是 cut 级真值；③全唐文大字稀疏、脉经字距宽，史記字密、读尺最吃力，新书若字密（≥25 字/列）要加大 `--panel-h` 前先试 `--scale 1.5`。
- 所以口径里的「校准<98% 只能挑难例」改为：**校准列 ≥30、字数一致率点估计 ≥98% 且 Wilson 下界 ≥0.90 才可当验收依据；不够则 AI 盲标只用来挑难例，col_exact 仍靠抽样人看**（已同步改口径文档）。本次 20 列 20/20 是好兆头但未达这个量，建议 SGW 开跑前再补 ≥10 列（`pick_calib.py --per-book 12`，用没做过的后几列）。

## 雙行小注（夹注）列（12-09 加，SGW 问）
`blind_compare.py` 认 `segments` 格式（docstring 有完整样例）：列按阅读顺序拆成 `char`（大字段）、`jiazhu`（雙行段）、`solo`（单行小注）。雙行段里 **a＝右行（先读）、b＝左行，两行各填各的 n 和 bounds，不强行对齐**——金标里约 18%（1259／6920）的槽两行 y 不齐，字数也可差 1；只有右行没有左行时 b 填 `{"n":0,"bounds":[]}`。参照列（金标 `gold:` 或产物 `pack:`）按 `kind`（char／jiazhu_a／jiazhu_b／jiazhu_solo）自动拆同样的段。判定：段类型序列不同 → `seg_diff`；否则逐行比字数（`count_diff`）与界线（≤0.4×该行格距，否则 `cut_diff`），列取最差；`diff` 字段给出是哪段哪行。`blind_col.py` 不用改：列左右取格外接框，已含两行。图上人看：右行在图右半、左行在左半，段与段的分界在 y 尺上读。
- 校准：`pick_calib.py --jiazhu --per-book 2` 挑含雙行小注的列；12-09 我盲标 4 列（脉经 37:10、60:12，史記 3:6、73:4；含全雙行列、大字＋雙行、雙行行字数 21/21 与 17/17）：段结构、两行字数、切点 4/4 一致。**只有 4 列，只证明工具与口径可用，不能当标注员校准**；SGW 要自己补 ≥30 列（夹注层单独校准，口径同验收口径文档第 3 条）。结果 `calibration-1209/result-jiazhu.json`。

## 每册批量流程（12-10 加，WYG 二十四史并行用）
```bash
S=plugins/guji/templates/blind-cut
python $S/sample_cols.py --products <产物根>/<书> --n 100 --seed <固定种子> --out sample.json   # 随机分层：plain／jiazhu，人钉列另列、不抽
python $S/blind_col.py fetch --book-id <书id> --vol <册> --pages $(python -c "import json;print(','.join(map(str,json.load(open('sample.json'))['pages'])))") --raw-dir raw/
python $S/blind_col.py crop --raw-dir raw/ --vol <册> --geom pack:<产物根>/<书> --cols <两层 页:列，逗号> --out blind/
# 标注员（子代理）逐列看图填 marks.json（纯单字列 n+bounds，含小注列 segments）
python $S/blind_compare.py --marks marks.json --geom pack:<产物根>/<书> --vol <册> --out result.json
# 非 agree 列叠线≥1倍裁决 → adjud.json；agree 列随机抽≥10%（≥10 列）人看 → spot.json
python $S/report.py --result result.json --adjud adjud.json --spot spot.json --label plain [--calibrated] --out col_exact.json
```
`report.py` 给每层的 N、坏列数、col_exact、Wilson 下界；有未裁决的非 agree 列退出码 2。夹注层（jiazhu）单独跑一遍、单独出结论。**没有 col_check 页参与**：人看的只有「非 agree 列」和「agree 抽查列」，用 `cut_recheck.py` 出叠线图。盲标子代理本身没有脚本，要自己起（给它 marks 格式和本 README 的看图提示）。
