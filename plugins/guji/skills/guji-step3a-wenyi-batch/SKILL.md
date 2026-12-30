---
name: guji-step3a-wenyi-batch
description: 一小批待审格按文意判字（天夭、未末、日曰、己已巳、戍戌等刻形分不开的字组）：两个独立子会话盲判、过放行闸、写 confirm 和 ai_notes、推库。用户或 GM 线说"按文意判这批格""天夭""混用字这 N 格""交给你判""两路文意放行""wenyi-batch""prep gate finish""参校缺字开放填字""R01 R02 文意"时用；书线自己做，不转 GM3。
---

# 小批待审格按文意判（书线自己做）

**这页是可直接照做的手册**：一条命令走完的顺序、判断表、停下来问的条件都在本页；手工备用路径、汉书试跑的坑、参校缺字开放填字在 [references/manual-and-pitfalls.md](references/manual-and-pitfalls.md)。依据在 [小批待审格按文意自判](../../knowledge/3-文意与知识/小批待审格按文意自判-书线自己做.md)、[3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)（口径唯一说明，会变，别抄）；模板与脚本样板见 [templates/wenyi-batch](../../templates/wenyi-batch/README.md)。口径总览见 [guji-step3a-judge](../guji-step3a-judge/SKILL.md)。命令参数现查（`guji text wenyi-batch -h`）。

## 入口检查

- 有清单：字组（如天夭、己已巳）、册、u、页:列:格、机器首选。整理本字从 `https://www.openguji.com/api/pending?book=<书id>&vol=<册>` 的 `refc` 取（偶发 503，重取）；或取包里 `align_ref.chars`。
- 格在**登记的文意字组**里（任一方属组：机器首选、整理本字、候选）；组外格不判（见 judge 的入口检查）。
- 有人裁的格不动；人名、字号、地名、书名里的混用字不放行（留待审）。
- 环境：云端若没有 `/opt/guji-venv`，自己 `uv venv` 后 `uv pip install -e <cv 检出> -e <manager 检出>`；临时工作区只含 `workspace.yaml`（`id: <书id>`），`GUJI_WORKSPACE` 指向它，设 `GUJI_ACTOR`。

## 一轮的顺序（12-14 起一条命令走完）

1. **清单**：未出 v0.1 新册（2026-12-30 起）直接 `guji text near-wenyi scan --from-pack <产物根> -w <工作区> …` 产出 `cells.json`（不打 D1 待审单）；已上线老册照旧按 `pending-stats` 的 `cells.tsv` 筛字组、逐格 `guji uid show <册> --cell <格> --json` 取 u，写 `cells.json`：`[{"vol","cell","u","machine","ref"}]`。**`vol` 写成不带前导零的字符串**（`"32"`，不是 32 也不是 `"032"`）。
2. **取数前先 pull**：`guji db pull --vol <涉及册，不带前导零>`（拉册配置、身份账、notes；不要拉整个 feedback/events）。**写事件之后再 pull 会丢未推事件**，写完先 sync。
3. **上下文来源**：
   - **未出 v0.1 新册**：直接用 `guji text stage-export <册> -w <工作区> --label <2d★main>` 导出的本地暂存目录（`reports/<册>/_staging/`），无需先落 `book-text`。
   - **已上线老册**：只稀疏检出需要的册（整仓 11G）：`git clone --depth 1 --filter=blob:none --sparse …` 后 `git sparse-checkout set --no-cone 'Book/v/k/0/<书id>/default/*.char.json'`。u 在册内唯一，**按页→列→cells 读序拼字流，按 u 定位，别按位置排序**。
