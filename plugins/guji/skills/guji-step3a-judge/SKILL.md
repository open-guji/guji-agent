---
name: guji-step3a-judge
description: 第三步 3a 文意判字的做法：两路独立判、统一四步放行（硬拦项→置信度→其他证据→记录）、混用字组、写 confirm 与 ai_notes、rulings-hits 读回、放行后盲抽查。用户说"文意判字""3a""AI 判字""放行""高置信""混用字组""己已巳""日曰""千干""戍戌""写裁定""ctx-ruling""rulings-hits""release_gate""这批格按文意判""放行口径""硬拦项""ref_gap""diff_hold""多数票"时用。标点用 guji-step3b-punct，专名用 guji-step3c-entity；一小批格书线自己判用 guji-step3a-wenyi-batch。
---

# 3a 文意判字

**这页是可直接照做的手册**：顺序、判断表、阈值、停下来问的条件都在本页；证据种类全表与 ref_gap 例外细节在 [references/release-evidence.md](references/release-evidence.md)；一批格的完整命令在 [guji-step3a-wenyi-batch](../guji-step3a-wenyi-batch/SKILL.md)，形近字三路盲判命令在[4a 的 near-groups-majority](../guji-step4a-compress/references/near-groups-majority.md)。依据与数据在 [3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)（唯一口径说明，冲突以它为准）、[一页纸](../../knowledge/3-文意与知识/3a当前口径一页纸.md)、[第三步主流程](../../knowledge/3-文意与知识/主流程.md)。命令参数现查（`guji text -h`）。

**3a 做什么**：待审格里靠文意才能定的字，由两路独立的 AI 只看上下文盲判，过放行闸就写 AI 级 confirm，不过的留网站待审并写 `ai_notes`。**只有 3a 能改字**；3b、3c 不改字。

## 入口检查

- 新册（2026-12-30 起）：2d 出口判停通过（`guji text launch prepare … --gate-only`）、2d ★main 已标且身份账 `u` 已建、册配置冻结、页序正确，并已跑 `guji text stage-export` 导出本地暂存（不需先出 v0.1 或开网站待审）；已上线老册照旧兼容 `book-text`＋线上待审单。
- **范围先看字组**（用户 12-13 定）：3a **只判登记的文意字组**（己已巳、日曰、千干〔含千干于〕、戍戌、予子于；未末是 partial，先由 2d 字组模型看字形，分不清再按文意）。名单以 cv 仓 `config/near_groups/wenyi.json` 为准（global→series→book→vol 四层，低层覆盖高层），不抄名单。**组外格留待 3d 后进网站人审，不交 AI、不为它们写 confirm**（含整理本无字的 ref_gap、残缺行、卷首题名行、机器首选与整理本相同的普通字）。取格时看机器首选、整理本字、候选字，任一方属登记组就算组内。
- 已放行的组外格暂不撤；要撤用 `ruling_void --kind confirm --batch <批名>`。

## 一轮的顺序

1. **取清单**：新册直接从本地产物包扫：`guji text near-wenyi scan --from-pack <产物根> -w <工作区> …`（零 D1 查询，自动补 `u`、候选与 `align_ref`）；已上线老册照旧读线上待审单。判之前先 `guji text rulings-hits` 看哪些格已有裁定；**有人裁的格不动**。提到某格一律「册＋u」。
2. **两路独立判**：两个互不共享上下文的子会话（主线程直接开，子会话不能再开子会话）。只给前后各 25 字、待判格遮成「？」，**不给机器首选、整理本字，不联网，AI 不看图**。答案是一个字或「无字」，各带 high／mid／low；「两读皆通」单独标。主会话判一次＋子代理判一次、共享上下文不算两路。一小批格直接走 `guji text wenyi-batch`（新册 `prep --staging <暂存> --pre-launch`，见 wenyi-batch skill）。
3. **过放行闸**（每格都这样走，没有例外路径）：

   ```
   硬拦项命中 → 不放
   高（两路同字且都 high）          → 放（0 个其他证据）
   中（两路同字，high/mid 混）       → 要 ≥1 个其他证据
   低（任一路 low／只有一路／无答案） → 要 ≥2 个其他证据
   两路字不同                       → 不放
   ```
