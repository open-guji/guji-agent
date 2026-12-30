---
step: 3d
applies_to: >=0.8.199
updated: 2026-12-30
source: 2026-12-30 同步 2e→3d 迁移（guji text launch prepare 默认带 punct/entity、--skip-punct-entity 可跳过、ai_hold 闸对齐）；原 2026-12-27 汉书未出版 20 册试做
---

# 书已上站、新册书文还没有：首次入库怎么做（launch prepare）

> **2026-12-30 流程更新**：2e 已取消并整体迁至 **3d**，命令前缀改为 `guji text launch prepare`（不带前缀 `guji launch prepare` 仍等价）。新册默认先做完 3a–3c 并随 `--staging`（或 `--punct` / `--entity`）一次入库 `char`＋`punct`＋`entity`；若本册暂只入字文本（如下文汉书补册场景），须显式加 `--skip-punct-entity`。同时 `blank_unbacked_ai` 已对齐 `暂不落AI批次.tsv`（`ai_hold.held`）。

场景：一本书已有若干册在 book-text 里，另有几册只做了产物包、待审单也上过站，但 book-text 里没有这一册的 `NN.char.json`（汉书未出版的 20 册就是）。要给它们建第一版 char／cord／norm 和 index.json 章条目。

## 一、用哪条命令
`guji text launch prepare`（原 `tools/开书/出v01.py`），不是 `guji land --text-apply`（后者要求 index.json 里已有该章的 text_version，对新册直接停：「没有 text_version：不导出、不写 book-text」）；也不是 `guji export format`（它只出 lines／pages／proof／zi／norm，不出 char／cord）。

```
GUJI_PRODUCTS_DIR=<沙箱产物根> guji launch -w <工作区> prepare <册> -w <工作区> \
  --label <main 包标签> --book-text <book-text 检出> --title <卷题> --juan <起-止> --no-fetch
```
- 两处 `-w` 都要给（外层给子命令、内层给模块）；`--no-fetch` 用于沙箱里已有这个包，不带就会取包并整册覆盖 `<产物根>/<册>`。
- 沙箱产物根要用**包的拷贝**：命令会改拷贝里的 char_decide（没依据的 AI 字变 □），别指向正在用的包目录。
- 卷题、卷号：汉书 06 册是 `--title 卷十五上 --juan 15-15`；其余册的卷题按该册首页书名和已入库册的写法（如「卷十五下」「卷十七至卷十八」）对着取。
- `guji` 要能 import 到 manager dev（≥0.8.199）。运行时入口 `runtime.py guji` 会清掉 PYTHONPATH，要用 dev 源码就直接调运行时的 `bin/guji` 并设 `PYTHONPATH=<guji-manager 检出>`。
- 它做的事：判停（算法再处理有剩就退出 2；本书库 0 例的新字有剩要 `--allow-first-entry`）→ 交接单 → 第五步产物 → 导出 char／cord／norm（text_version 0.1.0）→ 在检出里加章（index.json 章条目、total_chapters、manifest 的 chapters_total）→ 跑 `scripts/local_check.py --dev`。**不推任何东西**；末尾打印要人跑的后续命令。
- 检出里会多出 `NN.char.json／cord／norm` 和改了的 `index.json`、`manifest.json`，要退回就 `git checkout` 这两个文件、删三个新文件；工作区里 `reports/<册>/_v01/` 等也是本机产物。

## 二、旧 landed.json 会拦（manager 旧版）
工作区 `reports/<册>/_land/landed.json` 是以前 land 待审单时留下的记录（只有 digest／pack／at）。旧版 launch prepare 见到它就拒绝：「已上过站：不是首发，换包走 guji land」，而这类册书文里没有这章，land 又走不通。**manager dev e50b4bd7（随 ≥0.8.199 发）起**：只看书文仓里有没有这一章——没有就放行（旧 landed.json 一律先改名归档为 `landed.json.<包>.<时间>`，不删），有就拒绝，读不到书文仓也拒绝。待审卡和人裁在中心库按 u／格键跟着格走，导出时读库带上，不用挪。用这版的 06 册试做，导出与前一版逐字节相同。

## 三、导出时自动发生、要心里有数的两件事
1. **「没依据的 AI 字」变 □（必做，没有开关）**：包里放行、但来自 AI 事件又没有补依据（basis_class）的格，在拷贝里改成未放行、挂待审，导出成 □。汉书 20 册里每册 14–69 格，合计约 725 格。清单在 `reports/<册>/_v01/blank_unbacked_ai.tsv`。
2. **`--blank-open-pending`（缺省关）**：中心库里开着待审卡、又没有本人裁定的格一律出 □，只给没发布过的册用。开了它，开着旧卡的放行格也会变 □；是否开要看口径（汉书 20 册定的是：自己核过认为不可靠的 227 格留 □，其余照包写字、卡保持开着，所以没开，改为在沙箱拷贝里把那 227 格的 admit 改成 False）。

## 四、写完要核
- 导出自带校验：char／cord schema、格位／页号／列号一致、char 生成的分行稿与 lines.md 逐字节相同；`local_check --dev` 全过。
- 字数：导出的 char 格数＝包里格数；□ 数＝待审格＋留空名单＋没依据的 AI 字（少数待审格带参校字导出，不会是 □，所以不是简单相加，以导出为准）。
- 用户判字：该册所有 level=human 的格，在导出的 char 里字＝用户判的字（用 `cell_key` 去掉册前缀后对 `a`）；对不上的要能说清（汉书例：整列平移后格号变了、旧包就绑不上被放回待审）。
- 单边夹注整段阙文的提示（`<[[]]>`）：对应格要已有开着的待审卡。
- 「夹注读序可疑」是对**已入库册**的既有告警，只报不拦，与本册无关。

## 五、推之前的挡板（汉书 20 册定下的）
- **book-text 根目录 `publish-hold.json`**（GUJI-856）：JSON 数组，每册一行 `{"book":…,"vol":"06","reason":…,"since":"YYYY-MM-DD"[, "until":…]}`；表里的册在线上钉住提交里没有（新册）＝整册不发、目录里也不出现；入库那一笔要在**同一个提交**里带上这些行。加行 GM2、GM4、WYG 都可以，删行只有 GM2。`local_check` 校验格式，并核每行的册在检出里有对应的 `<册>.char.json`（所以要和入库同提交）。
- **`scripts/merge_hold.json`**（每日合并暂缓名单）：`{"holds":[{"ws":…,"vols":[…],"why":…,"by":…,"since":…,"until":…}]}`，免得推到 dev 的册随班自动合进 main。已知缺口：index.json 顶层字段和书根 manifest.json 不在暂缓范围内。
- 合 main 算不算「对外首发」：已上站的书的新册，规矩没写明；由总管问用户，答复前按「算」处理。

## 六、不是首发那一笔带的东西
标点 punct、专名 entity、index.json 的 headings／punct_version／entity_version 是首发后**另一笔**（第三步 3b／3c，AI 一遍同出，`render/punct_extract.py`、`entity_extract.py`；入库用 `bump_original.py --init --line punct|entity`），不挡首次入库。首发先只入 char／cord／norm＋index.json 章条目＋manifest 章数。

## 七、环境提醒
- book-text 完整检出约 8GB，别整个拷贝来试；直接在检出里跑、事后 `git checkout`／删文件还原。
- 用户点过的字（level=human）要入库后再按（册，u）落，别在 prepare 前先标 consumed。
