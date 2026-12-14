# 文意判字小批（书线自判）

**现在是 manager 一条龙命令 `guji text wenyi-batch`（dev 83f0b47 起，12-13～14 全唐文己已巳 117 格实跑）**：

1. 清单：`pending-stats` 的 `cells.tsv` 按 `wenyi` 列筛字组，逐格 `guji uid show <册> --cell <格> --json` 取 u，写 `cells.json`（`[{"vol","cell","u","machine","ref"}]`）。
2. `guji text wenyi-batch prep <目录> --cells cells.json --book-text <book-text>/Book/v/k/0/<书id>/default --cand 己已巳` → `blindA.txt`／`blindB.txt`（B 路打乱序）。两个 general-purpose 子会话各只读一个文件，各写 `outA.json`／`outB.json`。
3. `guji text wenyi-batch gate <目录> --cand 己已巳` → `gate.json`。实测 117 格只过 6 格（两路常「把握不高」或「两读皆通」），正常。
4. `guji text wenyi-batch finish <目录> --batch <批> --subclass A --model <名> --fetch`（先演练），再加 `--apply`：写 ctx_ruling（`--wenyi-2lu`）、confirm（落 `decisions/pending`）、全部格 ai_notes。
5. `GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD guji db sync --dry-run --only <finish 末尾打印的文件>`，看 local_changes、remote_changes 空，再去掉 `--dry-run`（不带 `--only` 的整库 sync 会被 auto 权限拦）。需要 manager ≥ 含 d1dce16（空 ws 修复）。
6. 读回：`https://www.openguji.com/api/pending?book=<书id>&vol=<册>`，放行格不在 `cells`、`live.ai` 增加。

`*.py` 是 12-13 前的手写脚本（通用化版，等价于上面命令，仅作 manager 版本太旧时的备用）；`*_tianyao_example.py` 是 12-09 天夭样例。