4. **写事件**：`guji text ctx-ruling write`，**先 `--dry-run`**；两路都是文意时加 `--wenyi-2lu`（把第二路的字与把握写进裁定，缺它会提示「只有一路」）。放行格另写 `kind=confirm`（`level=ai`、`channel=llm`、`actor=model`、`by` 写线名、带 `u`、`anchor.source_rev`），**不写 `payload.source: llm`**（会被当模型判断而不扣待审）。所有写 confirm 的路径都过 `collect.release_gate`，不绕闸直写。每格都写 `ai_notes`（放行与不放行都写）；没放行的别记 `released`。12-12 起单字 confirm 落 `decisions/pending/`，由 `db sync` 交服务端。
5. **推库与重放读回**：`guji db sync --dry-run --only <事件文件…>`，看 local_changes 有数、remote_changes 空，再真推并核 `unpushed=0`。
   - **未出 v0.1 新册**：**仅重跑 CV 末步 `char_decide`**（CPU，不动切分、`u` 不变）→ 升为后 3a ★main → 重跑 `guji text stage-export` 刷新暂存 → 跑 `guji text near-wenyi readback --staging <暂存>` 与 `rulings-hits` 确认放行字已全落地，再交 3b／3c／3d。
   - **已上线老册**：照旧重取 `/api/pending?book=<书id>&vol=<册>` 的 `cells` 并跑 `rulings-hits`（字进 `book-text` 等换包／`collect`）。
6. **质量**：**不再按书、按波抽查**（用户 12-13 定）。质量靠一次性金标（用户标、存 dataset）与规则改动时用 `release_bench` 回放；放错数异常就停该类并回报 GM3。要抽样也必须盲看（不见 AI 字、参校字、机器首选）。

3a 不用单独估数量与费用、不用先报（用户 12-13 定）。

## 硬拦项（不论置信度，命中就不放）

| 项 | 一句话理由 |
|---|---|
| 与前后字搭配矛盾（干支「癸己」、千干词例、日曰词例） | 只拦不放；干支序列是三路判错的主因（`collocation_guard.py`） |
| 按刻形记的字对（`carve_pairs`／书配置 `ref_carved_pairs`）与机器首选或整理本成一对（混用字组的字除外） | 文意判不出刻本刻的哪个形（剌/刺 19 格 AI 全错） |
| 人名、号、地名、书名里的混用字（`in_name=true`）；任一路判为人名地名 | 无从按文意判，留人审（千干「安叔千」AI 判错） |
| 二选一盲读（`pick2`） | 答案按构造在机器首选／整理本之中，不是独立证据 |
| 看图读法与文意字不同（`vision_dissent`，混用字组除外） | 图上有明确不同读法 |
| 机器首选≠整理本字、二者不同义、不同属一个形近组，AI 只在两者里盲二选一（`diff_hold`）；参校质量 high／mid 且 AI 字＝机器首选时放宽 | 人裁机器 48%／参校 39%／都不是 14% |
| 异体对、`ref_ocr_diff`（二选一盲判已停）、字库缺字、乱码与切分类（`garble_gate`、`ref_lacuna`、`occluded_no_ref`）、两读皆通 | 不是文意能解决的，回 2b／2c／2d 或留人审 |
| 候选里没有 AI 字（`out_of_cands`，如己已巳组候选漏掉「己」） | 不自动放，交人审 |

**ref_gap（整理本无字）**：高置信也放；**但 AI 字推翻机器首选（AI 字≠机器首选、整理本无字）一律不放**（GM3 12-15；混用字组与 K 档除外；史記按书例外，细节见 references）。组外字不判。

## 字组附加规则

