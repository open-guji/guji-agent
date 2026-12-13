---
step: 2a, 4a
applies_to: all
updated: 2026-12-13
source: 2026-12-13 合并旧二页：改缺省或判定改动致产物过期-不等排期的做法（CV2 12-09 回 Book）、code-equiv一键核对-1209（用户 12-09 经 Book）；开发侧约定，非第四步流程本身
---

# 改缺省与 code-equiv 核对（开发侧）

规矩（用户 12-09）：流程内的事不需要批准、别干等。别线请核「结果不变」的 code_equiv，收到就核，核完把登记行贴 PR 评论并 `send.py` 告对方；不等 CV0／GM2，也不为手工搭环境停住。

## 改缺省或判定会让产物过期时

1. **关着逐字节不变**：新逻辑先做成参数／开关，缺省＝旧行为，指纹不变，可立即 commit 进 dev。
2. **要改缺省**：先用 cut-bench（或各书 bench）跑前后对比，出差异摘要＋翻转列清单；翻转里变坏 0（或每条变坏列点名看图）。
3. 过期影响＝「已出 v0.1 的册显示过期」，口径已定（12-05）：**出过 v0.1 的册只标过期，不重跑、不 `rerun --stale`**；未出 v0.1 的册本来就要随下一版重跑。所以「会让产物过期」不构成等待理由。
4. cv 改动直接 commit 推 dev（commit 前三项：本机全套、fp-change 绿、`check_rc_target.py`），commit 前 `send.py CV0`／`GM2` 知会一句，不等回复，随下一个 cv PATCH 发版。
5. 仍要问用户的只有：牵涉判定算法或阈值、bench 变坏>0 又无法用书层配置消解的；发决策卡附翻转清单，同时继续做别的。
6. 书间差异用书层／册层 yaml 区分，不因某一本书不想动而不转缺省。
7. 影响面脚本：cv `scripts/stale_impact.py --base origin/dev --head HEAD [--books books.tsv]`，列指纹变了的步和下游过期步，给 books.tsv 再分出「只标过期」与「随下一版重跑」的册。

## code-equiv 一条命令

`plugins/guji/scripts/code_equiv_oneclick.sh`（参数见脚本头）：取令牌 → cv `bootstrap_cloud.sh`（装 torch CPU 版）→ 每书独立 `GUJI_DATA_HOME` → `guji db pull -w . --no-rebuild --no-glyph --exclude run`（约 5–7 分钟）→ `guji model fetch` → `products pack fetch`＋`source pull` → 可选补跑上游 → `scripts/code_equiv.py check`。

- **选册选页**：缺省关的开关必须挑「没开该开关」的册（史記经组 wenyuange@9 起已开 cell_quality，全唐文 060 起约 60 册开着）；页要杂：夹注／印章／空白格都要有。
- 老包缺上游（如 `column_image`）：`--backfill column_band,column_end,column_geometry,row_segment`；缺 torch 会因 cellq_v2 拒跑。
- 书仓别搞混：殿本四库总目＝`guji-workspace/96mid1ogzk-si-ku-zong-mu`（ws siku-zongmu）；工作区仓无 `books/`，必须先 `db pull`，`GUJI_DATA_HOME` 每书分开。
- `check` 打印的 old 是登记链换算后的哈希，不等于 `hash --rev` 直接值；登记行 old 与 check 打印一致即对。
- `check_fp_change --base` 在 dev 上可能仍报 cell_shrink／char_decide 等指纹变，发版前提醒 CV0 核，不算本次核对失败。
