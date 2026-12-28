---
name: guji-step3-text
description: 古籍第三步「文意与知识」（guji text）的分步向导与路由（3a 文意判字→guji-step3a-judge，3b 标点→guji-step3b-punct，3c 专名→guji-step3c-entity）：3a 文意判字（日曰、己已巳、千干等靠文意才能定的形近字）、3b 标点、3c 专名。用户说"第三步""文意判字""3a／3b／3c""AI 读文意""标点""书名号引号""专名""人名地名官名""punct／entity 线""rulings-hits""文意先于网站人审""第三步出口""残留清单""交第四步"时用。出 v0.1 前的少见字、形近字用 guji-step2-pipeline；判不了的格上网站人审用 guji-step4-feedback。
---

# 第三步　文意与知识（3a–3c）

**这页是路由加三步共用规矩的手册**：入口、顺序、每批固定动作、出口、停下来问的条件都在本页；各小步的命令和判断表在各自 skill，走常见路径开对应小步 skill 即可。依据在 [第三步主流程](../../knowledge/3-文意与知识/主流程.md)、[总则](../../knowledge/总则.md)、[3a 一页纸](../../knowledge/3-文意与知识/3a当前口径一页纸.md)。做法细节以 manager 主文 `wiki/文意与知识/文意判字标点专名合并判定.md` 为准，规格与出口见 `doc/3-文意与知识/README.md`、`验收标准.md`。命令随版本变，用 `guji text commands` 或 `guji_command_lookup` 查。

v0.1 之后，AI 读整段文意，一遍判三件事：

| 小步 | 做什么 | 谁来读 |
|---|---|---|
| 3a 文意判字 | 日曰、己已巳、千干等靠文意才能定的字；形近字组里的全部异义字对（三路盲判，全同且都高把握才放） | [guji-step3a-judge](../guji-step3a-judge/SKILL.md)；一小批格书线自己判用 [guji-step3a-wenyi-batch](../guji-step3a-wenyi-batch/SKILL.md) |
| 3b 标点 | book-text 的 punct 线 | [guji-step3b-punct](../guji-step3b-punct/SKILL.md) |
| 3c 专名 | 人名、地名、书名、官名匹配 book-index 实体 | [guji-step3c-entity](../guji-step3c-entity/SKILL.md) |

## 入口检查

- 本批已出 v0.1（2e），book-text 在 main，待审单已上线；册配置冻结。
- 页序正确。页序乱的册先出读序表，按读序拼正文，缺页接缝处硬断句。
- 字符线之后若有改字：单字替换只修锚点；增删字、整句改须重标（见 3b 第 8 步）。

## 一批的顺序

1. **定范围**：3a 只判登记的文意字组（名单读 cv `config/near_groups/wenyi.json`），组外格留待审，不交 AI；先 3a 的疑问格，再 3b／3c。
2. **3a**：[guji-step3a-judge](../guji-step3a-judge/SKILL.md)（取清单→两路独立判→过放行闸→写 confirm 与 ai_notes→推库读回）。
3. **3b、3c**：默认与 3a 同遍做；无 3a 疑问格时标点专名可一遍同出；也可 3a 先行再标（试行中，先问用户）。
4. **每批固定动作**：
   - 两路独立会话判，管线本身不调 API；机器校验必做，通过才写。
   - 写完 3a 裁定跑 `guji text rulings-hits`，查「仍在问却有裁定没命中」的格，别以为推了就生效。
   - 推库后核 `unpushed=0`，再数待审（`/api/pending` 的 `cells`）。
   - 每格写 `ai_notes`；没放行的不记 `released`。
5. **出口**：判字、标点、专名都落进 book-text（main）。**不要求 100%**，允许少量残留（用户 12-12 定）；残留列清单交第四步（TSV 放书仓 `reports/`：开着的待审格、专名 `new_candidate`／`ambiguous`、未过验收线的类别；生成脚本 manager `tools/dianjiao/residue_list.py`）。判不了的留网站待审（4a 压缩、4b 归零）；是切分或识别的问题，退回 2b／2c／2d，不在本步补。

