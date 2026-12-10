---
name: guji-catalog-overview
description: 古籍目录整理（book-index 的 Work／Book／Collection）的总览与路由：逐条精整、版本与资源、关联、去重、质检各归哪一层、该读哪个 skill 或经验页。用户说"整理目录""精整某朝代""补 description""补版本资源""查重复""审一遍某批条目"，或问目录整理有哪些做法时用；整本书文本化走 guji 插件，人物地名官署等实体走 guji-entity 插件。
---

# 目录整理：总览与路由

规格以 book-index 仓的 `SCHEMA.md`、`schema/` 为准，本页只做路由。仓库三部分怎么分、怎么联系，见仓库根的 `docs/结构设计.md`。

## 先判断是不是本部分的活

| 要做的事 | 去哪 |
|---|---|
| Work／Book／Collection 的内容与质量（题名、断代、存佚、description、版本、资源、关联、去重） | **本插件** |
| 整本书文本化（原图→整理本→标点→出 1.0） | `guji` 插件的 `guji-overview` |
| 人物、地名、官职官署、朝代年号等实体的建档、匹配、并条 | `guji-entity` 插件的 `guji-entity-overview` |
| 不确定 | 读 `docs/结构设计.md` 第二节的表 |

## 层与 skill

| 层 | 做什么 | skill／经验 |
|---|---|---|
| 总则 | 口径、写域、完成判据 | 先读 `docs/共用约定.md`，再读 `knowledge/总则/` |
| 条目 | 逐条精整一个朝代或一个集合：圈分母、建基线、分档、写 description、断代、存佚，收工复扫 | `guji-catalog-refine`；体检脚本 `scripts/work_audit.py` |
| 总则、去重、质检 | 分母与分档、并条与版本同名组、检查器假阳性与落库 | 经验仓 `knowledge/README.md` 的表 |
| 录入、版本、资源、关联 | — | 待迁入 |

## 动手前三件事（所有层通用）

1. **先说口径再比数**：用哪个仓、哪个判据、哪个时点。口径不同，数就不同。
2. **先问字段的语义再判缺陷**：空字段本身不是缺陷，查 schema 里这个字段怎么说（`loss_status`、`period` 都因此被误补过）。
3. **先干跑出清单与前后对比，再写库**；写完能说出「改了多少、没改多少、为什么没改」。

## 怎么记经验

读 `knowledge/README.md` 的页面约定。新经验先写进对应层的目录，frontmatter 三字段齐全，跑 `python3 scripts/check.py`。
