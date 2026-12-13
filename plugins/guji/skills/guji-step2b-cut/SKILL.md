---
name: guji-step2b-cut
description: 第二步 2b 切分（含对位、页钉位）的做法：切分硬闸、seg check／gate／premain、钉子与重切、人裁切线与整列抽查页、盲标验收、待审里 seg_defect 怎么核。用户说"切分错""并格""劈字""整列错位""seg check""钉子""重切""切分闸""切分未定""col_exact""环墨""bleed""alt_cols""切分复核""盲标验收"时用。一轮怎么走用 guji-iterate；形近字用 guji-step2d-near-groups；入库用 guji-step2c-glyphlib。
---

# 2b 切分（含对位、页钉位）

只写顺序、判断和入口；命令参数现查（`guji pipeline seg -h`）。总图见 [第二步主流程](../../knowledge/2-自动化流程/主流程.md)，一轮动作见 `guji-iterate` 的 rounds。**切分最先清**：一动，格号、刻例、人裁锚都要迁。

## 顺序

1. **先量**：每轮收轮检查的 `seg check`／`gate`／`premain` 结论（现在在跑单收尾自动做）；待审里 S01–S04、对位类先看分层。
2. **看图定根因**，不看缩略图下结论：叠图坐标是右上原点（x 是离右缘的距离，叠框用 W−x），先拿一张正常页验证画法。整列对不上先看图，常是机器少读字或夹注列行数多，不急着出订正表。
3. **修法由便宜到贵**：公用算法（CV2）→ 书级代码 `k` → 书层配置数值 → 单页单列钉子（`guji seg pin`，号是列内顺序号，不是 slot 号）。个别格不改算法参数。
4. **出任何人看的页之前过切分硬闸**：整册 `col_exact ≥ 0.95`、钉列 `pinned_exact = 100%`、`seg check` 全处置、≥1 倍逐格复核（`seg hardgate --record`）。
5. **标 main 只要不回退**（不要求清零）：`seg gate` 挡回退和新整页错，已知未清列进 `切分未定.tsv`，下游先跳过。

## 待审里 seg_defect 怎么核

- **校准只信人核**：脉经 12-12 抽 12 格，AI 读图判「一半误报」，人核 11/12 确有切分错；标签准，不因 AI 看图收紧判据。
- 常见真因：evict_review（库撤例）、并格（扁字误报要看 `wide_pair`）、bleed（邻字笔画跨格）、框偏／条带（环墨只能打旗，宽高比不能单独标）。
- `char_decide.alt_cols` 列用备选切分，按格号取框要走 `alt_cut.pick_columns`，不要并成一张表按号查。
- 重切后老待审条目与库例图：`guji pending remap`、`guji glyph-db ncc-check`，一键清单见下表 `recut_remap_plan.sh`。

## 脚本与页（都有，按用途挑）

| 要做什么 | 用什么 |
|---|---|
| 一条命令快筛、闸、标 main 前硬检查 | `guji pipeline seg check／gate／premain／align-gate／hardgate／pins-stale／pins-lint／ruler`；重切前 `guji recut-precheck` |
| 无金标册盲标验收 | `templates/blind-cut/`（口径见 knowledge 新书切分验收口径） |
| 整列抽查样本 | `templates/col-check/mk_colcheck.py` → `guji review-pages build col_check`（[用法](../../knowledge/1-新书启动/切分验收抽查页col_check-用法.md)） |
| 界线提示、版面出口自检 | `templates/border-hints/`、`templates/exit-check/` |
| 待审按页体检 | `templates/page-scan/`、`templates/pending-triage/` |
| 框偏／条带／噪点格环墨扫描（只打旗，不进 gate） | `templates/ring-ink-scan/ring_ink_scan.py`（候选清单后看图，真错再 `guji seg pin`） |
| 重切后老待审条目与键漂清单（只读） | `scripts/recut_remap_plan.sh`（再 `guji pending remap --apply`；脉经第 2 册实跑通过，册号用标准名如 `2`） |
| 人看的页（Artifact） | `review-pages build` 的 `seg_cause`（切分归因）、`seg_cut`（人裁切线）、`col_check`、`cut_check`、`glyph_quality`、`frame_shape`；页一律用模板库出，不手写 HTML |

## 经验页

[切分复核钉子与重切](../../knowledge/2-自动化流程/特殊情况/切分复核钉子与重切.md)、[切分快筛](../../knowledge/2-自动化流程/特殊情况/切分快筛.md)、[实战经验-2b](../../knowledge/2-自动化流程/特殊情况/实战经验-2b-切分.md)、[界行追踪](../../knowledge/2-自动化流程/特殊情况/界行追踪vline_track的A-B经验.md)、[常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md) 2b 节。

## 要问用户

切分问题系统性、要改公用算法：报 CV2，不自己改共用代码。其余流程内的事直接做，做完报一行。
