---
name: code-equiv一键核对-1209
description: 别线 PR 请核「缺省关逐字节同」时直接跑脚本，不等批准；环境与坑一次写全
step: 2a
applies_to: all
updated: 2026-12-10
source: Sheldon 12-09，经 Book
---
**规矩（Sheldon 12-09，经 Book）**：流程内的事不需要批准。别线（CV2/CV3/书线）请 CV4 核「结果不变」的 code_equiv，属流程内，收到就核，核完把登记行贴 PR 评论并 send.py 告对方；不等 CV0/GM2，也不为手工搭环境停住。

**一条命令**：`plugins/guji/scripts/code_equiv_oneclick.sh`（参数见脚本头）。它顺序做：取令牌 → cv `bootstrap_cloud.sh`（装 torch CPU 版）→ 每书独立 GUJI_DATA_HOME → `guji db pull -w . --no-rebuild --no-glyph --exclude run`（约 5–7 分钟）→ `guji model fetch` → `products pack fetch`＋`source pull` → 可选补跑上游 → `scripts/code_equiv.py check`。全同退出 0 并提示登记行；任何一页不同退出 1，不登记。

**选册选页**
- 缺省关的开关，必须挑「没开该开关」的册；史記经组 wenyuange@9 起已开 cell_quality，全唐文 060 起册约 60 个开着，不能当「关着」的册（031–059 关着）。
- 页挑杂：夹注／印章／空白格都要有；殿本 04 夹注页少，按 jiazhu 键数取前 12；史記 02/15/19 册各 1–8 页。

**坑**
- 老包缺上游（如 `column_image`）：用 `--backfill column_band,column_end,column_geometry,row_segment` 补跑；缺 torch 会因 cellq_v2 拒跑。
- 书仓别搞混：殿本四库总目＝`guji-workspace/96mid1ogzk-si-ku-zong-mu`（ws siku-zongmu），`988mhdsvsz` 是康熙字典；史記仓是 open-guji/open-guji-cv 之外另有书仓，cv 仓才是 open-guji/open-guji-cv。
- `check` 打印的 old 是登记链换算后的哈希，不等于 `hash --rev` 直接值；登记行 old 与 check 打印一致即对。
- 工作区仓无 books/，必须先 db pull；GUJI_DATA_HOME 每书分开。
- `check_fp_change --base` 在 dev 上可能仍报 cell_shrink/char_decide 等指纹变，发版前提醒 CV0 核，不算本次核对失败。

**状态**：脚本 12-09 由 CV4 按 12-05～12-09 四次手工核对（#2661 #2682 #2736 #2790）的步骤整理，首次完整实跑尚待下一次请求，跑时若有坑直接改脚本与本文。
