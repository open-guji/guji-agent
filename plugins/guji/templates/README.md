
## ai-release/ai_release.py（MJ 12-09）
AI 放行一条龙：tsv（册、u、key、字、依据）→ 校验条目 open／格号未变／无人裁 → 按口径写 level=ai 事件（不写 source）→ 每条 `levels.settles_cell` 自测 → `db push --only` → `events route` → `pending-settle --apply --sync`。不加 `--apply` 只报。
- 12-10 加三道闸：`--gate 册=gate.json`（文意 release_gate 结果；闸判不是 release/both 的格拦下，除非 rows.tsv 加「口径」列写明凭据，如用户定的字组口径，凭据写进事件 note）；`--book-text <仓根>`（本书已用异体码位、此格写另一个的拦下，如本书用「黃」138 处而格写「黄」）；`--amend`（改正本线已放行格的字）。**放行一律带 `--gate` 和 `--book-text` 跑**：脉经 12-10 三批 232 格放行没带闸，闸外格没留口径、3 格写错码位，事后才查出。

## stage-a-report/阶段A报告模板.md（WYG 12-20 P0-G）
阶段 A 出口汇报模板：写死「切分类占比（P-SEG＋P-MISS）」与「全册已跑」覆盖行，数据来自 `guji pending-stats --cq-dir`、`guji pipeline seg audit`、`guji config lint`。

## cluster-judge/（CV0 12-23）
整簇判页：形近字、异体字要人标时的缺省页。先聚类、整簇选、可填字，带出页脚本和读回检查。见 [cluster-judge/README.md](cluster-judge/README.md)。