| 字组 | 做法 |
|---|---|
| 混用字组：己已巳、日曰、千干、戍戌、天夭等（以 `wenyi.json` 为准） | 只按文意、AI 不看图；高置信直接放，不要求与机器首选同组；人名号地名里的留人审；不当字形金标。**新增混用组必须用户拍板** |
| 己已巳、千干于、予子于（文意中档） | 中置信也放（裁定带 `mid_relax=true`，官方提示词重判 4 次同字，两路同字且都 high／mid，非专名、非两读皆通） |
| 混用字与全部异义字对的大批待审格 | 走三路文意盲判：**三路全同且都高把握才放**（12-23 起；2:1、含中低把握退待审），另要在授权组内、搭配不矛盾、没有一路判名。按普通 AI 放行写。命令见 4a 的 near-groups-majority；放行后大太、几凡、傅傳、十干抽样 |
| 未末（partial） | 先 2d 字组模型看字形，分不清再走本页第 3 步 |
| 夹注半格 | 同正文；夹注数字格（索引、目录）靠序列钉死（E7，见 references） |
| 判无字 | 两路判无字都 high 才放；写 `v=nochar_ack`、`level=ai`、`basis=ai_nochar`、批次名带 `nochar`，不写 □ |
| 整理本无字、机器首选空（目录、人名页） | 字形库库首位 cov ≥0.99 且领先 ≥0.05 时一个算两个证据（E5+） |

## 要问用户

流程内的事（放行、写事件、推库、撤自己这批的 AI 事件）直接做、做完报一行（批次名、放行/留审各几格、怎么撤）。**要问**：新增混用字组登记、新放行档或新阈值、码位真归一、花钱超 30 美元。AI 与已有人裁冲突：人裁高于 AI，不自动覆盖；确有依据要推翻（人裁本身错、刻形／文意规则明确）直接改、留痕、做完报（12-10）。单个格拿不准不问，留网站待审。

## 坑

- 批量修复一律按 `u`，不按格号；u 是身份号不是位置号，取字按页→列→cells 读序。
- 自判票不得写成人裁：`cellvotes` 缺省写 `level=human`，AI 一律 `actor=model`、`level=ai`。
- **三路同字、两路一致都不是独立证据**（错误相关约 5 倍）；干支序列、人名号里的字最容易错。
- 异体字写**刻形**不写正字（圗不改圖）；AI 常把异体写成通用字，要归一到库形。
- 刻形与文意相反：混用字组按文意，组外一律按刻形。
- 判不了的留网站待审；上线后不整册重跑，直接改待审单。
- 写了裁定格仍待审：查 `rulings-hits`（窗口键、版本不认）。
- **冷启动不要为 3a 开 `char_decide.wenyi_read`**（首轮不用；`wenyi-batch` 写的是 ctx_ruling／confirm／ai_notes，不写 wenyi 缓存，开不开都不影响它放行）。
- 种子（`source=cold_start_char_card`）不再算人裁压 AI 放行（manager dev b3ec45c）。
- `guji db pull --force` 会丢本地未推事件：写完先 sync 再 pull；推库前 manager ≥0.6.43。
- 子会话读材料用倒序容易把理由串位：B 路改打乱序并核对 why 与上下文。
- 各书自己跑 3a，GM3 不批量代跑。

## 脚本与命令

| 要做什么 | 用什么 |
|---|---|
| 写裁定、读回 | `guji text ctx-ruling write`、`guji text rulings-hits` |
| 一小批一条龙 | `guji text wenyi-batch prep／gate／finish`（见 wenyi-batch skill） |
| 形近字三路盲判 | `templates/near-groups/majority_pipeline.py`、manager `feedback.majority` |
| AI 放行一条龙（带闸） | `templates/ai-release/ai_release.py`（带 `--gate`、`--book-text`；不加 `--apply` 只报） |
| 单字图（给人看） | `guji text crops` |
| 放行规则回放 | `tools/dianjiao/release_bench.py`、`release_baseline.py` |
| 搭配硬检查 | `tools/dianjiao/collocation_guard.py` |

## 经验页

[3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)、[一页纸](../../knowledge/3-文意与知识/3a当前口径一页纸.md)、[混用字组规则](../../knowledge/3-文意与知识/混用字组规则.md)、[AI 放行口径与留痕](../../knowledge/3-文意与知识/AI放行口径与留痕.md)、[第二证据与放行回测](../../knowledge/3-文意与知识/特殊情况/第二证据与放行回测.md)、[定字金标与抽查做法](../../knowledge/3-文意与知识/定字金标与抽查做法.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)、[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)。
