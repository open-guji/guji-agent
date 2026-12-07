---
name: guji-new-book
description: 开源古籍开一本新书：从 book ID 和原图、整理本，经第一步 1a–1f 到先行册跑通（第一步出口），再到第二步铺开、整本出 v0.1（2e）。用户说"开新书"、"开一本新书怎么走"、"新书启动"、"这本书接进来"、"先行册"、"冷启动"、"借库首跑"、"第一轮快审"，或接手一本跑到一半、还没出 v0.1 的书，要看整体走到哪一小步时用。单轮降人审（2a 交单前检查、交单、比对、标 main、判停出 v0.1）以及已进 book-text 的册（4a–4f 收单、换包、冲 1.0、读者报错），用 guji-iterate；只做某一步用 guji-step1-start 等分步 skill。
---

# 开一本新书

本 skill 讲顺序、判断和停下来问人的点。命令参数、字段和验收细则会随版本变，用到时去查（见[怎么查](#怎么查)），不凭记忆写。

小步号（1a–1f、2a–2e …）与 manager 一致，总表见 `guji-overview`；cv 管线步名（layout、cut、read、decide）与小步号互不影响。本 skill 里的 `doc/`、`wiki/` 路径按 manager 小步号版（PR 1371）核对过；锁定版本若路径对不上，用 `guji_doc_search` 按关键词找，并告诉用户。资料基于 guji-manager 最新正式版（插件不再锁版本），以查到的文档为准。查到的文档带“来源”一行，应是当时最新正式版和它的 tag；显示 `@dev` 等别的版本时告诉用户（插件多半是旧版），两边不一致的内容不当现有功能。

## 1. 先弄清书走到哪了

1. 接手已有的书，先查哪些册已进 book-text：`open-guji/book-text` 仓的 `Book/<ID 倒数第 3 位>/<倒数第 2 位>/<末位>/<ID>/default/index.json`（dev、main 都看），读各章 `text_version`。查到版本的册不走本 skill，转 `guji-iterate`；同一本书可以两边都有。
2. 工作区仓根有 `开书进度.yaml` 就读它，接着上次做；没有就按下表倒查（按小步号记进度）。文件和仓、库里实查的结果对不上时，以实查为准并告诉用户。
3. 文件里记的授权只是线索。本次会话第一次做写入前，仍向用户确认授权范围。
4. 拿到的只有书名或 ID 时，先查 book-index 和已有工作区，避免重复建。
5. 要看中心库里的现状（册走到哪一步、产物包、待审数），有只读令牌时用 MCP 工具 `guji_api_read`（用法见 `guji-overview`）；看板记录可能落后。
6. 拿不到仓、命令没装好或缺令牌时，说清哪些状态没查到，不按猜的进度往下做。

| 小步 | 做什么 | 过关标志 | 细节 |
|---|---|---|---|
| 开工前提 | 开书单、授权范围、工具和令牌就位 | 能跑只读命令；知道哪些动作要问 | 本页第 2、3 节 |
| 1a 元数据 | book-index 的 Work／Book、开书单 | 仓里 schema 校验通过；Book 只挂一个最新原图资源 | [stages](references/stages.md#1a-元数据) |
| 1b 开仓 | 工作区仓、书仓代码、进中心库、任务库登记 | `guji db status` 显示 behind 0、unpushed 空 | [stages](references/stages.md#1b-开仓) |
| 1c 原图与书影 | 原图登记、拆页、国内书影 | 页数对得上；拆页核对图看过；`cos-check` 通过 | [stages](references/stages.md#1c-原图与书影) |
| 1d 整理本与页钉位 | 逐列整理本、格位表、页钉位 | 页钉位一一对应；`corpus verify` 干净 | [stages](references/stages.md#1d-整理本与页钉位) |
| 1e 版式与参数 | 量版式、页型、套书、册配置、开书体检 | `pagekinds` 无漏；用户定了目标人审率 | [stages](references/stages.md#1e-版式与参数) |
| 1f 先行册试跑与冷启动 | 借库首跑、四种快审页快审、入库、重跑 | **第一步出口**（见下） | [stages](references/stages.md#1f-先行册试跑与冷启动) |
| 2a–2e 铺开到 v0.1 | 其余册分批首跑；2b 切分、2c 少见字、2d 形近字；2e 判停出 v0.1 | 收口单没有「算法再处理」，book-text 文本线 0.1.0 | [stages](references/stages.md#2a2e-铺开到-v01) |

**第一步出口**（1f 末尾，Claude 自判，不达标回对应小步）：

- 先行册 2–3 册，无整页或整列成片的切分错；
- 放行 ≥90%，正文页 ≥95%；
- 常用字有 15–20 个本书刻例。

连续两轮没有改善，才出决定卡请用户定方向（先补算法还是换册）。

**顺序不能倒**：切分稳了再做快审（1e 先于 1f）。快审后改切分，人裁会对不上格，要按 u 重绑（见 [pitfalls](references/pitfalls.md#改切分)）。

## 2. 开工前提

- **manager**：先用 `guji_runtime_status` 看锁定版本装没装好（输出末尾若有「落后于最新正式版」提醒，先拉最新插件／升到最新再开工，各 package 一定要用 latest）；没有这个工具时用 `mcp/runtime.py status`（插件目录是本 skill 目录往上两级）。要装时先问用户。
- **cv**：`guji <步> …` 命令由 cv 提供，要装进插件的锁定环境，插件不装。只用 pip 装 cv 的 wheel 不够，还要按 cv 发行说明装资源包（装完 `guji version` 能跑才算）。装哪个版本：钉过版本的书按册配置 `cv_version`；新书没钉过，问用户。没装好就告诉用户，不换用别处的版本。
- **怎么跑**：本 skill 里的 `guji …` 一律用插件目录的 `mcp/runtime.py guji -- …`。
- **令牌**（只看变量名在不在，不打印、不写进仓或聊天）：读用 `GUJI_DATA_TOKEN_READ`；写正式库用 `GUJI_DATA_TOKEN_PROD`；任务库用 `JOBSDB_TOKEN`；国内书影另要 `COS_*`。用法见 `doc/00-总览/环境与令牌.md`。
- 默认只带读令牌。写命令前才临时设写令牌，用完不留在环境里。
- 缺令牌或缺权限时停下告诉用户，不绕过。
- **用户要先做的**：给 `guji-workspace` 组织装 Claude 的 GitHub App；建仓可让用户在组织下手建空仓，云会话建不了（组织级接口 403），改用 ai-team `process/repo_create.py`（relay `POST /repo`）。建好后在克隆目录跑 `guji start new <书id> --title …`（锁定版本里有才用，`guji start new -h` 确认），一次出齐初始文件；没有就照[书仓目录规范](../../knowledge/1-新书启动/书仓目录规范.md)手建。
- 带 `<册>` 的命令一般要 `-w <工作区>`。不要靠环境变量猜工作区。
- **有些命令缺省指向殿本（`96mid1ogzk`），别的书不写会查错或写错书**，一律显式给：`pipeline pending-stats` 的 `--ws`（中心库工作区 id）和 `--text`（书 ID），`pipeline job submit` 的 `--book-id`，`feedback swap` 的 `--text-id`。

## 3. 什么时候停下来问

**开书授权**（manager 把它放在 1b 开仓）：开工时把下面这些一次列给用户，同意后记进 `开书进度.yaml` 的 `approvals:`，范围只限本书。没同意的项，做之前单独问。第二步里用 `guji-iterate` 走某一轮时，这份授权照样有效，只管列出的项。

- 本书的 `guji db push`（含新工作区第一次进库）；
- 产物包上传、新册首跑标 main；
- 新书首次跑带 `GUJI_ALLOW_NO_EVENTS=1`；
- 本书书仓 `code/` 出新版并打 tag；
- book-text、book-index 的提交、PR 和合并（含新书首次直推 book-text `dev`）。

**每次都单独问**，开书授权不覆盖：

- 删除任何东西，包括 `--allow-delete`、丢人裁（`GUJI_ALLOW_LOST_HUMAN=1`）、远端分支；
- 改别的书或共用配置、共用切分代码；
- 新书第一次上网站（带书影，属对外发布）；
- 覆盖已发布内容、换掉现役 main 包、打 1.0、冻结或解冻；
- 花钱、改权限、超出约定的模型预算。

推库前每次都先 `guji db pull`，再 `push --dry-run`。dry-run 里出现成批 delete，或和预期对不上，停下问。

**要人做的事**（尽量合成一次发）：

| 时机 | 内容 | 阻塞吗 |
|---|---|---|
| 开头 | book ID、已知资源、授权 | 是 |
| 有多个版本或整理本候选 | 一张决定卡，带推荐 | 是 |
| 每个新页型 | 叠图拼图看一眼 | 否 |
| 开书体检后 | 定目标人审率 | 是 |
| 先行册快审 | 每册约 1–2 小时 | 该册阻塞，别的照做 |
| 版式现有套书跑不了 | 先补算法还是换册 | 是 |

机检能判的、切坏的格、整理本对不上的格，不交给人。分法见 [people](references/people.md)。

## 4. 每小步做完都要做

1. 按该小步过关标志核对，数字写下来。没核过不说“完成”。
2. 更新 `开书进度.yaml`（各小步状态、放行率、任务单号、等人的事项）。
3. 本书特有的经验记进经验文件；跨书成立的告诉用户，不自己改共用文档。
4. 产物跑出来就存包。会话环境回收后，没存的产物要重跑。

## 怎么查

| 要查什么 | 工具和路径 |
|---|---|
| 命令是哪个 | `guji_command_lookup`；`doc/00-总览/命令速查.md`；装好 cv 后 `guji <步> <命令> -h` |
| 本步规格与出口 | `guji_doc_read`：`doc/1-新书启动/README.md`、`doc/2-自动化流程/README.md` |
| 做法 | `wiki/第一步-新书启动.md`、`wiki/新书启动/`（每小步一页）、`doc/archive/开书全流程-详细版-v1-2026-10-31.md`、`wiki/自动化流程/迭代流程.md` |
| 待审原因 | `guji_pending_reason` |
| 别的书怎么做的 | `doc/案例/`、`doc/案例/开书经验/`（只作参考，数字不照抄） |

文档之间有出入时怎么取舍，见 [pitfalls](references/pitfalls.md#文档出入)。
