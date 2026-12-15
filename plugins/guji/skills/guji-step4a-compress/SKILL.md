---
name: guji-step4a-compress
description: 第四步 4a 待审压缩（循环）：换包出包收尾 land、收单落票、pending-stats 分层、按待审原因码「每码下一步」分路、写 confirm 事件、推库读回、报数。用户说"4a""压待审""待审怎么降""待审原因码""pending-stats""分层""land""出包收尾""收单""落票""换包""格号变了""钉子还是重跑""待审口径""报数""形近字对登记""大套书分档"时用。人在网站点清剩余格用 guji-step4b-clear；字形库自检 4c；参校本对照 4d。
---

# 4a 待审压缩（循环）

> **一页版流程**：[4a 分析与操作流程](../../knowledge/4-反馈迭代/4a-分析与操作流程.md)（分析→分桶→做法→写事件→报数→出口自检，吸收 12-13～12-15 实跑）。下面是 skill 的逐步提示。

只写顺序、判断和入口；命令参数现查（`guji feedback -h`），逐步命令表在 `guji-iterate` 的 [proofing](../guji-iterate/references/proofing.md)。总图见 [第四步主流程](../../knowledge/4-反馈迭代/主流程.md)，这条线的指示与痛点见 [GM4 线](../../knowledge/4-反馈迭代/GM4线-指示与经验.md)。

## 入口检查

- book-text `text_version` 在 0.x（≥1.0 走 4e）；该册已在 book-text main，待审单已上线（这是第二步的事，不属 4a）。
- 书线交来第三步残留清单（TSV，放书仓 `reports/`）：仍开着的待审格、专名 `new_candidate`／`ambiguous`、未过验收线的类别。

## 顺序（一轮）

1. **包与单对齐（多数时候不用做）**：最新包一般在前面跑单时已自动做收轮检查并标 main，已上过站的册会自动 `land`，所以不用手动换包。只在两种情况处理：补跑出了新包而待审单没刷新（先核「待审单版本＝现 main 包」，再 `guji land <册> --text-id <书ID>` 先计划后 `--apply`）；格号变了（只走格级对照表 `guji feedback swap …`）。批量先 `--no-publish`，发站由规划线统一发。
2. **落票**：收单归定时收单线，书线不手跑 `collect`；自己写事件后 `db sync`。
3. **分层**：`guji pending-stats --ws <书ID> --text <书ID> --vols 1-120 --book <书名> --out <目录>`（`--ws` 是书 ID 不是路径；`--book` 取书级文意字组；不用本机 pull 库），**先看缺件 C01 与 unknown 是否为 0**，非 0 先补件或补规则，其余数字暂不当基线；再按原因码对[每码下一步](../../knowledge/4-反馈迭代/待审原因码-校准与每码下一步.md)派活。页内待审 ≥5 格的先按页体检，别一律重跑（[待审分诊](../../knowledge/4-反馈迭代/待审分诊-按类决策.md)）。
4. **标签不准先看图**：占比反常的码，随机抽格看图核对「标签说的根因对不对」；切分类只信人核（[待审标签与随机看图审计](../../knowledge/4-反馈迭代/特殊情况/待审标签与随机看图审计.md)）。标签不准随时改，不等攒够。
5. **按码分路做（在待审格上做，不退回）**：做法与 2b–2d、3a 一样，区别只是对象从「整册产物」变成「待审格」，改动用事件或只对待审格局部重放，不整册重来。
   - 取数小批法：只 pull 涉及册（`guji db pull --vol <册…> --no-glyph`；不带 `--vol` 会拉整库约 25 分钟）；要逐格上下文只检出需要的 book-text（`--filter=blob:none --sparse`＋`sparse-checkout set --no-cone 'Book/v/k/0/<书ID>/default/*.char.json'`，整仓 11G）；cells.tsv 已带 `u`；待审里文意类归属：jys（己已巳）、ry（日曰）、qg（千干）、wushu、wm 都走 3a 文意判（`guji text wenyi-batch`）；参校缺字格（R01／R02）用开放填字＋`gate --require-machine`。
   - 缺件（C01）：补件重跑，不进人审。
   - 切分、列没对上：用 2b 的钉子、重切、`seg check`（[guji-step2b-cut](../guji-step2b-cut/SKILL.md)）；库缺字、认不出：2c 入库（[guji-step2c-glyphlib](../guji-step2c-glyphlib/SKILL.md)）；形近字组、码位：2d（[guji-step2d-near-groups](../guji-step2d-near-groups/SKILL.md)）；靠文意的：3a（[guji-step3a-judge](../guji-step3a-judge/SKILL.md)，高置信即放，混用字组按文意）。
   - 参校差异、参校无字：先看是不是夹注半格或对位断了（页级补位），再第二文字证人；剩下的网站待审给人点。**AI 二选一盲判已停，网站二选一卡已撤**。
   - 形近对：先读[形近字组总览](../../knowledge/形近字组总览.md)；[从待审格分析](../../knowledge/4-反馈迭代/形近字组-从待审格分析.md)；新对第一次出现就登记。**异义字对的待审格交 3a 文意多数票直接放行**（`templates/near-groups/majority_pipeline.py`：scan→prep→三路盲判→agg→manager `feedback.majority`）；**不带组的格要反查**（看板只统计带 grp 的格）；异体对只登记、留待审。
