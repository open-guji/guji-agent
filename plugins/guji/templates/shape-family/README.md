# 形近字族：找数据→聚类定名→训练→登记（脚本与页模板）

全唐文隷隸𨽾 首例（2026-12-06）。流程说明见 [形近字族建库训练与聚类定名页](../../knowledge/2-自动化流程/形近字族建库训练与聚类定名页.md)。

| 文件 | 用途 |
|---|---|
| `family_flow.py` | 一条流水：`gold`（人裁事件取金标）、`scan`（全书挖候选）、`outsiders`、`crops`、`cluster`（出聚类定名页 items）、`train`（K 类＋他，按册留出）、`clf`（重建 pair_clf）、`report`、`emit`、`register`。书仓里放 `tools/shape_family/`，spec 放 `families/<族>.yaml` |
| `splitval.py` | 聚类定名后验收：`val`＝每字最远点采样 30 格（每册 ≤2）作验证集、其余训练；`k30`＝每类 k-center 30 格训练、其余测试。只读 |
| `apply_scan.py` | 最终模型扫全书候选，出 高把握「未放行／与现判不同／现判组外／同」清单，交 3a 两路文意放行。只读 |
| `sample_cands.py` | 候选压缩（待审格全留、未放行/少数字优先、其余等距抽样，≤cap），读 pending-stats 的 cells.tsv |
| `merge_pages.py` | 多族 items.json 合并成一页（簇 key 加族前缀、label 加【组名】、出 keymap），一批点完 |
| `push_chain.sh` | 推库一条链：pull→放回事件→register→push 带重试，防 StaleBase；推后 dry-run 读回 |
| `li.example.yaml` | spec 样例（族内字、弃权类、候选分数门槛、组外陪衬字） |
| `group_decide.tpl.html.ref` | 聚类定名页的页模板（guji-manager 页型 `pair_whitelist` ≥1.3.3 的模板副本，仅作参考；真源在 guji-manager `guji_manager/review_pages/templates/`） |

出页：`guji-manager review-pages build pair_whitelist --items items.json --book <书id> --out page.html --per-page 3`，发布后要 `declare_capabilities {db:{},user:{}}`。
依赖 guji-manager 含「每组自带 options」（#1970）和「点格剔除」（#1979）。

**12-07 速通口径（cluster/ingest 新参数）**：`cluster` 缺省 k≈n/40（`CL_SIZE` 环境变量或 spec `cluster_size`）、每簇展示 12 格（8 近类心＋4 离群，spec `cluster_max_tiles`／`cluster_tail`）；`--first N` 首批只出 N 簇（spec `minor` 里少数字的簇优先）；spec `pre: <主字>` 预选主字；`--round 2 --no-pre` 只聚未标格、不预选，找少数字；`ingest --map cl_mapr2.json --append` 多轮累加，`--none-as-other` 把「都不是本族字」的簇并进他类训练（不写事件）。整套步骤见 skill guji-step2d-near-groups `references/fast-track.md`。

## 云端跑通的坑（汉书02 12-09/10）
- cv 的 `sim_model` 要指 manager 包里的 `models/glyph_sim_wyg/model.pt`：`GUJI_CV_ROOT=<manager site-packages>`。
- `family_flow scan` 读 `products/<册>/seed_admit/`，新包叫 `char_decide`，要包一层 `{"seed_admit": …}` 拷过去。
- `publish_files` 不收 /tmp 下的文件，拷到 /home/user；页文件补 DOCTYPE 与 `claude:search`；`declare_capabilities` 的 base_version 取发布返回的 version。
- 点完读回：`db_list` 集合 `review_pair`，id `i_类NN`，字段 pick／out；`family_flow ingest --picks picks.json --outs outs.json`。人裁事件只对「点选与现行产物不同或现待审」的格写（level=human，by 点按钮的人，channel=console，shape，目标带 u），不对已同字放行的格写。
- 样本全来自单书、一种刻形或刻形肉眼可分时，点簇定名即可，不必再训练分类器。
