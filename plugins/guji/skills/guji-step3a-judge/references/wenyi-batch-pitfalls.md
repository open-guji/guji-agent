# wenyi-batch：手工备用路径、汉书坑、参校缺字开放填字

主手册见[上一级 SKILL](wenyi-batch.md)。依据：[小批待审格按文意自判](../../../knowledge/3-文意与知识/小批待审格按文意自判-书线自己做.md)、[templates/wenyi-batch/README](../../../templates/wenyi-batch/README.md)。

## 手工备用路径（命令版本太旧时）

1. 清单取册、u、页:列:格、机器首选；整理本字取 `/api/pending` 的 `refc`。
2. book-text 稀疏克隆，按页、列、cells 顺序拼字流，按 u 定位。
3. 两个子代理各读一个文件，输出 JSON：idx、char、conf、both、isname、why；B 路用打乱顺序。
4. 汇总分档用 `templates/wenyi-batch/gate.py`。
5. 写裁定：`guji text ctx-ruling write --cells x.tsv --products /tmp/prod --fetch --batch <批> --subclass <书级子类> --model <名> --wenyi-2lu`（先 `--dry-run`）。报没带格锚点时，写出的行缺 u，推库会被拒：补 u。
6. 放行格另写 `kind=confirm`（`level=ai`、`channel=llm`、`by`=AI 名、`payload.shape`=字、带 u，不写 source），样板 `templates/wenyi-batch/mkconfirm.py`。
7. ai_notes：`tools/dianjiao/write_notes.py` 逐册追加到 `~/.guji-data/main/<书id>/feedback/notes/<册>.jsonl`（先 pull 该册 notes，否则新文件会覆盖库里已有的）；放行格 `released` 且给 `--release-batch`。
8. 推库、读回同主手册第 8、9 步。数据目录在 `~/.guji-data/main/<书id>/`，不是临时工作区；迁移前写在工作区 `feedback/` 的文件要搬过去。

## 汉书 12-14 试跑的坑（己已巳 30 格，放行 12、留审 18）

- `cells.json` 的 `vol` 要不带前导零的字符串；写成 `"032"` 能跑，但 confirm 的 book 变成 `"032"`、notes 另起 `032.jsonl`，而库里是 `32.jsonl`，且 `latest_human` 查不到已有人裁。
- `guji db pull --vol 032` 会报「库里找不到册」，用 `32`。
- 重跑 `finish` 前清掉上次的 confirm 与 rulings 文件、notes 截回原行数（见主手册坑）。
- 选格：从 `/api/pending` 取 `grp=='jys'` 且 `pending_reason=='hard_pair'` 的格，机器首选取 `lib_top[0].c`。

## 参校缺字格（R01 ref_lacuna／R02 ref_absent）：开放填字（QTW 12-14 试跑，744 格；已作废）

**【12-19 作废】开放填字已停用**：Sheldon 令 AI 判字只在登记的形近组里选，不让 AI 自己认字；`prep` 无候选的格会被跳过（不判、留网站人审）。下面是 12-14 的历史试跑记录，仅供参考，不要再照做。

- 没有固定字组：`prep` 不给 `--cand`＝开放填字（只依文意填一个字）。`cells.json` 要带 `machine`（机器首选，取自产物 `book_cells(...).char`），`cell` 写页:列:格也行（命令会补册前缀）。
- 两路各 90 格左右一块分给子会话（744 格＝9 块×2 路，18 个子会话约 3 分钟）；子会话偶尔漏几条，合并后缺 idx 的格按未判处理。
- **`gate --require-machine` 必加**：不加时 744 格过闸 60（AI 字≠机器首选 43）。看图核 28 格 AI 字≠机器首选，约三成明显错（机器读的是刻形，文意给的是通行字）；其中 15 格是异体对（玳/瑇 那/郍 冒/冐…），放行会把刻形改成通行字，属码位口径，不该由文意定。加了之后过闸 17 格，都是 AI 字＝机器首选。
- 结论：这类格文意只能当「第二证据」确认机器读的，不能反过来改机器字；放行率 2.3%（17/744）。
