---
name: guji-wenyi-batch
description: 一小批待审格按文意判字（天夭、未末、日曰、己已巳、戍戌等刻形分不开的字组）：两个独立子会话盲判、过放行闸、写 confirm 和 ai_notes、推库。用户或 GM 线说"按文意判这批格""天夭""混用字这 N 格""交给你判""两路文意放行"时用；书线自己做，不转 GM3。
---

# 小批待审格按文意判（书线自己做）

做法和全部坑见 knowledge：[小批待审格按文意自判](../../knowledge/3-文意与知识/小批待审格按文意自判-书线自己做.md)。口径细则读 manager `doc/3-文意与知识/AI放行规则.md`（会变，别抄）。脚本样板见 [templates/wenyi-batch](../../templates/wenyi-batch/)。

顺序：取清单（册、u、机器首选、整理本字）→ 从 book-text 取前后各 25 字并遮格 → 两个独立子会话只看文意盲判（不给机器字、不联网；B 路别用倒序）→ 两路同字且都高把握、非专名、字＝机器首选或整理本字才进放行 → `ctx-ruling write`（先 dry-run）→ 放行格写 `kind=confirm`（level=ai）→ 52 格全写 ai_notes → `db sync --dry-run` 后推库 → 读回待审数、复读抽查。

红线：有人裁的格不动；人名地名书名里的混用字不放行；G 档（字与机器首选、整理本都不同）须看图；大模型盲看图对形近字不可靠，不当第二路；撤销走 `ruling_void --kind confirm --batch`。碰到本文没写的问题，反馈 GM3。
