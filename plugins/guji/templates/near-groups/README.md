# 形近字组：待审格归类脚本

| 文件 | 用途 |
|---|---|
| `pending_near_scan.py` | 读网站公开待审接口＋cv 登记表（`near_groups/v2.json`、`wenyi.json`）＋字关系表与字体／IDS 形近表，把每格争的字对分成 R1／R2／RW（已登记）、U1／U2／U3（未登记）、F（假形近），按字对汇总。只读，不要令牌 |

用法与分类含义见脚本头注释、skill [guji-near-groups](../../skills/guji-near-groups/SKILL.md) 的 `references/classify.md`，GM4 用法见 [形近字组：从待审格分析](../../knowledge/4-反馈迭代/形近字组-从待审格分析.md)。
