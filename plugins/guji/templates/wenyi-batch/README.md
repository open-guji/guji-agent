# 文意判字小批（书线自判）脚本

通用版（12-13 全唐文 jys 58 格实跑，全流程约 40 分钟，其中等 db pull 约 25 分钟）：

1. 清单：`pending-stats` 的 `cells.tsv` 筛字组（`wenyi` 列），逐格 `guji uid show <册> --cell <格> --json` 取 u，写 `cells.json`。
2. `ctx.py` 出 `blindA.txt`／`blindB.txt`；两个 general-purpose 子会话各只读一个文件、各写 `outA.json`／`outB.json`（提示词在 ctx.py 里，不给机器字与整理本字）。
3. `gate.py` 汇总 → `gate.json`。**实测 58 格只过 3 格**：两路常「把握不够高」或「两读皆通」，属正常。
4. `guji text ctx-ruling write --cells x.tsv --products <目录> --fetch --batch <批> --subclass A --model <名>`（先 `--dry-run`）。tsv 第 4 列后要带「看图字」（填第二路的字）才不报「只有一路判断」，见经验页。
5. `mkconfirm.py <批> gate.json --apply`：写 confirm。**单字 confirm 现落 `decisions/pending/`（text_decision），不再进 events**；manager ≥ 含 d1dce16 的 dev 才能推（旧版报「ws 无效」）。加载全事件库约 2 分钟。
6. `mknotes.py` → 逐册 `tools/dianjiao/write_notes.py … --level L2 --model <名> --batch <批>`；放行册另加 `--release-batch <批>-confirm`。
7. `GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD guji db sync --only <rulings 文件> <notes 文件…>`（先 `--dry-run`；不带 `--only` 的整库 sync 会被 auto 权限拦）。
8. 读回：`https://www.openguji.com/api/pending?book=<书id>&vol=<册>` 放行格已不在 `cells`、`live.ai` 增加。

`*_tianyao_example.py` 是 12-09 天夭 52 格的原样例（写死了字组与路径），仅供对照。
