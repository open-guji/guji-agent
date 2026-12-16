---
step: 4a
applies_to: 0.7.x
updated: 2026-12-16
source: 2026-12-13 清理：成因码 F／F0／L0 只留结论与指针（代码行号易过期，以 manager 代码与待审原因码页为准）；ZM 殿本 12-01 落字四步原文；guji-manager #1462
---

# 落字到 book-text 的四步（char_edits）；F／F0／L0 成因码

## 一、改字落到 book-text：四步，顺序不能换

在 book-text 的 `original` 目录里（脚本在 book-text 仓 `scripts/book-text/`）：

1. 改 `NNN.char.json` 里那一格的字：按 u 找格，**只动 `c`**。
2. 记录：`python3 scripts/book-text/char_edits.py record <original 目录> --chapter <册号> --old-char git:HEAD --ref <事件批次／出处> --by <改字方>`
3. 同步：`python3 scripts/book-text/char_edits.py sync <目录> --chapter <册号>`（标点 `pre_char`、专名 `text` 随改字同步，清掉清单）。
4. 升版：`bump_original.py <目录> --line text --level patch --chapter <册号> --note …`；sync 之后再 `--line punct --level patch`；专名有改也升 entity。然后 `local_check.py --dev` 全过再推 dev，版本记录行原样进提交信息。

### 手工落文本（不经 collect，直接改 char.json 的）必须走完同样四步

只改 `char.json` 的 `c`、再手动 bump 文本线不够：伴生的专名 `text`、标点校验字不会自己跟，全仓 V2 格式校验（每日合并 `daily_merge.py` 用 `--strict`）会因「实体校验字应为 X，文本现为 Y」拦住当天的 dev→main 合并（史記 12-16：SJ-gold-refgap-1215 手工落 01/30/33 三格，01 #268、30 #2132 校验字没跟，PR #630 被拦两次）。手工落时：

1. 改字后立刻 `char_edits.py record --old-char git:<改字前提交>`（该提交已推时用 `git:<提交>~1`）再 `sync`，不要手改校验字。
2. sync 提示「请对 entity 线升 patch」就升（`bump_original.py --line entity --level patch --chapter …`），punct 同理。
3. 推 dev 前跑 `python3 scripts/local_check.py --dev`，**V2 不得有 HARD**；提交信息的「版本记录」行里写出处（事件批次／意见 id），缺了每日合并也会告警。
4. 事后回读：下一次每日合并（或手动 dispatch）要绿。

不要做：只改标点、手改校验字、只改文字不同步标点。依据 `bump_original.py` 自带说明。

## 二、成因码 F／F0／L0（manager v0.7.53，#1462）

- **F**：「图不像库里任何字（整理本字库里有）」——glyph_match 判 diff，交给「看图：淡印、切坏、框线」，**不补库**。**F0**：整理本字库内 0 例（真缺字）；`guji land` 出单按工作区 `output/glyph.db` 分 F0／F，本书加借来刻例都是 0 例才记 F0，不给库就全记 F。细项 **L0**＝F0 在分类里的对应，由书线人审首例入库。
- 判法在 manager `review/causes.py`、`taxonomy.py`，映射在 `pending_reasons.yaml`；已出的旧单不迁移。**待审分类以[待审原因码](待审原因码-校准与每码下一步.md)为准**，成因码只作附列。

## 三、同名不同义：三处 L0，别混

| 名字 | 是什么 | 出处 |
|---|---|---|
| **重跑分级 L0** | 改了不改产物、不重跑（L0–L3 分级之一） | manager `doc/2-自动化流程/冻结基线与重跑分级.md` |
| **成因码／细项 F0、L0** | 待审成因：F0＝整理本字库内 0 例（真缺字），细项 L0＝书线人审首例入库 | manager `doc/参考/待审原因/待审分类规范.md`（规范，GM2 #1520／#1521）；代码 `review/causes.py`、`taxonomy.py`、`pending_reasons.yaml`（#1462） |
| **数据层 L0** | 「原图与页表」这一层数据 | manager `wiki/反馈迭代/全流程与覆盖优先级.md` |

报数、写文档时带上前缀，说清是哪一种，别只写 L0。


## 涉及

- 小步号：4a（改字落 book-text）
- 版本：guji-manager ≥ 0.7.53；book-text 脚本以仓内为准
