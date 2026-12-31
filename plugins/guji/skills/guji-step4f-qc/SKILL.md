---
name: guji-step4f-qc
description: GM4 4f 质量检查与归档：切分缺陷与坐标对账、字形库 u 覆盖、视觉聚类离群、参校对齐、元数据出口、门禁汇总，过了再归档（含中心库整本归档）。用户说"4f""质量检查""QC""check-gates""归档""archive-book""收尾"时用。
---

# GM4 4f　质量检查与归档

**这页是可直接照做的手册**。检查命令、指标与通过标准、归档分层和步骤全在 [4f 质量检查](../../knowledge/4-迭代/4f-质量检查.md)，这里只写顺序和停点。

## 入口

4a–4d 做完：待审归零（`guji pending-parity` 对得上），4c、4d 抽样过。

## 顺序

1. 五项只读检查：`python -m guji_manager.qc4f seg-defect／glyph-u／glyph-visual／ref-diff／index-meta`。
2. `check-gates` 汇总。退出码 1＝有 `fail` 项，修了再查，不归档。
3. 检查里发现的问题记进[问题前移清单](../../knowledge/4-迭代/问题前移清单.md)。
4. 归档：按 4f 页第五节分层处理，中心库整本归档按其中步骤做。

## 停点

- 删除、冻结这类不可逆动作要用户明确确认；R2 真删另列清单单独问。
- 严禁直连 D1 `/v1/sql` 写 `verdicts`、`glyph_instances`。
- 1.0 标准未定，不打 1.0。
