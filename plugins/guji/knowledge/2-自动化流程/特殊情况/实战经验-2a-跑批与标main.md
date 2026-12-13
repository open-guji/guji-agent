---
step: 2a
applies_to: 0.7.x
updated: 2026-12-13
source: wiki/自动化流程/第二步实战经验.md@dev；2026-12-13 交单命令改 guji pipeline job（submit-round、precheck 册名并存检查）
---

# 2a 跑批与标 main（史记、全唐文）

> 属[第二步实战经验](../第二步实战经验.md)。交单命令与 spec 写法以[重跑需求与执行规范](https://github.com/open-guji/guji-manager/blob/dev/wiki/自动化流程/重跑需求与执行规范.md)为准；交单前检查（precheck 等）见[常见坑](常见坑.md)。史记 r33–r42 的逐条经历、一份完整跑批清单和脚本在 [../案例/史记-第二步材料/](../../案例/史记-第二步材料)，这里只留通用做法。

- **自己直接交单**：先 `guji pipeline job precheck`（逐册核生效的钉子，**同时查册名并存**：册 yaml 里数值相同（02 与 2）又互无 `aliases` 的两个册名，报错退出 1；是同一册就在现名册 yaml 写 `aliases`，也可 `guji uid check-vol` 手查），再交。整轮用 `guji pipeline job submit-round --book-id <书> --vols … --cv … --why …`：缺省干跑，`--go` 才真交；`--pin X.Y.Z` 钉死执行机的 manager 版本（评测、重标要可复现时用）；`--ledger <tsv>` 把「册、种类、单号、时间」记下来。单册用 `guji pipeline job submit <spec.json> [--dry-run]`，spec 放书仓 `jobs/rN/<册>.json`，`why` 写全 cv / k / g 版本、中心库 rev 下限、base 包、起跑步骤、出包后要核什么。`--book-id` 一律显式给，缺省不再指向殿本。
- **版本钉法**：cv 钉发版 tag；书级代码 k 写 book_defaults 的 `code:`；字形库 g 写各册 yaml 的 `glyph_pin`；新开关放在它原有的位置，不另加单书开关。
- **起跑步骤取受影响的最早一步**：改字形库/对位参数/人裁 → `glyph_match`；改切分钉子/行切 → `row_segment` 且整册重跑；改清格 → `cell_shrink`。
- **base 写带 job 号的包标签**，防止基线漂移。
- **缓存**：升 cv、换 k 都要清 `cache/<册>/{column_image,column_raw,char_patch}`（cv <0.7.7 的 #1414 会让再生字块丢偏旁）；用缓存字块出的图只当参考，改字盲读用原图按 `bbox_page` 裁。
- **比对口径（图为准）**：逐格对 main 分改字/新放行/新退回，另看格数、人裁有无丢、绑定丢失数；盲读拼图只标格号不给字；抽清格固定种子 30 格看有无伤字。
- **标 main 条件**：改错 ≤ 改对；没有新「原对现错」；清格无伤字。与 main 逐格一致的册不重标（对位等中间产物变了则十册都标，好让版本统一）。标完通知 Console（标签、cv、书仓检出、是否清缓存）、Jira、台账。
- **通知与兜底**：任务库收尾通知按 `GUJI_JOBS_WHO` 去花名册找人，名字不在花名册会 404 并静默放弃（史记 r33–r41 就是如此）。花名册名字须英文开头，用 `process/register.py` 登记；并且**每次交单后用 `send_later` 定 60–90 分钟兜底检查**，到点或收到通知就接着取包、比对、标 main、交下一轮，不空等。
- **推库纪律**（全唐文 11-02、史记 11-10 两次字形库被覆盖）：没有全量字形库的机器绝不推字形；交单到出包之间不推；StaleBase 先 tar 备份本地改动再 `pull --force`，逐文件合并别人改过的行，不覆盖。
- **交单前核字形指纹**（全唐文 r9）：核 `borrowed_instances`（借库期）与包名字形指纹；执行机「备过就跳过准备」会复用旧字形库。
- **执行机失联**（日志「worker 失联，次数用完」）与产物无关，用同一份 spec 重交。

## 相关

- 新 k 合回书仓 main 必须等本轮所有单跑完（执行机只跟书仓 origin/main，单子钉不了书仓 ref）：史记 r59 的教训见案例材料。
- [逐轮降人审的节奏（殿本做法）](逐轮降人审的节奏-殿本做法.md)：一轮的节奏、分流与停止。
