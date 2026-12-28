---
step: 4a
applies_to: all
updated: 2026-12-23
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# guji decision push --dry-run 在 manager 0.8.106 之前会真推（2026-12-23）
- **现象**：manager v0.8.26 到 v0.8.105 里，`guji decision push --dry-run` 没把 dry_run 传下去，所以会真写进中心库。12-17 以来有线拿它当干跑用。
- **怎么办**：干跑一律用 manager ≥0.8.106（GM2 已修）。0.8.106 之前跑过这条「干跑」的线，要只读核中心库：按 ingested_at 把各批列出来，看有没有本来不打算推的批进了库。
- 核的时候别只按 ts 筛。补写的行保留原 ts，要按 ingested_at 查才查得全。
- 查到误推先别撤：撤裁定可能让更早的批量行顶上来、改到正文，得先模拟读口；批量撤要用户点头。