4. **出盲判材料**：
   ```
   # 未出 v0.1 新册（离线暂存，不查 D1 pending_live）：
   guji text wenyi-batch prep <目录> --cells cells.json --staging <工作区>/reports/<册>/_staging --pre-launch [--products <产物根>] [--cand <字组>]
   # 已上线老册：
   guji text wenyi-batch prep <目录> --cells cells.json --book-text <book-text>/Book/v/k/0/<书id>/default --ws <书id> [--cand <字组>]
   ```
   出 `blindA.txt`／`blindB.txt`（B 路打乱序，别用倒序：倒序时子代理会把理由对错编号，天夭实测 7 格串位）。每格前后各 25 字、待判格遮成「？」，不给机器首选、整理本字。
5. **两路盲判**：两个 general-purpose 子会话（主线程直接开，子会话不能再开子会话），各只读自己一个文件、写 `outA.json`／`outB.json`；不联网、不看图、不看对方输出。每条 `{idx, char, conf, both, isname, why}`。
6. **过闸**：`guji text wenyi-batch gate <目录>`（候选随格，不再传 --cand） → `gate.json`。**只过很少是正常的**（己已巳 117 格只过 6 格：两路常「把握不高」或「两读皆通」）。核对 why 与上下文，串位的格重跑。
7. **演练再落**：`guji text wenyi-batch finish <目录> --batch <批> --subclass <书级子类，全唐文用 A> --model <名> --fetch`，看输出无误再加 `--apply`。它写 ctx_ruling（`--wenyi-2lu`）、放行格的 confirm（落 `decisions/pending`）、**全部格**的 `ai_notes`。
8. **推库**：`GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD guji db sync --dry-run --only <finish 末尾打印的文件>`，看 local_changes 有数、remote_changes 空，再去掉 `--dry-run`。**不带 `--only` 的整库 sync 会被权限拦**。需要 manager 含 d1dce16（空 ws 修复；旧版报「决定接口 400 ws 无效」，升版后重跑 `db sync --only …` 即可）。
9. **重放与读回**：
   - **未出 v0.1 新册**：**仅重跑 CV 末步 `char_decide`**（CPU，不动切分、`u` 不变）升后 3a ★main → 重跑 `guji text stage-export` 刷新本地暂存 → `guji text near-wenyi readback --staging <暂存>` 与 `guji text rulings-hits` 确认放行字全落地，再交 3b／3c／3d。
   - **已上线老册**：重取 `/api/pending?book=<书id>&vol=<册>`，放行格不在 `cells`、`live.ai` 增加；再跑 `guji text rulings-hits`；复读抽查几格上下文；结果写进书仓 `经验/`。
10. **报一行**：批名、放行数、留审数及原因、怎么撤。**不挂卡、不等批准**（12-09 定）。

## 判断表

| 情形 | 做法 |
|---|---|
| 两路同字、都 high、都不是「两读皆通」、非专名、过硬拦项 | 放行（不要求字＝机器首选或整理本字，用户 12-13；放后抽查） |
| 中置信 | 要 ≥1 个其他证据；低置信 ≥2 个；没有就留审 |
| 两路字不同、两读皆通、任一路判人名地名 | 留网站待审，仍写 ai_notes |
| 整理本无字且 AI 字≠机器首选 | 不放（ref_gap 推翻例外，见 judge） |
| 己已巳、千干于、予子于，中置信 | 可放（`mid_relax`，官方提示词重判 4 次同字） |
| 异义字对、混用字的大批待审格 | 不逐批两路，改三路盲判（全同且都高把握才放）：[near-groups-majority](../guji-step4a-compress/references/near-groups-majority.md) |
| 参校缺字格（R01／R02）、字形库缺字等不在登记形近组的格 | **不交 AI 判**（12-19 Sheldon 令：AI 只在形近组里选，开放填字停用）；`prep` 无候选的格自动跳过，留网站人审 |
| 有人裁的格、已放行的格 | 不动 |
| 事后发现放错 | `ruling_void --kind confirm --batch <批>`（先 `--dry-run`，不带 `--sync`） |

## 要问用户

