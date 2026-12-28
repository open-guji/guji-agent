---
name: guji-step4b-clear
description: 第四步 4b 待审归零：4a 压完后剩下的格由人在网站待审单上选字清零。盘点剩余格、先查能不能不让人点、分流（留网站待审／出审阅页标注页）、出页前后检查、Book 排队、读回落事件、pending-parity／pending-settle 对账、出口。用户说"4b""待审归零""待审清零""人点选""出标注页""出审阅页""给用户点""Book 排队""parity""人审""读回""人裁"时用。压待审用 guji-step4a-compress。
---

# 4b 待审归零

**这页是可直接照做的手册**；为什么这样分流、人点的可靠性与工作量估算在 [4b 分析与依据](../../knowledge/4-反馈迭代/4b-分析与操作流程.md)；出页的版式、取图口径、踩坑细则在[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)（**出页前读一遍**）。

人审的终局在网站：用户或会员在网站待审单上选字清零。**4b 做的是把人要点的格组织好、把结果读回对账，不代人判字。**

## 入口检查

4a 出口已满足：C01 与 unknown 为 0、每个原因码都有落点。**切分关**：整册 `col_exact ≥0.95` 且 `seg check` 在 ≥1 倍原图放大复核无真错——没过不出人审页（坏切分上的字形、形近、文意待审全是无效劳动）。

## 一轮的顺序

```
盘点 → 能不能不让人点 → 分流 → 出页前检查 → 排队/发页 → 读回落事件 → 对账 → 出口
```

### 1 盘点剩余格

- 取现网数：`/api/pending?book=<书id>&vol=<册>` 的 `cells`；按 `pending_reason`（及 `pending_reason_kind`）、字对、册、页统计。
- **人的工作量按「决定数」估，不按格数**：同簇同字对一次判断可写几十个逐格事件；按「册，字」「字对」「簇」归并后数一数需要几个判断。出页预算看决定数。

### 2 先查：能不能不让人点

这一步最省人力，**每次出页前必做**：

| 格的类型 | 先走 | 走不通才人点 |
|---|---|---|
| 混用字（己已巳、日曰、千干、戍戌…）、异义字对 | 3a 文意三路盲判（[4a 形近字桶](../guji-step4a-compress/references/near-groups-majority.md)）；**混用字不上人审页**（人按印出来的形点，与文意口径冲突） | 人名地名、`isname`、三路不全同或不都高把握 |
| R02 `ref_absent` 参校无字 | 3a 文意高置信即放 | 中低置信无其他证据 |
| lib_missing 新字 | 2c 的快审页（[按字出 char_card 页](../../knowledge/4-反馈迭代/特殊情况/lib_missing新字快审-按字出char_card页.md)） | — |
| 整理本无此字、库首选分高、看图一致 | 「库首选预填、人只点错」核对页（`templates/lib-confirm-page/`）；**先看 3a 能不能放** | 夹注半格、切分可疑的格不放这页 |
| ref_ocr_diff | 第二文字证人排序（`templates/ref-witness/`，只排序不放行） | 人点（没有可放行子类） |
| 异体对 | 只登记，留网站待审，不出页 | 有空逐对训练 |

### 3 分流

- **零散格**（同类 <5 格、无簇）：**不出页**，留在网站待审单上，人在网站直接点；**单个字拿不准不在会话里问用户**，也不出单格决策卡。
- **成簇或要定口径**（同字对／同簇 ≥5 格、一次性金标、整类要定口径）：出审阅页或标注页，走 Book 队列（见下）。
- 页型（`guji review-pages build <页型>`，一律用模板库，**不手写 HTML**；skill `review-artifact` 管一次性样本页）：

| 页型 | 用在 |
|---|---|
| `char_card` | 按字出卡（lib_missing 新字、簇判字） |
| `char_grid` | 库首选预填、人只点错的核对页 |
| `lib_audit` | 4c 字形库自检的簇审 |
| `seg_cause` | 切分归因（只信人核） |

### 4 出页前检查（逐条）

1. 切分关已过；页上每格切分逐格复核（含手钉列），切错的先钉好再出；交付说明写「已做逐格切分复核，N 格，钉了 M 格」。
2. 每格带**整列图（上下各 1 字、目标格红框）**与「改成…，直接填字」；缺列图的格先 `guji source pull --vol N` 取原图，`review-pages crop --shrink-dir …` 裁，不要拿紧框单字图出「切分有问题」选项。
3. **取图口径**：右上原点；画框用字框 `bbox_page`（`box='char'`），不用格框 `quad_page`；统一入口 cv `crop_cell_by_key`；出页前抽几格放大看红框是否贴字。字框偏小的格（淡笔画）改用格框加列图。
4. 按簇判，一页 ≤15 格或 15 分钟；建议字是简体时并列繁体。
5. 文意组不上页（见第 2 步）。

