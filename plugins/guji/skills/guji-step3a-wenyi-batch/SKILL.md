---
name: guji-step3a-wenyi-batch
description: 一小批待审格按文意判字（天夭、未末、日曰、己已巳、戍戌等刻形分不开的字组）：两个独立子会话盲判、过放行闸、写 confirm 和 ai_notes、推库。用户或 GM 线说"按文意判这批格""天夭""混用字这 N 格""交给你判""两路文意放行"时用；书线自己做，不转 GM3。
---

# 小批待审格按文意判（书线自己做）

做法和全部坑见 knowledge：[小批待审格按文意自判](../../knowledge/3-文意与知识/小批待审格按文意自判-书线自己做.md)。口径细则读 manager `doc/3-文意与知识/AI放行规则.md`（会变，别抄）。脚本样板见 [templates/wenyi-batch](../../templates/wenyi-batch/)。

顺序：取清单（册、u、机器首选、整理本字）→ 从 book-text 取前后各 25 字并遮格 → 两个独立子会话只看文意盲判（不给机器字、不联网；B 路别用倒序）→ 两路同字且都高把握、非专名、过硬拦项就进放行（用户 12-13：高置信即放，不要求字＝机器首选或整理本字；中置信 ≥1、低置信 ≥2 个其他证据） → `ctx-ruling write`（先 dry-run）→ 放行格写 `kind=confirm`（level=ai）→ 52 格全写 ai_notes → `db sync --dry-run` 后推库 → 读回待审数、复读抽查。

红线：有人裁的格不动；人名地名书名里的混用字不放行；AI 不再看图（用户 12-13），字与机器首选、整理本都不同的高置信格也放，放后抽查；撤销走 `ruling_void --kind confirm --batch`。碰到本文没写的问题，反馈 GM3。 中档放宽（己已巳、千干于、予子于，裁定带 mid_relax）与二选一盲读（pick2 不放）见 knowledge「AI放行口径与留痕」末节。

大套书（50 册以上）按分档推进：本批属 G 类，档内不升版，收尾给人裁归因／单边倒对表并记五个数，重复出现的字组登记前移，见 knowledge「小批待审格按文意自判」末节与「大套书分档推进与4a闭环」。

## 不等批准、产出给 sheldon 审的页（12-09 定）

放行、写 confirm、写 ai_notes、推库、撤自己这批的 AI 事件，都属流程内，直接做，事后一行报数（批次名、格数、放行/留审各几格、怎么撤），**不挂卡、不等 Book**。拿不准的格留网站待审，不聊天里问。需要 sheldon 过目时，不贴文字清单：用 `templates/review-page-ctx/ctx_strips.py` 出带遮格上下文条的审阅页，套 Book 标注页标准格式（见 knowledge 4-反馈迭代「Book标注队列与标注页标准格式」），发布成 artifact 链接交审。脚本取数出图失败时自己改脚本、把改动与坑写回 `templates/wenyi-batch/` 和本 skill，不转 GM3。

## 异义字对与混用字的批量多数票（12-15，用户 12-14 PST 定）

形近字组里**所有异义字对与混用字**的待审格，不必逐批两路：按[形近字组总览](../../knowledge/形近字组总览.md)第五节走**三路独立盲判多数票**（正序／候选倒序／乱序各一路，AI 不看图），manager `python -m guji_manager.feedback.majority` 写**普通 AI 放行 confirm**（缺省放行，不再写低置信档；`--low-conf` 才写旧档）。取格、出材料、汇总用 `templates/near-groups/majority_pipeline.py`（scan／prep／agg）。条件：≥3 次独立判断、≥2/3 同字、授权组（代码 `GROUPS`，新组要用户点名）、搭配硬检查不矛盾、任一路判人名地名的格不写。撤销：`ruling_void --kind confirm --batch <批>`。

