---
name: guji-step5-output
description: 古籍第五步「排版输出」（guji output）的分步向导：5a 导出（逐列文本、guji-format 三件套、维基文库、重排段落）、5b 对勘报告（与整理本对勘）。用户说"第五步""排版输出""5a／5b""导出""逐列文本""guji-format""维基文库""重排""对勘报告""collation"时用。只读产物，不改产物；产物怎么来见 guji-step2-pipeline，文本怎么升版见 guji-step4-feedback。
---

# 第五步　排版输出（5a–5b）

只写顺序、判断和停点。命令、输入输出和缺省口径以 manager `doc/5-排版输出/README.md` 为准，教程在 `wiki/第五步-排版输出.md`；参数用 `guji output <命令> -h` 或 `python -m guji_manager.output.<模块> -h` 查。这里不重复。

## 顺序和判断

1. 先确认输入：★main 包，或本地 `products/`；`guji pipeline products pack list <册> -w <工作区>` 看现行 main。
2. 5a 导出：按用途选一种（逐列文本 `md`、guji-format 三件套 `format`、维基文库 `wikisource`、段落重排 `reflow`）。
3. 5b 对勘报告：要对着整理本核对时再出。
4. 全部只读产物，不改产物、不进指纹；输出写在 `reports/` 下，别写进产物目录。

遇到下面几种，把现象报给用户，不静默绕过：

- 导出提示「没有 seed_admit 产物的页」被跳过：说清跳了哪些册页，别当成功。
- `format` 的章号推不出、meta 或拆页表走了缺省（缺省是别的书的样本）：问用户给 `--chapter` 和对应文件。
- 产物不是现行 main 或和 book-text 不一致：说明导出的是哪个版本，不要和已发布文本混着说。
- 本步的出口规格标「待定」：不自己定验收线，问用户。

## 什么要问用户

项目内会话按 [总则](../../knowledge/总则.md)第三节：流程内的事直接做、做完报一行；项目外用户按 `guji-iterate` 的「写操作」一节先问。本步额外要注意：

- 把导出的文本上传维基文库、推进别的仓、对外发布：单独问。
- `reflow` 加 LLM 标点会调模型：超出约定预算前先问；它的标点不是 book-text 的 punct 线（3b），别混为同一份结果。
- 覆盖已有的导出目录或已发布的文件前先问。

## 经验页

主路径见 [第五步主流程](../../knowledge/5-排版输出/主流程.md)。本仓的经验页放在 [../../knowledge/5-排版输出/](../../knowledge/5-排版输出/)，随仓增长：有就读，没有不要因此停下。
