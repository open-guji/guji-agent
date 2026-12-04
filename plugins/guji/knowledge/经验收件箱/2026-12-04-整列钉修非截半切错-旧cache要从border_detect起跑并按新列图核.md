---
step: 4a, 2b
applies_to: >=0.7.86
updated: 2026-12-04
source: cv 0.10.27 / manager 0.7.86；史記（988g3f0wsu）CV2 81 格看图表里的非截半真错，42:75:2、32:126:1
---

# 用整列钉修「带进下格字顶」「末格吃版框线」：格号写数字；本机 cache 旧就从 border_detect 起跑，按新列图核

## 现象

- 出口闸看图表里，除截半外有两类真错：格框带进下一格的字顶（42:75:2:9a「子」带进「第」顶），末格把下版框横线吃进框（32:126:1:21「日」）。
- `guji seg pin 42:75:2 --move 9a.y1=…` 报 `ValueError: invalid literal for int() … '9a'`。
- 推钉后 `guji pipeline … --from row_segment --pages 75 --force` 报「上游缺失: ['column_geometry', 'column_image']」：这册本机产物是从旧主包取的（cv 0.10.3），cache 里没有当前版的列图。
- 改从 border_detect 起跑后，列图坐标变了，row_segment 的旗多出 `manual_cells_remapped`，钉子被换算成新坐标（9a 从 1019–1095 变成 968.9–1044.8）。

## 做法

1. `guji seg pin <册>:<页>:<列> -w .` 先出草稿，看叠框图和列图墨量（行投影）定切线；`--move` 里的格号写数字，夹注 a/b 共用一个格位，不写 a/b。
2. `--write --why …` 后，跑 `scripts/zhengli/check_manual_cells.py` 查格式。`seg_pins_check.py` 的沙箱在缺上游时会整段失败、结论不可信，那时直接以本机重跑读回为准。
3. 推钉只推 `feedback/verdicts/char-segmentation/manual-cells/items.jsonl`（`db push --only`，先 dry-run 看 insert 数）。**不要按提示先 `db pull --force`**，那会丢掉本机还没推的钉子。
4. 本机这册若不是当前 cv 版跑出的产物，用 `--from border_detect --pages <页>` 重跑。钉子会被换算到新列图（`manual_cells_remapped`），读回时要在**新**列图上画线看图核，不能拿草稿里的旧坐标比。
5. 读回核三样：该列格数没变、改的格框对、同页人裁仍是 human。然后存包、标 main、`uid sync`。

## 涉及

- `guji seg pin`（manager seg_pin.py）、cv `doc/2-切字/切分覆盖.md` 第四节
- ai-team `domain/GM/前移登记.tsv` F-SJ-1204a