放行、写 confirm 与 ai_notes、推库、撤自己这批的 AI 事件，都属流程内，直接做、做完报一行。**要问**：新增混用字组、新放行档或新阈值、花钱超 30 美元。拿不准的格留网站待审，不在聊天里问。要 sheldon 过目时不贴文字清单：用 `templates/review-page-ctx/ctx_strips.py` 出带遮格上下文条的审阅页（套 Book 标注页标准格式，见 [人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)），发成 artifact 链接。脚本取数出图失败时自己改脚本，把改动与坑写回 `templates/wenyi-batch/` 和本 skill，不转 GM3。

## 坑

- **重跑 `finish` 前先清掉上次写出的 `events/<批>-confirm.jsonl` 和 `rulings/<批>.jsonl`，并把 notes 截回原行数**：旧 confirm 会被当「有人裁」，下一遍全部 SKIP；notes 是追加写，不清会重复。
- 摘要不能写「已放行」，除非放行事件已进库；没放行的 notes 别记 `released`（`released` 必须带 `--release-batch`）。
- 提示里不给机器字、整理本字；B 路别倒序。
- 写出的行缺 u、推库被拒：给每行 payload 补 `u`，或 `guji uid stamp <文件> --write`。
- 推库不设 `GUJI_ACTOR` 或事件缺 `u` 会被拒。
- AI 不再看图（12-13）：字与机器首选、整理本都不同的高置信格也放，放后抽查。
- `ctx_ruling` 本身不会让格离开待审，放行格必须另写 confirm。
- 大套书（50 册以上）按分档推进：本批属 G 类，**档内不升版**（只写事件，不改 cv、组配置）；收尾给人裁归因（G 类各字组放行／留审／人点推翻数）与单边倒对表并记五个数；同一字组后面还会出现（本批格数×剩余批数 ≥30）就在前移登记开一行。见 [大套书分档推进与4a闭环](../../knowledge/4-反馈迭代/大套书分档推进与4a闭环.md)。

## 两路判完要核：理由核与固定抽查（manager dev b7e38653，发版后生效；GM3 12-28）
- **两路必须是子会话逐条读上下文写的**：不许让子会话用脚本、模板批量生成 outA／outB（12-28 出过一批：72 条理由只有一句话）。交回后问一句「是否逐条读过」，它自己说用了脚本的整批作废重做。
- `gate` 自动核：理由里「」引文要在本格前后文里找到（待判字位置当通配），对不上或没有引文的格不放；同一句理由、或挖掉引文和候选字后同一句式占一批大头，整批停（退出码 2），回去让该路重判。只引一边上下文的路写 reason_side 旗（不拦，抽查时优先看）。
- **固定抽查**：`gate` 出 `sample.tsv`（≤10 格全看，更多的抽 40 格），逐格看上下文和两路理由，把「通过／问题」填进同目录 `sample_review.tsv`（同表格式）；`finish --apply` 要求它填完且无「问题」，结果随批目录留存。统计拦不住「理由各不同但没读上下文」，抽查不可省。
- 规则全文：guji-manager doc/3-文意与知识/AI放行规则.md §27。

## 脚本入口

| 要做什么 | 用什么 |
|---|---|
| 一条龙 | `guji text wenyi-batch prep／gate／finish` |
| 手工备用（manager 版本太旧时） | `templates/wenyi-batch/` 的 `ctx.py`、`gate.py`、`mkconfirm.py`、`mknotes.py`；天夭样例 `*_tianyao_example.py` |
| 取 u | `guji uid show <册> --cell <格> --json` |
| 带遮格上下文条的审阅页 | `templates/review-page-ctx/ctx_strips.py` |
| 撤销 | `ruling_void --kind confirm --batch <批>` |

## 经验页

[小批待审格按文意自判](../../knowledge/3-文意与知识/小批待审格按文意自判-书线自己做.md)、[AI 放行口径与留痕](../../knowledge/3-文意与知识/AI放行口径与留痕.md)（含中档放宽与 pick2 末节）、[混用字组规则](../../knowledge/3-文意与知识/混用字组规则.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)。碰到本页没写的问题，反馈 GM3。
