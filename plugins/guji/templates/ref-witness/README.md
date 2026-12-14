# 第二文字证人：维基文库查上下文（P01 参校差异）

用途：4a 里 P01（识别字≠参校字）没有可放行子类，用维基文库给人点的格加一条独立证据、排优先。**只写摘要，不放行**（回测见 [待审分诊](../../knowledge/4-反馈迭代/待审分诊-按类决策.md)）。

1. `pending-stats` 的 `cells.tsv` 筛 `pending_reason=ref_ocr_diff`（manager dev b262094 起带 `u`、`reason_kind`）。
2. 稀疏检出 book-text：`git clone --depth 1 --filter=blob:none --sparse …/book-text`，`git sparse-checkout set Book/v/k/0/<书id>`（约 1.3G，别全克隆 11G）。`ctx.py` 里的 `BT` 改成你的路径。
3. `witness.py`：每格取上下文搜维基（`wiki.py`，429 自动退避）→ `witness.tsv`；`gold_run.py` 对人裁金标回测。
4. `mknotes_wiki.py`：在已有摘要后追加一条检索记录（先 `guji db pull --only feedback/notes/<册>.jsonl…`，再 `guji db sync --dry-run --only …` 看 remote_changes 空，再真推）。
