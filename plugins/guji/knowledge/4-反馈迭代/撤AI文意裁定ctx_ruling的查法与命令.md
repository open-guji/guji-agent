---
step: 4a
applies_to: all
updated: 2026-12-04
source: GM3 撤 AI 文意裁定实操 12-04
---

# 撤一条 AI 文意裁定（ctx_ruling）：先查对库和册号写法

GM3 说「AI 判了某格要撤」时，裁定多半是 `kind=ctx_ruling`（`feedback/rulings/<批>.jsonl`，批名如 `llm-vis-…`），不是 `confirm`（`feedback/events/`）。

- 先查：`grep -rl '<册>:<页>:<列>:<格>' <数据目录>/feedback/` ，找出文件和 `payload.level`（要是 ai；human 不碰，须用户点头）。
- 册号写法：ctx_ruling 的册是不带 vol 的 `28`，窗口键/目标键是 `28:5:7:6`；殿本工作区 id 是 `siku-zongmu`（不是文本 id）。confirm 才是 `vol28:…` 形。
- 命令（先演练再 `--apply`，每次约 3–4 分钟，后台跑、文件接输出）：
  `python -m guji_manager.datastore.ruling_void --ws siku-zongmu --key 28:5:7:6 --char 序 --by <线> --reason "…"`
  演练看 `drop`（应为 2：本体＋`~u` 同源件）、`unmatched`、`human`；再加 `--apply`；`db pull` 后读回两份文件里该格已无。
- 撤了以后 book-text 里的字不会自己变：要等重放新产物或新人裁，collect 不改已有字。别自写人裁。
- 注意演练和实撤都慢，别用管道 tail 接前台输出（会超时转后台、读不到）。
