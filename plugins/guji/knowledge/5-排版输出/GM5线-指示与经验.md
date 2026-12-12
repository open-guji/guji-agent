---
step: 5a, 5b
applies_to: all
updated: 2026-12-12
source: 2026-12-12 用户口述（第五步输入以 book-text 为准；book-text 转 luatex-cn 脚本与下载页转 guji-markdown 在做）；草稿，细节待 GM5 补
---

# GM5 线：第五步排版输出的范围与现状

> **草稿，只写用户 12-12 说定的，细节待负责这一步的会话补。** 总览见[GM 各线总览](../GM各线总览.md)，命令与步骤见[第五步主流程](主流程.md)。

## 一、范围与输入

- 第五步只读产物，不改产物，输出写 `reports/`。
- **输入以 book-text 为准**（用户 12-12 定）：导出的是 book-text 上已发布或指定版本的文本，不再以 ★main 包为输入。导出前说清是 book-text 哪个分支、哪个 `text_version`，别和别的版本混着说。（主流程原写「★main 包或本地 products/」，已同步改。）

## 二、在做的两件事

| 事项 | 是什么 | 状态 |
|---|---|---|
| book-text → luatex-cn | 脚本把 book-text 文本转成 luatex-cn（`open-guji/luatex-cn`，LuaTeX 中文竖排古籍模板）可排版的输入 | 在做，脚本位置、命令、已验证的书待补 |
| 下载页：book-text → guji-markdown | 网站下载页把 book-text 转成 guji-markdown 格式的 `.md` 文件供下载 | 在做，格式规格与入口待补 |

## 三、待补

- 两个脚本的仓、命令、输入输出与验收口径；与现有 `guji output export md／format／wikisource／reflow` 的关系（替代还是并存）。
- 5b 对勘报告是否仍按整理本对勘。
- 出口规格（主流程仍标「待定」）。
