---
name: guji-catalog-refine
description: 按先秦标准逐条精整一个朝代或一个集合的 Work（description、断代、存佚、版本、资源、关联）：圈分母、建基线、分档、写 description、收尾复扫。用户说"精整某朝代""按先秦的标准往下做""补这批 Work 的 description""秦汉整理""做完某个集合"时用；只是修一两条记录、或整本书文本化、或实体建档，不用本 skill。
---

# 逐条精整：先秦标准与流程

先秦的精整分两轮做完（2026-09-09 条目层，09-14 版本资源等收官），总共 345 条逐条过手。本 skill 把它的标准、流程和教训写成可复用的形式，已用于秦汉批 1。规格以 book-index 的 `SCHEMA.md`、`schema/` 为准；判准细节在 `references/`。

## 什么时候用、什么时候不用

- 用：要把一个**有边界的集合**（一个朝代、一个志书、一个 Collection）做到「每条都有结论」，而不是修某几条。
- 不用：几条零散修补（直接改，守 `docs/共用约定.md`）；单篇诗文与出土单篇另有口径（先看 `references/standards.md` 第六节）；去重并条走去重的 skill（待迁入）。

## 流程

### 0. 圈分母，先说口径

分母写死：哪个仓、哪个判据、哪个时点。先秦靠三个 Collection 圈出 345 条（Collection 不等于 period 全集，差 217 条）；秦汉没有 Collection，按 `period=qin-han` 取，再排除 `subtype=article`。**数字对不上先查口径**，不要先怀疑数据。

```
python3 plugins/guji-catalog/scripts/work_audit.py --repo <book-index> --period qin-han --exclude-subtype article --summary --tsv 基线.tsv
```

### 1. 建基线，分档

用 `work_audit.py` 出基线，再按「这条值不值得做到什么程度」分档，档的依据写进记录。秦汉的分档做法：

| 档 | 条件 | 做法 |
|---|---|---|
| 甲 | 著录≥4 源，无 description | 逐条写 description，最重要 |
| 乙 | 著录 2–3 源 | 抽做，升格候选与重要典籍优先 |
| 丙 | 只有一源著录 | 不专项做：志书著录之条，全部信息就是题、撰人、卷数、著录源，没有可写的 |
| 另立 | 佛经译本、单篇诗文、出土单篇 | 各有判准，另开线 |

**不给只有版本摘要的 Work 写模板式 description**（用户 12-04 定）：没有材料就不写，宁缺毋滥。

### 2. 写一批（样板先行）

先挑 6 条最典型的写好，请人看过体例，再批量。每批一次做完再报：一个会话回合结束就停了，「接下来做下一批」之后没有下一回合。

写 description 的要求在 `references/description.md`；断代、真伪、存佚的判准在 `references/standards.md`。要点：

- **材料只取库内与当场核对过的**：`indexed_by` 里各志的著录原文、辑佚著录。引文必须能在本条 `indexed_by` 对上。记忆里的「标准文本」不可信。
- **没有材料的要素明写「无可考」**，不省略也不注水。
- **写域红线**：只写 `description.text`、`description.sources`，及 `ai_note` 记一笔。period、authors、loss_status、拆并一律不动；发现疑点写进「待核」，不自己改。

### 3. 落库与验数

用 `.claude/qa/` 下该专项的落库脚本（先 `dry`，再 `apply`）：补 description、bump revision 小版本、`revised_at`、`ai_note` 记一笔。然后：

1. `work_audit.py --ids …` 复扫这批：D 类问题应清零。
2. book-index 的 `verify.py --strict`、分类检查、ID 唯一检查、`check_v2.py`。
3. 提交前 `grep -rl '^<<<<<<<'`，全库 JSON 能解析。

### 4. 收工：逐类对比基线

收工要给「基线 → 收工」的逐类对比，**降了多少要有数**。没降的类要说明：落账不改、假阳性、不在写域。这批没做的写成队列（带条数），交下一条线。

## 判据只有三件要先背

1. **空字段不是缺陷**：先问这个字段的语义。`loss_status` 空＝今存或未考；出土单篇无撰人；有意阙载的 `period` 不得回填。
2. **规矩要写成会跑的检查**：靠文档里写一句不管用，要把它变成十行脚本跑全集。归一必须全表转换，见 `references/lessons.md`。
3. **检查器要跟着现行 schema 走**：旧版检查器会制造假阳性，而假阳性看起来跟真发现一模一样。

## 相关

- 判准：`references/standards.md`；description 体例：`references/description.md`；教训与工程坑：`references/lessons.md`；第一轮 14 线汇总：`references/round1-summary.md`；第二轮汇总：`references/round2-summary.md`
- 检查脚本：`scripts/work_audit.py`（见文件开头说明）
- 秦汉批 1 的落地记录：book-index `.claude/qa/qinhan-jingzheng/`
- 经验页（各种具体情况怎么办）：见 [knowledge/README.md](../../knowledge/README.md) 的表；还没解决的事在 `knowledge/经验收件箱/待办.md`
