---
step: 2b, 4a
applies_to: 0.8.x
updated: 2026-12-14
source: 2026-12-14 GM4 答后汉书线「旗列 AI 全看全修后写什么 AI 级事件」：核 manager v0.8.2 的 seg_hardgate／seg_premain／seg check 与新书切分验收口径；没有「列级 AI 事件」命令
---

# 机检旗列（seg check）AI 看图核过之后，怎么留痕

**结论：没有「给整列写 AI 级事件」的命令，也不要自造事件种类。** 列级「已核」靠三样现有东西，各管一件事。

| 要留的 | 用什么 | 格式 |
|---|---|---|
| 这列看过、框是对的，不挡出页 | **放行清单**（`--allow`，`seg premain`、`seg hardgate` 共用） | TSV，无表头，每行 `册<TAB>页<TAB>列`（页、列可写 `*`），可加第 4 列写理由；`#` 开头是注释。册号要和 seg check 报告里的册号写法完全一致（代码按字符串比较，`hardgate` 另认 `vol` 加册号） |
| 看过的证据（倍率、哪几列、看了什么） | `guji pipeline seg hardgate <册> --record --allow <放行.tsv> --zoom <≥1> --zoom-note "…" --by <谁>` | `zoom_note` 一句话写明「08 册 31 旗列，≥1 倍原图逐格带邻格，N 列框对放行、M 列真错已钉」；缩略图、0.42 倍整列图不算 |
| 真切错的列 | **钉子**：`guji seg pin 册:页:列 --merge/--delete/--move`，改后 `--force` 重跑该页并读回界线；动了格号再 `guji uid advance`（见[切分复核钉子与重切](../../2-自动化流程/特殊情况/切分复核钉子与重切.md)） | 钉子本身就是留痕，不另写事件 |

## 不要做的
- **别把「AI 看过这列」写成 confirm／ctx_ruling 事件**：confirm 的单位是字格（册、u 或格号、字），写列级事件读口不认，也不会让任何格离开待审。
- **别拿它当切分金标**：AI 标的列属 level=ai 估计金标，只进 dataset 的 ai 档（键用页号加页图 sha，不挂格号），不进 cut-bench 主金标、不当训练或评测正例；要当 col_exact 证据按[新书切分验收口径](../../1-新书启动/新书切分验收口径-无金标册.md)的做法（随机分层抽样、盲标、Wilson 下界）。「旗列全看」是处置证据，不是 col_exact 样本（挑旗最高的难例页不进估计）。
- 看图后单个字拿不准的，按文意判字、事件记 `actor=model`、`level=ai`、`channel=llm`，仍拿不准挂网站待审（这是格级事件，与列无关）。
- 不用 `--skip-seg-gate` 绕。

## 后汉书册08 的 31 列怎么走
1. 31 列全部 ≥1 倍原图、带上下邻格逐格看（`seg check` 的报告列清单里每列一行）。
2. 框全对的列写进 `放行.tsv`（第 4 列写「AI 看图 ≥1 倍，框对」）；真错的列用钉子修，修后读回，修好的也进放行清单。
3. `seg hardgate 08 --record --allow 放行.tsv --zoom 1 --zoom-note "…" --by <线名>`，再 `seg hardgate 08` 复核通过。
4. 放行.tsv 和逐列结论放书仓 `reports/`，三书（后汉书、汉书、全唐文）同一格式。
