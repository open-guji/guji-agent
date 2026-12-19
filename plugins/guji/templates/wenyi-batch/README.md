# 文意判字小批（书线自判）

**现在是 manager 一条龙命令 `guji text wenyi-batch`（dev 83f0b47 起，12-13～14 全唐文己已巳 117 格实跑）**：

1. 清单：`pending-stats` 的 `cells.tsv` 按 `wenyi` 列筛字组，逐格 `guji uid show <册> --cell <格> --json` 取 u，写 `cells.json`（`[{"vol","cell","u","machine","ref"}]`）。
2. `guji text wenyi-batch prep <目录> --cells cells.json --book-text <book-text>/Book/v/k/0/<书id>/default --cand 己已巳` → `blindA.txt`／`blindB.txt`（B 路打乱序）。两个 general-purpose 子会话各只读一个文件，各写 `outA.json`／`outB.json`。
3. `guji text wenyi-batch gate <目录> --cand 己已巳` → `gate.json`。实测 117 格只过 6 格（两路常「把握不高」或「两读皆通」），正常。
4. `guji text wenyi-batch finish <目录> --batch <批> --subclass A --model <名> --fetch`（先演练），再加 `--apply`：写 ctx_ruling（`--wenyi-2lu`）、confirm（落 `decisions/pending`）、全部格 ai_notes。
5. `GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD guji db sync --dry-run --only <finish 末尾打印的文件>`，看 local_changes、remote_changes 空，再去掉 `--dry-run`（不带 `--only` 的整库 sync 会被 auto 权限拦）。需要 manager ≥ 含 d1dce16（空 ws 修复）。
6. 读回：`https://www.openguji.com/api/pending?book=<书id>&vol=<册>`，放行格不在 `cells`、`live.ai` 增加。

`*.py` 是 12-13 前的手写脚本（通用化版，等价于上面命令，仅作 manager 版本太旧时的备用）；`*_tianyao_example.py` 是 12-09 天夭样例。

## 参校缺字格（R01 ref_lacuna／R02 ref_absent）：开放填字（QTW 12-14 试跑，744 格；已作废）

**【12-19 作废】开放填字已停用**：Sheldon 令 AI 判字只在登记的形近组里选，不让 AI 自己认字；`prep` 无候选的格会被跳过（不判、留网站人审）。下面是 12-14 的历史试跑记录，仅供参考，不要再照做。

- 这类格没有固定字组：`prep` 不给 `--cand`＝开放填字（只依文意填一个字）；清单 cells.json 要带 `machine`（机器首选，取自产物 `book_cells(...).char`），`cell` 写页:列:格也行（命令会补册前缀）。
- 两路各 90 格左右一块分给子会话（744 格＝9 块×2 路，18 个子会话约 3 分钟）；子会话偶尔漏几条，合并后缺 idx 的格按未判处理。
- **`gate --require-machine` 必加**：不加时 744 格过闸 60（AI字≠机器首选 43）。看图核 28 格 AI字≠机器首选，约三成明显错（图上是 臟／惟／虎→澗 等，机器读的是刻形，文意给的是通行字）；其中 15 格是异体对（玳/瑇 那/郍 冒/冐…），放行会把刻形改成通行字，属码位口径，不该由文意定。加了之后过闸 17 格，都是 AI字＝机器首选。
- 结论：这类格文意只能当「第二证据」确认机器读的，不能反过来改机器字。放行率 2.3%（17/744）。