### 5 排队与发页

- **人标预算走 Book 标注队列**：原线交材料（待标格清单：册、u、AI 与机器候选、格图），Book 出页，用户点完 Book 读回、核对格数、通知原线。GM 线的人标一律在 Book 排队，不各线找用户。
- 发前自测：往页面 db 写一条测试文档→读回→删掉；发布带 `capabilities {"db":{}}`；发布后在浏览器真点一格读回，**没读回不发**。

### 6 读回、落事件、推库

1. 读回：`ArtifactData list`（`i_*` 是逐格裁决，`s_*` 是页文档；一簇只记代表格，要簇到成员的对照表再扩到每一格）。
2. 落事件：`guji review-pages pair-events <页型> --items … --results … --book …`，先 dry-run，确认后 `--apply --batch … --reviewer …`。点选算用户人裁：`level=human`、`by` 为点按钮的人、`channel=console`；AI 自判仍记 `ai`。`channel` 只能取 console／web_vote／opinion／script／llm／vision，写 review_page 会被推库整批拒收。
3. **12-16 起人裁／confirm 改走新表 `text_decision`**（`/v1/decision/submit`），命令以[撤事件与推库闸第三节](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)为准，切换后别再往 events 追加 confirm。
4. 事件缺 `u` 会被中心库拒收，先 `guji uid stamp <文件> --write`；`guji ctx-ruling write` 要带 `-w`。
5. `GUJI_ACTOR=<署名> guji db sync`，核 `unpushed=0`。**改字形库只走 `glyph_audit` 事件**，不手改；推库前看 `db push --with-glyph --dry-run` 的 voids，要作废人裁的清单交用户点头后带 `--approve-voids`；推完 `guji db status` 看 behind=0。

### 7 对账与流转

- `guji pending-parity` 对不上先 `guji pending-settle`（先不加 `--apply`）；报网站 `cells` 数，格式见 [4a 报数](../guji-step4a-compress/SKILL.md)（改标／对账关单／真减少三栏）。
- 人点完后：网站**先扣数**，book-text 经定时落票先进 dev、次日合 main——别只看 main 就说没落，点选结果与 book-text 的差距要等收单落 dev。
- 同一格同时出在 AI 批与人批里，按（册，u）比对去重（`GUJI_AI_EXCLUDE`）。

### 8 出口

网站 `cells` 为 0（未上站册另注）。剩余若有「看不清」「切分有问题」：**退回对应小步（2b 重切、2c 入库）重做，不强落**。

## 要问用户

出页让用户点属于「人标需求」，在 Book 排队、每批 ≤15 分钟。落事件、推库、对账直接做。要问：作废人裁的清单（`--approve-voids`）、码位真归一／暂归一、新增混用字组。

## 坑

- **页设计缺陷产生的假人裁**（候选里没有真字、小图太紧被当切分错）比不出页更糟；只有紧框格图没有整列图时「切分有问题」会被大量点中，出页前向原线要整列图。
- `channel` 写 review_page 整批被拒；点选结果别手写 `level=human` 之外的人名。
- 清单是快照，**落事件前对实时库核已有人裁**：一部分格可能已被网站人点或别的批次落定，已落定的剔除。
- 〓缺字参考本打不出≠原书无字，不写阙字，看图后再定。
- 误撤人裁的教训：删人裁前出受影响格清单，「该格唯一或最新的人裁」不能随批删（康熙 03 册 479 行曾被误删）。

## 脚本与入口

`guji review-pages build <页型>`、`guji review-pages crop`、`guji review-pages pair-events`；`templates/lib-confirm-page/`（库首选预填）；`templates/review-page-ctx/ctx_strips.py`（列图条）。

## 经验页

[4b 分析与依据](../../knowledge/4-反馈迭代/4b-分析与操作流程.md)、[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)、[待审口径与报数格式](../../knowledge/4-反馈迭代/待审口径与报数格式.md)、[一格怎么离开待审](../../knowledge/4-反馈迭代/特殊情况/AI级裁定要写confirm事件才离开待审.md)、[撤事件与推库闸](../../knowledge/4-反馈迭代/特殊情况/撤事件与推库闸.md)。
