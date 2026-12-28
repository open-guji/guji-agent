---
step: 4a
applies_to: all
updated: 2026-12-26
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# `kind="confirm"` 事件的 `payload.v` 必须写 `"confirm"`，否则 `admit_cells` 静默跳过

- **现象（康熙 04 册 g4，2026-12-26）**：向中心库写入 75 条 `kind="confirm"` 事件时，误把 `payload.v` 写成汉字本身（如 `"諭"`），随后跑 `admit_cells --apply` 返回 `added: 0, skipped: 75, errors: []`，没有任何报错，但字形库一条未入。
- **根因**：`glyphdb_admit` 只认 `payload.v == "confirm"`，具体字形读 `payload.shape`（以及 `cell_key` 等字段）。
- **正确写法**：
  - `kind="confirm"`，`payload={"v": "confirm", "shape": ch, ...}`。
  - 入库后**务必核对** `added + updated` 数量，以及本地 `glyph.db` 与 `glyph_store/{exemplars,admissions}.jsonl` 双边落盘笔数，不要只看 `errors: []`。
