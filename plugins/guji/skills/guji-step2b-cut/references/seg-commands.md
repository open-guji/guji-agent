# 2b 命令表：钉子、盲标验收、col_check、环墨与 bleed

本页是 [../SKILL.md](../SKILL.md) 的长命令表。参数拿不准的以 `guji pipeline seg -h`、`guji seg pin -h` 为准；依据见 [切分复核钉子与重切](../../../knowledge/2-自动化流程/特殊情况/切分复核钉子与重切.md)。坐标一律右上原点（x 是离右缘的距离，叠图用 `W−x`）。

## 一、钉子（guji seg pin）

```bash
export GUJI_WORKSPACE=<本书工作区>                     # 不设，钉子写进 cv 仓路径
guji seg pin <册:页:列> -w . --out DIR                 # 出 item.json 与 overlay.png（目标写 02:页:列，不是 vol02:）
guji seg pin <册:页:列> --move 3.y1=745 --move 4.y0=745   # 挪界线：上下两格同时改
guji seg pin <册:页:列> --merge … / --delete …          # --delete 多格从大到小写
guji seg pin <册:页:列> --kind 1=blank                  # 噪点格，不能 --delete 到 0 格
guji seg pin <册:页:列> … --write --why "<理由>"        # 看过叠框图再写
```

- 号是列内顺序号；夹注 a／b 共用一个格位，`--move` 里写**数字**（写 `9a` 会报 `invalid literal for int()`）。
- 夹注并格／整宽字被切成夹注对要整列替换：`seg pin` 不合并拆夹注，用 python 调 `guji_manager.seg_pin` 写，改格数写 `expected.count_why`。
- 草稿 y 若在列内坐标：先 1 倍原图量页面绝对 y，用同列相邻两格（列内 y，绝对 y）做分段线性换算。
- 写完后：`scripts/zhengli/check_manual_cells.py` 查格式；`seg_pins_check.py`（cv 仓）推前必跑，沙箱缺上游整段失败时结论不可信，以本机重跑读回为准。
- 推钉只推 `feedback/verdicts/char-segmentation/manual-cells/items.jsonl`（`db push --only`，先 dry-run 看 insert 数）；**不要按提示先 `db pull --force`**，会丢本机未推的钉子。推库顺序：钉子 → uid 账 → 册 yaml → `pack push --main` → `uid sync`；推包前把现役 main `pack fetch` 到别处 `diff -rq`，确认只差重切页。
- 钉子过期：`guji pipeline seg pins-stale <书> -w <工作区> --products <包>`；老钉补几何底 `guji pipeline seg pins-backfill-geom`；旧整列钉缺 geom 用 `scripts/pins_geom_backfill.py`（`--products` 指钉子当时那版产物）。
- 读回：`guji pipeline … --from row_segment --pages <页> --force --no-pack --wait`，读 `row_segment/pNNNN.json`。

## 二、v0.1 之后单格切坏（不等 CV、不整册重跑）

1. 同列已有整列钉时，错往往在老钉本身，改钉不加参数。
2. 看同列 `row_segment.cut_candidates` 的备选界（常有墨 0 的 `seam_narrow`），只挪这一条界。
3. 重切后整页逐列比新旧；逐格中心位移 >8px 的列出对照，再拿 dataset `cut-bench/<书>/<册>-<页>.jsonl` 金标按页 y 比（容差约 30px）。
4. 推钉前 `seg_pins_check.py --base-items <改前备份>`，看「一格跨两字」与旧事件绑定是否 lost。
5. 试切不标 main 的善后：`pack fetch --force` 恢复原包；本机重切写过的 uid 账从中心库干净副本拷回，别推。

## 三、无金标册盲标验收（templates/blind-cut）

完整说明与校准数据见 [blind-cut README](../../../templates/blind-cut/README.md)。批量流程（S＝该目录）：

```bash
python $S/sample_cols.py --products <产物根>/<书> --n 100 --seed <固定种子> --out sample.json   # 分层：plain／jiazhu；人钉列不抽
python $S/blind_col.py fetch --book-id <书id> --vol <册> --pages <页,页…> --raw-dir raw/
python $S/blind_col.py crop --raw-dir raw/ --vol <册> --geom pack:<产物根>/<书> --cols <页:列,…> --out blind/
# 标注员逐列看图填 marks.json（纯单字列 n+bounds；夹注列 segments，a＝右行、b＝左行）
python $S/blind_compare.py --marks marks.json --geom pack:<产物根>/<书> --vol <册> --out result.json
# 非 agree 列叠线 ≥1 倍裁决 → adjud.json；agree 列随机抽 ≥10%（≥10 列）人看 → spot.json
python $S/report.py --result result.json --adjud adjud.json --spot spot.json --label plain [--calibrated] --out col_exact.json
```

- `report.py` 给每层 N、坏列数、col_exact、Wilson 下界；有未裁决的非 agree 列退出码 2。夹注层（`--label jiazhu`）单独跑一遍、单独出结论。
- 标注员只看不叠线图（叠线会被锚定）；`unsure` 的列排人审；`agree`＝字数一致且内部界线都在 0.4 格距内。
- 校准：`pick_calib.py --per-book 12` 从 dataset cut-bench 金标挑列；字数一致率 ≥98% 且 Wilson 下界 ≥0.90、校准列 ≥30 才算数。字密（≥25 字/列）要加大 `--panel-h` 前先试 `--scale 1.5`；`--scale` 只许 ≥1。
- 记证据：`guji pipeline seg hardgate <册> --record …`，写明样本页单、种子、列数、坏列数、下界、复核倍率。

## 四、col_check 抽查页（人点版）

