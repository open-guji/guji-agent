
## ai-release/ai_release.py（MJ 12-09）
AI 放行一条龙：tsv（册、u、key、字、依据）→ 校验条目 open／格号未变／无人裁 → 按口径写 level=ai 事件（不写 source）→ 每条 `levels.settles_cell` 自测 → `db push --only` → `events route` → `pending-settle --apply --sync`。不加 `--apply` 只报。
