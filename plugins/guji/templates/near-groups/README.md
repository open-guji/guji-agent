# 形近字组：待审格归类脚本

| 文件 | 用途 |
|---|---|
| `pending_near_scan.py` | 读网站公开待审接口＋cv 登记表（`near_groups/v2.json`、`wenyi.json`）＋字关系表与字体／IDS 形近表，把每格争的字对分成 R1／R2／RW（已登记）、U1／U2／U3（未登记）、F（假形近），按字对汇总。只读，不要令牌 |

用法与分类含义见脚本头注释、skill [guji-step2d-near-groups](../../skills/guji-step2d-near-groups/SKILL.md) 的 `references/classify.md`，GM4 用法见 [形近字组：从待审格分析](../../knowledge/4-反馈迭代/形近字组-从待审格分析.md)。

**上站前用法**：`--cells <cells.tsv>`（来自 `guji pipeline round-check` 的 `pending_cells` 或 `guji feedback pending-stats`，用 `ref`、`top` 两列当争的字对）加 `--min-cells 5`，另出 `fix_by_pair.tsv`＝同一字对不少于 5 格的清单。没有库分与 AI 列，R1／R2／RW 可信，U／F 只作参考。只读本地文件，不连库、不要令牌。

**补 u**：`pending-stats` 的 cells.tsv 只有「页:列:格」没有 u。`cells_u.py cells.tsv <待审条目目录> out.tsv` 按 `guji db pull --only feedback/lists/pending/<书>/` 拉下的条目表补 册、u 两列，输出可直接喂 `guji text crops`、写事件。网站接口被限流（云端常见 429）时 `pending_near_scan.py --book` 现在会报警并 exit 2，不再静默出 0 格。
