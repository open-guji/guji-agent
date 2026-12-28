---
step: 2b
applies_to: all
updated: 2026-12-28
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# 钉子被换算（manual_cells_remapped）重写：有空洞／blank／夹注的列不能用 `seg pin --ys`

（全上古文 001，2026-12-25，副本实测）

## 现象
重放后旧钉被按新列图换算，列旗 `manual_cells_remapped` 让整列格进待审。整字列可按「后汉书12-15」那篇用 `guji seg pin 册:页:列 --ys "<y0,y1,…>" --write` 用当前产物格的 ys 重写。

## 坑
`--ys` 把列重排成**首尾相接的格线**。列里有空洞（相邻格 y1≠下一格 y0，如整列只钉了一部分）、有 blank 格或夹注 a/b 半格时，直接 `--ys` 会：
- 拉平空洞：001 p23:1 有一段 1524→2075 的空洞，`--ys` 后第 8 格从 1334–1524 被拉成 1334–2075（位移最大 551 px）；p34 的 1/3/7/8 列偏 2000–4000 px。
- 丢 blank／改格种类：p34:1/7/8、45:11、84:1、128:1 的 blank 格变 char（格种类变 1～23 格）。
- 夹注列 a/b 半格顺序、x 范围也会变。

## 做法
1. 只有**整列无空洞、无 blank、无夹注**的列才用 `--ys`（001 的 p8:2、76:4、154:2）。
2. 其余列对每一格写 `--move <格>.y0=…`、`.y1=…`、`.x0=…`、`.x1=…`（值取当前产物格，夹注格写 `7a`、`7b`），blank 格加 `--kind <格>=blank`，夹注格加 `--kind <格>=jiazhu`；一次 `--write`。
3. 读回验四样：旗标消失；格数与格种类不变；row_segment 的 y0/y1/x0/x1 与重放前逐格 0 差（夹注列按 (slot, sub) 配对，不要按列表下标，a2 里 a 半格全排在 b 前）；格号表（cell_shrink 的 (列, slot, sub) 集合）与框 bbox_page 不变。
4. `seg pin` 吐的「格号对照」在坐标换算后会虚报格号变动，以重放读回为准。
5. 副本重放：`GUJI_DATA_HOME=<空目录拷一份 feedback/books/corpus>` 让 `--write` 写到副本，别写进真数据目录；`guji-cv pipeline guji_default <册> --from row_segment --to cell_shrink --pages … --no-prep --no-pack --force -w <副本工作区>`，8 页只要约 3 分钟（不必跑 glyph_match 等认字步骤，CPU 上很慢）。

## 实测
8 页 13 列：旗标 13 列 → 0；对应 191 格出待审；格集合不变（8 页共 1648 格），几何与框 0 差。
