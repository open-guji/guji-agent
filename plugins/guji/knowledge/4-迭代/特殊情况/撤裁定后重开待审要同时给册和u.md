---
step: 4a
applies_to: all
updated: 2026-12-28
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# 撤裁定后重开待审：必须同时给册和 u，不能只按 u 找卡

**坑（2026-12-23，GM4）**：撤了一批 AI 裁定后，要把被它关掉的待审卡重开。脚本只按 u 在整个工作区里找卡，
可 **u 是每册自己编号的**（全唐文、脉经、汉书等多册书同一个 u 会出现在不同册），结果 43 张里有 31 张开到了别册的格上，
那些格本来是别册人裁已结案的，被误开成待审。发现得早（没人点票），按各自原结案事件重新 `pending resolve` 恢复了。

**做法**：
- 找卡一律用「册＋u」或「册＋格号再核 u」，查中心库 `pending_live` 要带 `vol=<册>`；`text_decision` 要带 `book=<册>`。
  `u_void` 文件里每行有 `book`、`key`、`u`，三个一起用。
- 重开用 `guji pending add <册> <格号> --recheck --from-void --expect-u <格号>=<u>`：缺 `--expect-u` 或 u 与现行身份账不等就拒开（manager ec62b6fd 起）。
- 读 `u_void` 文件同一 id 要取**最后一行**，`kind=u_unvoid` 的是已救回的裁定，不算撤。
- 重开前先出干跑表，每本抽几格看卡的册、格、图是否对得上；推库后读回。
- 字块图要先把原图拉到 `data_full/<册>`（`guji source pull <册> --to data_full/<册>`）、再 `products pack fetch <册>`、再 `cache warm --book <册> --pages …`，不然候选字永远算不出来，空候选会被推库闸拒。
