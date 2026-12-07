---
step: 2d
applies_to: 0.7.x
updated: 2026-12-07
source: QTW 全唐文寇𡨥 guji family cluster 真跑（001–120）
---

## `guji family cluster` 真跑前的两样前置（QTW 12-07 踩）

- **要先取全各册的产物包，且含 `cell_shrink`**：`guji products pack fetch <册>` 只取 seed_admit／glyph_match 时，scan 能过、crops 阶段会因没有字框报 `need at least one array to stack`。001–120 都要取。manager 新版起跑前会查并提示。
- **venv 要装 scikit-learn（以及 torch）**：缺 sklearn 时到 cluster 阶段才 `ModuleNotFoundError`。`pip install 'guji-manager[family]'`；新版缺依赖直接 exit 4。
- 日志里「发布到 COS」只是提示语：`cluster` 本机生成 `clusters.json`＋`png/`，不发布；发页方在 `name-page` 之后另传。
- 寇𡨥真跑量级（001–120）：金标 457 格、候选 1051 格，聚 88 类（最大 34 格），无 u 不上页 0 格。
