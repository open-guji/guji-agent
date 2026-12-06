# 形近字族：找数据→聚类定名→训练→登记（脚本与页模板）

全唐文隷隸𨽾 首例（2026-12-06）。流程说明见 [形近字族建库训练与聚类定名页](../../knowledge/2-自动化流程/形近字族建库训练与聚类定名页.md)。

| 文件 | 用途 |
|---|---|
| `family_flow.py` | 一条流水：`gold`（人裁事件取金标）、`scan`（全书挖候选）、`outsiders`、`crops`、`cluster`（出聚类定名页 items）、`train`（K 类＋他，按册留出）、`clf`（重建 pair_clf）、`report`、`emit`、`register`。书仓里放 `tools/shape_family/`，spec 放 `families/<族>.yaml` |
| `li.example.yaml` | spec 样例（族内字、弃权类、候选分数门槛、组外陪衬字） |
| `group_decide.tpl.html.ref` | 聚类定名页的页模板（guji-manager 页型 `pair_whitelist` ≥1.3.3 的模板副本，仅作参考；真源在 guji-manager `guji_manager/review_pages/templates/`） |

出页：`guji-manager review-pages build pair_whitelist --items items.json --book <书id> --out page.html --per-page 3`，发布后要 `declare_capabilities {db:{},user:{}}`。
依赖 guji-manager 含「每组自带 options」（#1970）和「点格剔除」（#1979）。
