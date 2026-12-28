---
step: 4a
applies_to: all
updated: 2026-12-23
source: 经验收件箱条目，原作者未填 frontmatter；12-28 整理时补，步号按内容推断，请使用者核
---

# land-web 跑完以后，GUJI_DATA_HOME 那份中心库副本的推库基准被清空（2026-12-23）

**现象**
- 在设了 `GUJI_DATA_HOME=<某份副本>` 的 shell 里跑 `guji feedback land-web … --apply`。--root 指的是一个单独目录，不是书的工作区。
- 之后在同一份副本上 `guji db push --dry-run`，被拒：「字形库快照 config/glyph-pack/gN/manifest.json 登记的 N 个文本本机已经变了」。
- 再看 `db pull`，它报「本地有六千多个文件改了还没推」。
- 查 `.central-state.json`，base 只剩四十几条，全是 books/*.yaml。

**原因**
- land-web 的骨架数据目录跟着 `GUJI_DATA_HOME` 走。骨架工作区的 `.central.json` 指回 `GUJI_DATA_HOME/<分支>/<工作区 id>`。
- 每趟重置骨架都会清空那里的 base，再只拉 books/ 和码位表。
- base 没了，推库就把已有文件都当成新文件，于是快照检查报错。

**怎么办**
- manager 0.8.106 起已修（dev c5bdc52f）。
- 0.8.106 之前，跑 land-web 前先 `unset GUJI_DATA_HOME`，用缺省目录，不带 --root。
- 已经被清了的副本不要 push，更不要 `--force`。另拉一份干净副本，在那里改、dry-run 确认只有要推的文件、再推。旧副本确认没有未推的东西后删掉。
