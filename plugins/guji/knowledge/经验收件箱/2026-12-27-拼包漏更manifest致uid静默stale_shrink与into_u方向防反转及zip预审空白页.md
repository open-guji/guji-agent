---
step: 2b
applies_to: all
updated: 2026-12-27
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# 拼包漏更 `_manifest.jsonl` 致 `uid sync` 静默 `stale_shrink`、`into_u` 方向防反转、开卷前 zip 预审空白页

**日期**：2026-12-27 ｜ **作者**：KX（康熙字典 `988mhdsvsz` 第 03/06 册实测）

## 1. 拼包必须同步替换 `_manifest.jsonl` 条目（否则 `uid sync` 静默跳过入账）
- **现象**：康熙第 03 册将 `#32056`（重切 `p9,p10`）拼入 `#32012` 后，自动 `uidsync #32066` 返回 **`succeeded`（退出码 0）**，但 `guji uid audit` 持续报缺 `988mhdsvsz/03`。
- **真因**：`#32066` 末尾打印 `{"status": "stale_shrink", "entered": 0, "stale_shrink": [9, 10]}`——因为拼接时只拷了 `p0009.json`/`p0010.json`，没更新各步 `_manifest.jsonl`（仍留旧 `#32012` 的哈希），导致 `cell_shrink` 的 `upstream.cells` 与现行 `row_segment/p0009.json` SHA256 不一致，`uid sync` 静默跳过这两页且不写「已对过」。
- **规矩**：
  1. 拼包一律用 manifest-aware 拼接（同步替换并去重目标页在全部步骤的 `_manifest.jsonl` 行），拼完必验全册 `0` SHA256 失配、`0` `stale_shrink`。
  2. `uidsync` 单标 `succeeded` 后仍要核 JSON `status != "stale_shrink"` 或再跑 `guji uid audit`。

## 2. `uid_advance` 的 `into_u` 是「被并入退役的旧号」，不是幸存号
- **踩坑**：康熙 `03` `#32056` 报 `into_u: [11, 26]`，实际是保留 `u=10`（`9:2:6 二`）、`u=25`（`10:1:1 二`），退役 `u=11→10`、`u=26→25`。此前 `book-text` `29ad4193` 误将其写反为 `u=10→11`、`u=25→26`，而 **`u=25` 上挂有 4 条 `human` 决定**（`remap-page` 拒绝作废 `u=25`）。
- **规矩**：手动写 `book-text` 并号 `u_retired` 前，先核 `guji-data` 的 `decisions/*.jsonl`（哪个 `u` 挂有 `human` 决定）并确认 `into_u` 定义为 `retired_hang.into_us`（退役号）；已修正 `book-text dev` `f2032e26`。

## 3. 开新册前先直读 zip 扫空白护叶与空框页（防 `seal_detect -9`）
- **做法**：不用解压全册 PNG，直接 Python `zipfile` + `PIL` + `numpy` 扫 `harvard-drs17752267-v06.zip` 全部 123 对开（~60 秒），双判据：
  1. 边缘/低方差（`std < 18` 或 `dark<70 < 0.0025`）筛空白护叶与背页；
  2. 扣除横竖长框线（行/列暗占比 `>0.35`）后剩余墨量 `non_line_dark < 0.015` 筛正文中插空的竖线空框页。
- **结果**：第 06 册（244 页）一次检出 **12 页**空白/霉斑护叶/空框页（`2,3,4,5,6,8,212,239,240,241,242,243`），拼图核看后提前登记 `guji-manager` `blank_pages.json`（`7f1290b`）。
