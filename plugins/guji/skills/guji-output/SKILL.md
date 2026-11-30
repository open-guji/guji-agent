---
name: guji-output
description: 开源古籍第五步排版输出（5a 导出、5b 对勘报告）：把产物或 book-text 导出成逐列文本（md）、guji-format 三件套（lines.md／pages.json／norm.json）、维基文库 wikitext、重排段落，以及与整理本对勘的 HTML 报告。用户说"导出"、"排版文本"、"维基文库"、"对勘报告"时用。
---

# 第五步 排版输出（5a–5b）

规格：`doc/5-排版输出/README.md`；教程：`wiki/第五步-排版输出.md`。命令前缀 `guji output`。这一步只读产物，不改产物、不进指纹，随时可以跑；出口待定。写本机文件以外的动作（推 book-text、发站）按 [shared/授权.md](../shared/授权.md) 问用户。

| 小步 | 命令 | 输出 |
|---|---|---|
| 5a 导出 | `guji output export md <册>`；`export format <册> [--format char-cord]`；`export wikisource <书> -w <工作区>`（或 `--md`）；`export reflow <md> --out …` | `reports/<册>/<册>.md`；`lines.md`／`pages.json`／`norm.json`；`reports/<书>/wikisource/`；段落 md |
| 5b 对勘报告 | `guji output collation-report --book <册>` | `reports/book/collation_<册>.html` |

- 页范围缺省 `--pages all`，没有 seed_admit 产物的页跳过并提示；`format` 推不出章号时给 `--chapter`；meta、拆页表缺省见规格页。
- 出 v0.1 的 close-check 第 12 项要 5a 的 md 和 5b 的对勘报告（见 guji-pipeline 的 2e）。
- 换包后格号变了的页：取新 ★main 包，`export format --format char-cord`，再走 guji-feedback 的 4c。
