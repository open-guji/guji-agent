---
name: guji-ref-accuracy-report
description: 生成可对外分享的古籍准确性对照报告：把本书 book-text（default/*.char.json）与一个或多个通行电子参校本（如迪志电子版、维基文库 SKchar 还原版、殆知阁等）逐册逐字对齐，按「错字候选 / 己已巳 / 异体字 / Unicode 未收字」四类统计，并做对称 n-gram 交叉检验，输出干净的最终分享版 Markdown 报告与结构化 JSON。用户说"出准确性报告""和参校本对比出报告""做个对外分享的对比报告""准确度对比"时用。
---

# 参校本准确性对照报告（对外分享版）

用于快速产出**干净、无内部历史过程信息、可直接对外分享**的准确性对照报告。

- **正式命令（推荐）**：`guji-manager ref-accuracy`（亦支持 `guji ref-accuracy` / `guji feedback ref-accuracy` / `python -m guji_manager.ref_accuracy`，内置 `non_variant_pairs` + `variant_pairs_extra` 与真实案例回归测试集）
- **兼容脚本**：`scripts/ref_accuracy_report.py`（未装 `guji-manager` 时的独立回退）
- **报告模板**：`references/report-template.md`

## 一句话用法

```bash
guji-manager ref-accuracy \
  --book-title "《欽定四庫全書總目》（武英殿刻本）" \
  --book-dir /path/to/book-text/Book/g/z/k/96mid1ogzk/default \
  --ref "迪志电子版=/path/to/wyg-cd" \
  --ref "维基文库（SKchar还原版）=/path/to/siku_daizhige.txt" \
  --ngram-check \
  --out-json ./accuracy_report.json \
  --out-md ./accuracy_report.md
```

可选增强参数：
- `--vol 27,48`：仅比对指定册号（可重复或逗号分隔，抽测常用）
- `--unihan /path/to/Unihan_Variants.txt`：接入 Unicode 官方异体表（强烈推荐）
- `--variant-ledger /path/to/book_variants.json`：接入本书异体账
- `--non-variant /path/to/non_variant_pairs.json`：排除语义易混字对（严禁把 `傳/傅`、`曰/日`、`入/人`、`土/士`、`末/未`、`宮/官`、`己/已/巳` 混作异体）
- `--extra-variant /path/to/variant_pairs_extra.json`：补充刻本/兼容字异体表
- `--no-gm-dicts`：不自动并入 `guji-manager` 内置的 `non_variant_pairs.json` 与 `variant_pairs_extra.json`
- `--ngram-check`：当提供 ≥ 2 份参校本时，自动对多方共同差异做对称 3/4-gram 反向检验（输出「本版高度疑似错 vs 参校本同时高度疑似错」倍数）
- `--max-indel-items N`：控制 JSON/报告中每类增删与多字替换明细上限（默认 `50`）

## 口径与分享规范

1. **维基文库 / 四库电子版僻字处理**：如果参校本含 `{{SKchar}}` / `{{SKchar2}}` 模板，**必须先按 `Module:SKchar`、`Module:SKchar2` 映射还原为 Unicode** 再比对，避免把模板剥离误算成大量缺字。字符正则已覆盖 **BMP + Ext A–J（含 Unicode 17.0 `U+323B0–U+3347F`）**，避免罕见已录字被剥离成假 `ins_1`。
2. **四分类严格互斥**：
   - `JI_YI_SI`：`己 / 已 / 巳` 互换（单独统计，避免被算进异体或错字）
   - `VARIANT`：Unihan + OpenCC + 刻本异体账命中的异体字（BMP + Ext B–J）
   - `UNICODE_MISSING`：占位符（`□/〓/▣`）、私用区（PUA）、未配对扩展区汉字
   - `TYPO_OR_TEXT_DIFF`：其余实质性单字差异（错字/异文候选）
3. **增删与多字替换防盲区（`ins_1 / del_1 / multi_rep`）**：
   - ≥ 2 份参校本时自动生成多方共识明细表（含精确 `册:页:列:格` 地址与前后上下文），不再只报总数；
   - 若 `ins_1` 恰好落在 `char.json` 的**跳空槽位**（如 `228:8:11 → 228:8:13` 间的 `228:8:12`），无论是否多方共识都会置顶标记为高优先级漏字候补。
4. **对外分享版要求**：
   - 删掉内部 PR 号、本地路径、精修前后中间过程、暂缓清单等内部信息；
   - 只保留最终数据、口径说明、典型例证、对称 n-gram 检验结果、增删共识候补与待核真错字清单；
   - 若本版忠实刻本字形而参校本混用两形，应明确写清双方的字频分布（避免读者误以为没改）。

## 依赖

- Python 3.10+ 标准库
- 可选：`opencc-python-reimplemented`（`pip install opencc-python-reimplemented`；缺省自动跳过 OpenCC 转换，不影响其余分类）
