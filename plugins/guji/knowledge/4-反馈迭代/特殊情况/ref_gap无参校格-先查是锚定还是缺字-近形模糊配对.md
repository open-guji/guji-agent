---
step: 4a
applies_to: all
updated: 2026-12-19
source: 2026-12-19 康熙字典第 4 册 ref_gap 229 格（用户问是不是锚定算法问题）：离线重做对位分类 + cv align_ref.fuzzy_replace
---

# 待审 ref_gap（无参校）：先分清「真缺字」还是「没配上」

## 先量，别先改算法

用生产同一套对位离线重做（载体＝`glyph_match` 首位，`slots_from_evidence(match, None, rare)`，`align_label.align_ops` 的 difflib 操作码），把 ref_gap 格逐个归类：

| 类 | 含义 | 康熙字典第 4 册 229 格 |
|---|---|---|
| 页没锚上 | 8-gram 一个都没命中 | 4 格（98/99 页锚上，**不是锚定问题**） |
| 缺口区纯 delete | 参校本这个位置没有字（四库抄本比殿本少字） | 87 格（其中 53 格补缺本光盘版给了读法但≠机器） |
| 不等长 replace | 参校有字但字数与图上格数不同（圈内叠写数、左右结构被切两格、本子文字不同） | 约 85 格 |
| 等长 replace 被闸拦／被库闸丢 | 位置对得上，`replace_len_gate`（≤3 字且被 equal 夹住）没放行，或 `lib_gate` 丢掉 | 约 50 格 |

⚠️ 离线重做**不能用 `char_decide` 的最终字当载体**（整理本参与定字，会把参校字漏进载体，分类全错）；要用 `glyph_match`/候选首位。脚本思路：`align_ops` → 取非 equal 操作码 → 对 ref_gap 格找所在缺口区 → 看区内载体长度、参校长度、两侧 equal 长度。

## cv 开关 `align_ref.fuzzy_replace`（缺省关，书级）

难点在后两类：参校有字，但 difflib 对不等长块整段丢弃。开关在每个「缺口区」（相邻非 equal 操作码合并）里按**格自己的候选**（库＋3f OCR＋3c 前 5 名）、异体、形近字组逐字再配（加权最长公共子序列），并放宽页边缺口区（页末只看参校窗口开头 len+2 字）。相似度：参校字在本格候选里 0.9、异体 0.85、形近／look_alike 0.7。

- 只有**参校字在本格候选里**（≥`fuzzy_chars_sim` 0.9）才写进 `chars`（`src=fuzzy`、`align_op=replace`，照常过 `lib_gate`）；异体／形近只记 `ref_hint`（点校候选，不进放行链）。
- 原因：缺省 0.85 时，第 4 册新放行 22 格里约 5 格是「图上是甲异体、参校给乙异体」被改写成参校字（妍→姸、緣→縁、借→徣、透→逶），违背「异体忠实原图」。
- 实测（r6 包整册重算 align_ref→char_decide）：待审 835→829（+6 放行、−3 退步）；无参校格里只有约 20 格能配上。**收益小**：多数 ref_gap 是参校本确实缺字或文本与图不同，不是对位粗。
- 结论：别指望靠改对位大幅压 ref_gap；缺字靠补缺证人（光盘版 `use: fill` + `page_fill: 3`，第 3 册 107→约 30）和站上读者校对；开 `fuzzy_replace` 前先在 A/B 里**看图核新放行格**。

## 复用

- 分类脚本、实现：cv `steps/align_ref_fuzzy.py`，开关登记 cv `doc/开关登记表.md`，单测 `tests/decide/test_align_ref_fuzzy.py`。
- 另一个常见漏配：书层 `corpus` 钉的清单里没有补缺本文件时，补缺本只当 extra 文件用，`guji corpus verify` 报 extra；要给册另出带补缺本的册层清单并加钉子账一行（第 3 册钉 4 就是这样）。