## 共用规矩

- **只有 3a 能改字**，写裁定库、重放进 book-text；3b、3c 写 punct、entity 两线，不改字。
- **人裁高于 AI**：AI 结果不覆盖已有人裁和手改格，冲突逐格报给用户；AI 自判票不得写成人裁（`actor=model`、`level=ai`）。
- 文意判当人裁质检用时，金标不进提示词。
- 提到某格一律用「册＋u」；裁定事件名 `char_decide`；已出 v0.1 的册不整册重跑，直接改待审单。
- **AI 放行口径**会改，**不在本页抄**，一律读 [3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md)。要点：AI 文意高置信（两路同字都 high）就放，中置信 ≥1、低置信 ≥2 个其他证据；AI 不看图；硬拦项（搭配矛盾、按刻形记的字对、专名里的混用字、二选一盲读、看图与文意相反、`diff_hold`、异体对等）不放；所有写 confirm 的路径过 `release_gate`。
- **不再按书、按波抽查，也不再按书做标点专名验收抽样**（用户 12-13 定）；质量靠一次性金标与规则改动时的回放。
- 刻形与文意相反：混用字组按文意，其他字按刻形（[总则](../../knowledge/总则.md)第五节）。

## 判断表

| 情形 | 去哪 |
|---|---|
| 格在登记的文意字组里 | 3a（judge） |
| 格不在登记组：切分、识别问题 | 退回 2b／2c／2d |
| 格不在登记组：别的 | 留网站待审（4a） |
| 形近字组全部异义字对的大批待审格 | 三路盲判（[4a 的 near-groups-majority](../guji-step4a-compress/references/near-groups-majority.md)） |
| 一小批（几十格）要书线自己判 | wenyi-batch |
| 标点、专名 | 3b、3c |
| 要改字 | 只能 3a；标点专名线发现错字回报，不自己改 |
| 页序乱 | 先读序表，不硬标 |

## 什么要问用户

项目内会话按[总则](../../knowledge/总则.md)第三节：流程内的事（放行、写事件、推库、撤自己这批的 AI 事件）直接做、做完报一行；项目外用户按 `guji-iterate` 的「写操作」一节先问。本步**要问**：

- **新增混用字组登记**、新放行档或新阈值、码位真归一（新增异义组不用问）；
- 3a 先行再标（试行中）的分遍做法；
- 花钱超 30 美元的批量调用（3a 判字本身不用估数量与费用、不用先报，用户 12-13 定）；
- 标点体例变更、新增实体类型、批量建档的朝代口径；
- 要改 guji-format 规范：不自己改，先告诉用户。

不用问：AI 与已有人裁冲突但确有依据要推翻（人裁本身错、刻形／文意规则明确）的，直接改、留痕、做完报（12-10）；建实体小批量直接在 book-index 建，大批量交实体库项目，地名暂不建。页序对不上先修页序。

## 坑

- 写了裁定但格仍待审：查 `rulings-hits`（窗口键、版本不认）；裁定落库只写裁定库，字进 book-text 要等换包／collect。
- 待审数只认网站口径（`/api/pending` 的 `cells`），报数带口径与时间。
- 多个会话同改一册 entity.json／punct 容易冲突：从 origin/main 新分支重做脚本，推后立即合。
- 各书自己跑第三步，GM3 不批量代跑。
- 3b、3c 目前没有 `guji text` 生产命令，走 `tools/dianjiao/` 脚本。

## 经验页

主路径见 [第三步主流程](../../knowledge/3-文意与知识/主流程.md)。各册试点数字、踩坑、放行口径都在本仓经验页：[3-文意与知识/](../../knowledge/3-文意与知识/)（[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)、[GM3 线](../../knowledge/3-文意与知识/GM3线-指示与经验.md)），随仓增长：有就读，没有不要因此停下。