6. **选改法**：钉子（写事件）＞局部重跑＞整册重跑；只改判字名单只对待审格单跑（[不重跑改走待审单](../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md)）。改动先小批证明放错字 0、变坏 0，再批量。
7. **写事件、推库、读回**：confirm 事件带 u 与 level／by／channel，AI 级过 `release_gate`；推库后 `unpushed=0`；再数网站 `cells` 当下一轮基线（[口径与报数](../../knowledge/4-反馈迭代/待审口径与报数格式.md)）。报数拆「改标／对账关单／真减少」。

## 4a 出口

C01 与 unknown 为 0；每个原因码都有落点（已修、已按对应小步的做法处理完、或确定留人）；剩下全是要人点的格 → 4b。大套书不要求归零（[分档推进](../../knowledge/4-反馈迭代/大套书分档推进与4a闭环.md)）。

## 坑

- **12-16 起人裁/confirm 改走新表 text_decision**（`/v1/decision/submit`）；写事件、撤事件、对账命令以[撤事件与推库闸](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)第三节为准，切换后别再往 events 追加 confirm。

- 事件写了格没离开待审：查 [一条规则](../../knowledge/4-反馈迭代/特殊情况/AI级裁定要写confirm事件才离开待审.md)四条（kind=confirm、（册，u）、v 在集合内、level 对）；写 `ctx_ruling` 不落定。
- 配对一律（书，册，u），u 取现行账（`guji uid show`）。
- 补跑出包后待审单不自动刷新，先收单再外推数字。
- 标 main 对上过站的册会自动 `land` 并发站；批量前设 `GUJI_AUTO_ONLINE_LISTS=0`（[收单推库发站的坑](../../knowledge/4-反馈迭代/特殊情况/收单推库发站的坑.md)）。
- land 前仍挂着 AI confirm 的条目会被当已放行关掉；要重开复核先撤 AI 事件（[land 与收尾的坑](../../knowledge/4-反馈迭代/特殊情况/land与收尾的坑.md)）。
- 版本、组配置、设置攒成一档再重放，在途单先停再升版，别重复交单。

## 脚本与页入口

| 要做什么 | 用什么 |
|---|---|
| 分层、按页体检、逐格分路 | `guji pending-stats`、`templates/page-scan/`、`templates/pending-triage/` |
| 形近对按字对扫 | `templates/near-groups/pending_near_scan.py`；字组缺件 `scripts/near_groups_readiness.py` |
| 取图看格 | cv `crop_cell_by_key`（`box='char'`，右上原点）；`guji text crops` |
| 对账 | `guji pending-parity`、`guji pending-settle`（先不加 `--apply`） |
| 推库闸、撤库体检 | `scripts/sync_void_precheck.sh`、`templates/sync-void-check/` |
| 人点的页（Artifact） | `guji review-pages build …`，规则见 [人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)；不手写 HTML |

## 经验页

[原因码](../../knowledge/4-反馈迭代/待审原因码-校准与每码下一步.md)、[压待审通用做法](../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md)、[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)、[写事件与落票的坑](../../knowledge/4-反馈迭代/特殊情况/写事件与落票的坑.md)、[落字四步](../../knowledge/4-反馈迭代/落字到book-text四步与F0-L0成因码.md)。

## 要问用户

流程内的事（标 main、land、推库、撤 AI 事件、发站）直接做、做完报一行（总则第三节）。要问：新放行档或新阈值、新增混用字组、码位真归一／暂归一、花钱超 30 美元、不可恢复的批量永久删除。单个字拿不准不问，挂网站待审。
