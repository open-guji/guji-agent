---
step: 1c
applies_to: guji-manager 2066+、book-index-ui 0.66.20+
updated: 2026-12-06
source: 全上古三代秦漢三國六朝文（SGW）册→卷分层，sheldon 12-06 定
---

# 开书先定目录模式 text_layout：册就是册，卷不一定唯一

## 什么时候用

开新书、给 book-text 建章（1c/1d）之前。尤其是套书：全上古文每个朝代部自己从卷1编号，「卷」不是全书唯一标识。

## 做法

1. 在书仓 `workspace.yaml` 声明 `text_layout.mode`，由它决定 URL、目录、编号和各 pipeline 的识别；`levels` 只是显示名，可随便改。
2. 模式（Book 一律 vol 开头，按实体册分；未声明＝`vol-juan`）：
   - `vol-juan`：册→卷，最常见（总目、汉书）。
   - `vol-collection-juan`：套书，第二层是 collection（如朝代部），一个 collection 含多册。第一层、URL 仍按册；目录 UI 可展开成 collection→册→卷。`collections[]` 写 code（小写）、title、work_id、juan 数、vols。
   - `hui`：章回小说；`juan`、`pian`：Work 用，现为占位。
3. 一律「册就是册」，不叫章；book-text 里原版的 `chapters[]` 就是册。卷写 `juan: [{collection: code, juan: [lo, hi]}]`。
4. manager 建章用 `--juan 'shang:12-16,qin:1'`（集合码:卷范围，逗号分隔），会按模式早校验。
5. URL 只分第一层：`/read/<id>[/<key>]/<册号>`。
6. 转录本不声明模式；维基文库、Kanripo 随便挑一个能显示的，别干扰自整理系统。

## 为什么

同一套书不同版本分册不同，Work 按内部结构分、Book 按实物册分；模式声明一次，网站、对校、manager 都读它，不再各自猜。

## 注意

- 规格：guji-format spec/07 §3.3a；校验在 book-index-manager schema_fields。
- 对校工具遇 `vol-collection-juan` 会跳过（套书的册与参校本不一一对应）。
- 取原图：Commons 对云端 429，用书仓 `commons-fetch.yml` 让 Actions 下载并核 sha1，一批 8–10 册。
