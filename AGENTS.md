# 给 AI 的说明（没装 guji 插件时）

本仓是古籍整理的经验仓。插件、仅 skill、纯文档三种用法读同一份文件，没装插件也能用。

## 先读什么

0. 本仓分三部分：**文本化**（`plugins/guji`）、**目录整理**（`plugins/guji-catalog`）、**实体整理**（`plugins/guji-entity`）。先读 [docs/结构设计.md](docs/结构设计.md) 判断归哪一部分，再读该部分的 overview skill；共守的约定在 [docs/共用约定.md](docs/共用约定.md)，部分之间的交接在 `docs/接口/`。下面的 1–3 是文本化部分的读法。
1. [plugins/guji/knowledge/README.md](plugins/guji/knowledge/README.md)：经验索引和页面约定。按"现在要做什么"或小步号找页面。
2. 做具体流程时读 `plugins/guji/skills/` 下对应的 `SKILL.md`：`guji-overview`（总览路由）、`guji-new-book`（开新书）、`guji-iterate`（迭代降人审）。
3. 规格、命令参数以 guji-manager 仓（open-guji/guji-manager）的 `doc/`、`wiki/` 为准，经验页只链回去，不抄。

## 怎么写回经验

读 `plugins/guji/skills/guji-contribute/SKILL.md` 照做，要点：先搜已有；新经验先写进 `plugins/guji/knowledge/经验收件箱/`，按里面的模板，frontmatter 四字段（`step`、`applies_to`、`updated`、`source`）必填；写完跑 `python3 scripts/check.py`；不开 PR、不问用户，`git pull --rebase origin main` 后只 add 自己的文件直推 main（ai-team 通用/仓库操作规范.md，12-09）。

## 规矩

- 公开仓：不写令牌、密码、内部地址、未公开书稿。
- `plugin.json` 不加 `version`。
- 同一件事只写一处。
- 改完跑 `python3 scripts/check.py` 和 `python3 -m unittest discover -s tests`。
