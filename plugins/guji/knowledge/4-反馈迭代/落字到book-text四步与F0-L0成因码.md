---
step: 4c
applies_to: 0.7.x
updated: 2026-12-01
source: ZM 殿本 12-01（落字四步原文，GM4 整理）；guji-manager #1462（F0／L0，GM2）
---

# 落字到 book-text 的四步（char_edits）；F／F0／L0 成因码

## 一、改字落到 book-text：四步，顺序不能换

在 book-text 的 `original` 目录里（脚本在 book-text 仓 `scripts/book-text/`）：

1. 改 `NNN.char.json` 里那一格的字：按 u 找格，**只动 `c`**。
2. 记录：`python3 scripts/book-text/char_edits.py record <original 目录> --chapter <册号> --old-char git:HEAD --ref <事件批次／出处> --by <改字方>`
3. 同步：`python3 scripts/book-text/char_edits.py sync <目录> --chapter <册号>`（标点 `pre_char`、专名 `text` 随改字同步，清掉清单）。
4. 升版：`bump_original.py <目录> --line text --level patch --chapter <册号> --note …`；sync 之后再 `--line punct --level patch`；专名有改也升 entity。然后 `local_check.py --dev` 全过再推 dev，版本记录行原样进提交信息。

不要做：只改标点、手改校验字、只改文字不同步标点。依据 `bump_original.py` 自带说明。

## 二、成因码 F／F0／L0（manager v0.7.53，#1462）

- **F**：「图不像库里任何字（整理本字库里有）」——glyph_match 判 diff。交给「看图：淡印、切坏、框线」，**不补库**。殿本 F 类 201 格里整理本字库内 0 例只有 2 格，所以旧名「库里没有这个字」把人往补库上引。
- **F0**：整理本字库内 0 例（真缺字）。`guji land` 出单按工作区 `output/glyph.db` 分 F0／F；本书加借来刻例都是 0 例才记 F0；不给库就老行为，全记 F。
- **L0**：F0 在分类里对应的细项，由书线人审首例入库。
- 出处（GM2 12-01 告知，只有代码和 CHANGELOG，规范文档还没补）：`guji_manager/review/causes.py` 第 15–30 行码表、`cause_of` 第 104 行判法（lib_miss 且整理本字在本书库＋借来库都 0 例记 F0，否则 F；没给库全记 F）；细项 L0 在 `taxonomy.py` 第 50 行、第 173 行 F0→L0；来由 CHANGELOG [0.7.53]（#1462）。行号会随版本变，以代码为准。
- 出单、收单、统计按成因码分流的地方会多出 F0／L0；已出的单不迁移。映射见 `pending_reasons.yaml`。

## 三、同名不同义：重跑分级的 L0 不是成因码 L0

- **重跑分级 L0–L3**（manager `doc/2-自动化流程/冻结基线与重跑分级.md`）：按改动对产物的影响分级，其中 L0＝改了不改产物、不重跑。
- **待审成因码 F0／L0**（manager v0.7.53，#1462，`pending_reasons.yaml`）：F0＝整理本字库内 0 例，L0＝书线人审首例入库。
- 报数、写文档时带上前缀说清是「重跑分级 L0」还是「成因码 L0」，别只写 L0。

## 涉及

- 小步号：4c
- 版本：guji-manager ≥ 0.7.53；book-text 脚本以仓内为准
