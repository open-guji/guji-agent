---
name: guji-step5-output
description: 古籍第五步「排版输出」（guji output）的分步向导：5a 导出（逐列文本、guji-format 三件套、维基文库、重排段落）、5b 对勘报告（与整理本对勘）。用户说"第五步""排版输出""5a／5b""导出""逐列文本""guji-format""维基文库""重排""对勘报告""collation"时用。只读产物，不改产物；产物怎么来见 guji-step2-pipeline，文本怎么升版见 guji-step4-feedback。
---

# 第五步　排版输出（5a–5b）

**这页是可直接照做的手册**，但**第五步本身还是草稿**：出口规格标「待定」，book-text → luatex-cn、下载页 → guji-markdown 两件事在做、命令未定（[GM5 线](../../knowledge/5-排版输出/GM5线-指示与经验.md)）。本页只写现已定的；没写的不自己定。命令、输入输出与缺省口径以 manager `doc/5-排版输出/README.md` 为准，教程在 `wiki/第五步-排版输出.md`；参数用 `guji output <命令> -h`（或 `python -m guji_manager.output.<模块> -h`）现查。依据见[第五步主流程](../../knowledge/5-排版输出/主流程.md)。

**铁律**：第五步**只读产物**，不改产物、不进指纹；输出一律写 `reports/`，不写进产物目录。

## 入口检查

- 第四步已结束（用户 12-12 定）：待审归零，校验过的文本、标点、专名在 book-text（main）上。没到就停，告诉用户这本书还在第四步哪一小步，不拿半成品导出。
- **输入以 book-text 为准**（用户 12-12 定）：先说清导出的是 book-text 哪个分支、哪个 `text_version`（读 `Book/…/<书ID>/default/index.json`），不和别的版本混着说。
- **注意（12-15 查 manager 代码确认）：`md／format／wikisource` 都从产物（`ProductStore`、seed_admit）渲染，不读 book-text。** v0.1 之后不重跑、4a／4b 的放行与人裁写成事件落进 book-text，**产物里没有这些**——所以第四步之后直接用这几个命令导出，会**静默漏掉全部 4a／4b 的修改**（还会照旧提示「没有 seed_admit 产物的页」）。用它们前必须：①告诉用户「这次导出读的是产物包，不是 book-text」；②用 `guji output export format <册> --format char-cord …` 出一份 char.json，再 `guji char-diff <book-text 的 NNN.char.json> <导出的 NNN.char.json>`（两份 char 逐格比，只读）看差多少格、差在哪；差异不为 0 就不要把产物导出当最终稿，说明差异来源（多半是 4a／4b 的修改）。book-text 直出的两条路（luatex-cn 脚本、下载页 guji-markdown）才是最终稿的正路，等 GM5 补完再用。

## 一轮的顺序

1. **确认输入**：上节两条，记下册、book-text 版本、包标签。
2. **5a 导出**，按用途选一种（`guji output export <种类>`，参数 `-h`）：

| 用途 | 种类 |
|---|---|
| 逐列文本 | `md` |
| guji-format 三件套 | `format` |
| 维基文库 | `wikisource` |
| 段落重排 | `reflow` |

3. **5b 对勘报告**：要对着整理本核对时再出，`guji output collation-report`（参数 `-h`）；是否仍按整理本对勘，GM5 待定。
4. 核输出：写在 `reports/` 下、册页数对得上、没有被静默跳过的页（见下表），把「导出了什么、读的哪个版本、输出在哪」报一行给用户。

## 判断表：遇到就报，不静默绕过

| 现象 | 做法 |
|---|---|
| 导出提示「没有 seed_admit 产物的页」被跳过 | 说清跳了哪些册页，**别当成功** |
| `format` 的章号推不出，meta 或拆页表走了缺省（缺省是别的书的样本） | 停下问用户给 `--chapter` 和对应文件，不用缺省出 |
| 产物不是现行 main，或和 book-text 不一致 | 说明导出的是哪个版本，不要和已发布文本混着说 |
| 出口规格标「待定」 | 不自己定验收线，问用户 |
| 想要 luatex-cn 排版输入、下载页 `.md` | 脚本未定，别自造；告诉用户这条线在 GM5 做，位置待补 |

## 要问用户

项目内会话按[总则](../../knowledge/总则.md)第三节：流程内的事直接做、做完报一行；项目外用户按 `guji-iterate` 的「写操作」一节先问。本步**单独问**：

- 把导出的文本上传维基文库、推进别的仓、对外发布；
- `reflow` 加 LLM 标点会调模型：超出约定预算（花钱超 30 美元）前先问；它的标点**不是** book-text 的 punct 线（3b），别混为同一份结果；
- 覆盖已有的导出目录或已发布的文件前。

## 坑

- 导出读的版本和 book-text 不一致却没说，用户拿去和线上文本比，全是「错」。
- 默认缺省套了别的书的 meta／拆页表，输出看着正常其实是别书的样本。
- 输出写进产物目录会让指纹变化、各册判过期；一律 `reports/`。

## 经验页

[第五步主流程](../../knowledge/5-排版输出/主流程.md)、[GM5 线](../../knowledge/5-排版输出/GM5线-指示与经验.md)。本仓这一步暂无特殊情况页，踩了坑记[经验收件箱](../../knowledge/经验收件箱/README.md)；有就读，没有不要因此停下。