详见 [col_check 用法](../../../knowledge/1-新书启动/切分验收抽查页col_check-用法.md)（含「点名几列请人看」用 `mk_colcheck_ids.py`、「整页要不要按页声明」用 seg_cause 页级一问，不手搓页）。顺序：

1. 册包先标 main（验的是最终产物）；按层随机抽整列、固定种子并记下（例：正文 100＋夹注 50）；样本单进书仓 `经验/实验记录/`。
2. 用 `templates/col-check/mk_colcheck.py` 出列图：叠 `row_segment` 的 `quad_page`（不是 cell_shrink 缩框），跳过 blank 格，画图用 `W−x`。
3. **发出前拿一页正常页自检框和字对得上、没镜像。**
4. `guji review-pages build col_check --items items.jsonl --book <书ID> --out page.html`；Artifact 带 `declare_capabilities {db:{}, user:{}}`。items 每列：`id`（册:页:列）、`img`、`cells[{key,kind,box}]`、`note`。
5. 压点击：`templates/col-check/regroup_screens.py in.html out.html 12 100`（每屏 12 列、列图约 100px 宽）；重发用同一 Artifact（带 `slug`、`base_version`），`item.id` 不变，旧点击自动恢复。
6. 读结果：db 集合 `review_colcheck`，列文档 `label`（ok／bad／unsure）、`bad`、`how`（click／page_ok）；只算有记录的列。坏列数＝`label=bad`；报 Wilson 95% 下界，分层各报各的。
7. 记证据：`guji pipeline seg hardgate <册> --record --pack <最终包标签> --col-exact <…> --seg-check <seg check 输出目录> --zoom <≥1> --zoom-note "…" --by <谁>`。
8. 下界不够：真错钉掉 → 整册重跑 → roundcheck → **再抽一批新的随机列**（只复查坏列不改变统计），或扩样本；不要 `--skip-seg-gate`。

## 五、框偏／条带／噪点：环墨扫描（只打旗）

[ring-ink-scan README](../../../templates/ring-ink-scan/README.md)：`ring_ink_scan.py`（`--selftest` 自测）。顺序：每册 main 包＋`guji source pull`＋`seg check`（出列图缓存）→ 扫描出候选（环墨>0.12、或高<90px／<0.55×正文高、或框内墨<0.025；宽高比≥1.5 且宽≥150 归并格另算）→ 出 200px 缩略图（蓝＝row_segment 格、红＝cell_shrink 框）12 格一张，**先剔环墨来自整行水平线的** → 真错 `guji seg pin`。耗时在每册 `seg check` 重生成列图，用完删缓存和原图。

## 六、bleed（邻字笔画跨格）量墨

1. `guji products pack fetch 02 -w . --force`；`guji seg pin 02:页:列 -w . --out DIR` 出 `item.json` 与 `overlay.png`。
2. overlay 去红框线（红>180、绿蓝<100），按行算格 x 范围内墨密度；叠框图比 item 的 x 多左右边距 `(overlay宽-192)/2`，y 无偏移。
3. 目标边界上下 ±50px 找墨密度为 0 的空行：有＝平移到空行中间（`--move "格.y1=值" --move "邻格.y0=值"`，夹注 a、b 都改，看叠框图再 `--write --why`）；没有＝平移修不了，交 CV2。

## 七、版框 hint 与列线覆盖（书层，不等 CV）

[border-hints README](../../../templates/border-hints/README.md)：粗上框条首格错相 → `compute_hints.py` → `apply_hints.py` → `border_detect.hline_hints: {页: {top: y}}`；页内列线整体偏 → `vline_auto.py`（只当候选）→ `border_detect.vline_overrides: {页: [x…]}`。流程缺一不可：取包 → 出 json → apply 写册配置 → `db push` → `job submit`（云端）→ 同种子盲样复测，**无回退**才铺全册。标题／签名小字列、中线被笔画穿过的页无效，列入人审。

## 八、开新书 2b 清单

1. 书仓建 `code/`（k1），点名跳过页（年表、卷首、整页印）。
2. 跑一轮 → `cache warm`（`guji pipeline cache warm --book NN --jobs 4`）→ `seg check`。
3. 先看格号不符／版式不符／需钉子，逐列看图，按分层归位。
4. 原因码·看图框对的，转字形／对位线，不在 2b 动。
5. 装饰类计数高 → 上书级 `patch_clean`，从 `cell_shrink` 起重跑。
6. 钉子推中心库：items.jsonl → `seg_pins_check` 全过 → pull、dry-run（`glyph_exported=false`）→ push。
7. 重跑后再 `seg check`，**切坏格 0、格号不符 0** 才进 2c。

## 九、Wilson 下界与夹注层细则

- Wilson 下界查表：约 100 列 0 坏 0.963、1 坏 0.946、2 坏 0.93；约 150 列 0/1/2 坏 0.975/0.963/0.953；60 列 0 坏仅 0.94。所以「≥0.95」约 100 列最多 0 坏、约 150 列最多 2 坏；**不够就如实写下界，不凑数**。含夹注的列自成一层，分别报，夹注层样本 ≥60 列（<100 列的册直接普查），难例（两行字数不等、solo、大字｜小注交界）优先抽但估计只用随机对照部分。人为挑「有代表性」的页会让估计偏，抽样要固定种子随机分层并记下种子。level=ai 的标注放 dataset 的 ai 档，不进主金标、不当训练正例。


- 随机抽样外推「切分框问题」会高估（全唐文估 8%，全量扫只有 46 格环墨>0.12）。
- 执行机与本机一致：复核用同版 opencv（执行机 5.0.x，4.10 会让 UNet 行切翻边界）、空 `GUJI_CACHE_DIR`。
- 旧包上的人钉／金标看图再信：殿本 77 个候选里 28 个是金标错。
