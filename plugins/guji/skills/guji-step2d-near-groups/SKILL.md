---
name: guji-step2d-near-groups
description: 形近字组（形近字、异体字、字族、混用字组）在各步怎么处理的总入口：2d 非 AI 判法、3a 文意、4a 从待审格挖字对、登记表与书配置开关、聚类—标注—训练分类器流水、码位结局、单边倒对批裁。用户说"形近字""形近字组""字组""字族""异体对""己已巳／日曰／千干""没登记的字对""聚类定名页""训分类器""pair_clf""family""单边倒""前移登记"时用。GM2（第二步）与 GM4（第四步）共用；只属某一步的做法在各自 knowledge 页。
---

# 形近字组怎么处理（GM2、GM4 共用）

> **添加、优化形近字组一律照统一流程 [guji-near-group-flow](../guji-near-group-flow/SKILL.md)**（用户 12-29 定，所有书都走）；本 skill 留作各阶段设置和旧做法的细节。
>
> **先读总文件夹 [形近字组](../../knowledge/形近字组/README.md)**：[总览](../../knowledge/形近字组/总览.md)（分类、分层、各步分工、放行门槛、登记）、[字组与模型总表](../../knowledge/形近字组/字组与模型总表.md)、[口径沿革](../../knowledge/形近字组/口径沿革.md)、[看板与监测](../../knowledge/形近字组/看板与监测.md)。找某一步的页面、脚本、模板看[材料总目录](../../knowledge/形近字组/材料总目录.md)，找某本书的特别设置看[各书特例](../../knowledge/形近字组/各书特例.md)；新材料写完去那里登记一行。
>
> **速通**：下一个字组从收数据到开放行，按 [references/fast-track.md](references/fast-track.md) 的 12 段走（命令、门槛、耗时、谁拍板）。

本 skill 只写**判断顺序、设置在哪、该走哪条路**。规格以 cv `doc/4-定字/字组/`（方法论、登记表）、manager `doc/参考/`、`wiki/自动化流程/` 为准，这里链回去不抄。

## 12-14 起的分类口径（用户定，覆盖下文与它冲突处）

- **异义字对**（换字句意变）：不真归一、不暂归一，**一律交 3a 文意三路盲判**，三路全同且都高把握就放，其余退待审（不看图；人名地名留人审；门槛见总览第五节）；没有模型的书不卡，走默认流程。
- **异体对**：先登记成异体、不处理，自然留待审，有空逐对训练；只有字形特别像且字少才暂归一（不训模型）。
- 关系按「对」定：同一组里可以既有异义对又有异体对，查一对用 `guji policy near <书> <两字>`。
- 新字对登记：异义→cv `shape_pairs.json`（不用问用户，另加进 manager `majority.GROUPS` 才能放行）；异体→`shape_pairs.json`＋`type_override.json`；混用字→`wenyi.json`（要用户拍板）。细节与命令见总览第六节。
- 找下一波：看板＋反查不带组的待审格（`templates/near-groups/majority_pipeline.py scan`），见总览第八节。

## 先问三问（换书不变，Sheldon 定）

1. **同义还是不同义？** 把这一格换成另一个字，句意变不变。不变＝同义异体（`variant`，**按刻形录**）；变＝不同义形近（`near`，**按文意定**）。通假、古今字算不同义。拿不准就自己查教育部《異體字字典》、汉典、字统网，不逐对问用户（用户 12-28；标准见总览第七节）。
2. **刻形分不分得开？** 可分（有规律）／偶尔可分（`partial`，先看图、看不清回文意）／混用（`mixed`，图上不可能分，只按文意，**新增混用组要用户拍板**）。
3. **有没有可信的参照？** 参校本（整理本）在这对字上可不可信要按书、按对用金标打分；混用字组（己已巳、日曰、千干、戍戌、天夭等，以 `wenyi.json` 为准）**不参考整理本**，只按文意，AI 不看图（用户 12-12/13 定）。

红线：零错优先，没把握就弃权送人审；**不同义的字绝不归一**；同义拆不开才有码位结局（照录刻形／真归一／暂归一／按参校本取字）。详见 cv [方法论总览](https://github.com/open-guji/open-guji-cv/blob/dev/doc/4-定字/字组/方法论/README.md)。

## 通用缺省与开关（用户 12-08 定，各书一样；书特例只登记在[各书特例](../../knowledge/形近字组/各书特例.md)）
- **开**：书配置 `params.glyph_match.stages.pair: {model: config/groups/pair_clf.json, final: false}`（证据；书自己训的那份这样写。文渊阁系列共用的那份已验过，从 `wenyuange@19` 起是 `final: true`，由系列组带上，书里不用写）、family_clf 证据、聚类定名产出的 pair_clf／family 文件登记；新书开工模板就带上，不再单独问用户。
- **闸不松**：放字（`final:true`、组 `action: admit`）要 decide-bench 放错 0，首轮放行每波抽 30 格看原图 0 错；日曰、己已巳等文意组不在此列。
- **不动 cv 代码缺省**：`stages.pair` 是书配置、进 `stages_sha`，改 cv 缺省会让所有书产物过期；所以「缺省开」落在新书模板和各书下次出包的配置上，冻结期的册等解冻后再开。
- **同组（如文渊阁 wenyuange）可以共用字组模型**：组层能放参数，也能放 `config/groups/*` 模型文件，书里没有同名文件才回落，书里有就整个文件盖过；只有 `handling.*.methods` 只许写书层。同系列一样的配置只写在系列组，不逐书抄（用户 12-28）。细则见总览第三节。缺了静默不跑，每本书出 v0.1 前跑 `scripts/near_groups_readiness.py` 全 ✓（见 knowledge 文渊阁册首跑与迭代手册「形近字组闸」）。
- 新进字组批量流程见 `references/cluster-label-train.md` 第八节，脚本在 `templates/near-groups/`，不绑具体书。

## 一格形近字在各步经过哪里

| 阶段 | 谁 | 在做什么 | 读哪些设置 |
|---|---|---|---|
| 登记 | CV4（handling）、CV3（看图方法）、用户（混用、码位） | 定组成员、类型、处理方式 | `registry.json`、`handling.json`、`wenyi.json`、`shape_pairs.json`；中心库 `codepoints.yaml`、书级 `pair_clf.json` |
| 字形匹配（cv glyph_match，含 `pair` 阶段） | CV3 | 按对分类器给 lean／证据，档 3 且 `final:true` 才直接定字 | 书配置 `glyph_match.stages.pair` |
| 看图方法（cv 3b glyph_near） | CV3 | 跑 `handling.methods` 允许的方法（HOG、IDS、几何量、cnn_small、family_clf…） | `handling.methods`，书配置组键 |
| 定字收尾（cv `char_decide` 字组流程，旧名 seed_admit） | CV4 | 补放 lift／联合判 joint／复核 review；暂归一兜底；放或送审，给原因 | `handling.action/context/aspect`、书配置 `char_decide.*` 开关（旧键 `seed_admit` 仍认，两个不能同时写） |
| 2d 形近字（非 AI） | **GM2** | 新书迁移、定组、刻形模板、陪衬字、升档 | 见 [references/stages.md](references/stages.md) |
| 3a 文意 | GM3 | 规则→缓存→大模型；统一四步放行（高置信放，中低置信要其他证据） | `release_gate`，见 [3a 放行规则](../../knowledge/3-文意与知识/3a放行规则-各档定义.md) |
| 4a 网站待审 → 人裁事件 | **GM4** | 从待审格挖字对、单边倒批裁、写事件、回灌 | 待审原因 Z01–Z07、N01、H01、V01–V02 |
| 4c／4d | GM4 | 字形库自检、参校复核；样本回流字族 | — |

每个阶段的设置项、取值和开关详表：[references/stages.md](references/stages.md)。

## 遇到一个字对，走哪条路

1. **先排除假形近**：库认不出、库里 0 例、切分坏、参校缺字或异文，不是字组问题，回 2b／2c／4d。脚本 [`templates/near-groups/pending_near_scan.py`](../../templates/near-groups/pending_near_scan.py) 会先分出这类（F）。
2. **查登记**：在登记表里（R 类）→ 查为什么没放（action=evidence、书没跑到看图证据、分类器档位不够或 final 没开、入口被陪衬字挡、放行闸没过）；不在（U 类）→ 按三问定类。
3. **按类选办法**：分类与每类对策见 [references/classify.md](references/classify.md)。最常用的一条是**聚类—标注—训练**：[references/cluster-label-train.md](references/cluster-label-train.md)；其余办法（码位结局、照录参校、`follow_ref_seen`、几何量、文意两路、单边倒批裁、回头重判）见 [references/other-methods.md](references/other-methods.md)。
   **要人标时**（定字、定码位口径、补金标、复核重问）一律先聚类再整簇选、可填字，用现成模板 [`templates/cluster-judge/`](../../templates/cluster-judge/README.md)，做法见 [整簇判页](../../knowledge/4-反馈迭代/整簇判页-形近字与异体字.md)。
4. **上线前验证**：金标只收人裁事件（`level=human`，后写盖先写，用 `u` 解析现行格号）；按册留出 0 错；再抽 30 格（不足全抽）≥1 倍原图逐格看 0 错。
5. **登记与回灌**：改登记表或书配置；v0.1 之后的册不重跑，走待审单事件改字；下一波册直接生效。

## 验收（2d 做没做、有没有效）

两项都过才算做到位：① 设置齐（book_prompt、l2 jys、pair_clf、stages.pair）；② 放得准（自动放行 ≥99.9%、AI ≥99%、每个按图方法 ≥99%，已核 ≥30 格才评，没有「放行有错」的组；`flow_shape` 只作旁证、不放行任何格，只报数不评）。用 `scripts/step2_accept.py` 一次核，做法与退出码见 [第二步第五节](../guji-step2-pipeline/SKILL.md)。2d 出口闸另查生效配置挂了 `stages.pair.model`（这部书确实不做时给 `--allow-no-pair 理由`）。

## 起跑前检查

`guji pipeline round-check` 的 preflight 已查：册配置点名的 `config/groups/*.json` 缺不缺、有 `pair_clf.json` 有没有挂 `stages.pair`（manager dev 12-13 起，下次发版生效；缺了静默不跑，只提醒）。整组（如文渊阁）一次看全用 `scripts/near_groups_readiness.py`（书层、组层合起来算生效值，并标明来自哪层）。

## GM2 与 GM4 分工

| | GM2（第二步，出 v0.1 前） | GM4（第四步，v0.1 后） |
|---|---|---|
| 入口 | 跑批后的 `groups status`、`pending-stats`、人裁 `promote mine` | 网站开着的待审格、读者／用户票、单边倒对表 |
| 特有做法 | 新书迁移逐项判断、陪衬字、本书刻形模板、跑批开头重建 `pair_clf` 看升降档 | 待审格挖字对（[4a 页](../../knowledge/4-反馈迭代/形近字组-从待审格分析.md)）、批裁事件、前移登记、波末三张表 |
| 共用 | 三问、登记表、聚类—标注—训练流水、验证门槛、写事件与推库规矩（本 skill） | 同左 |

改书配置开关（开 `pair`、`final:true`、`handling_read`＋`group_decision`、`follow_ref_variants` 等）按上面的通用缺省和闸直接做，做完报一行；只有放宽闸、新阈值、新放行档才问（总则第三节）；登记新的异义对、异体对，书线自己改 cv `config/near_groups/` 的输入表、跑测试、推 dev（`v2.json` 是生成物不直接改；新成员先进 `shape_pairs.json`；步骤见总览第六节），动看图方法、处理方式、注册组的和 CV 线一起改；`guji family` 不改组表。

## 必须停下来问用户

- 新增混用组、码位真归一／暂归一（一律问，用户 12-13 定）、放宽放行门槛或新阈值、新放行档（总则第三节的最小集；按通用缺省改书配置开关不用问）。
- 要用户大量标注才拆得开的：先暂归一或留人审，不要求大量标注（Sheldon 10-25）。
- 个别一两格：不问，保守处理，拿不准就撤回让人在网站再审（用户 12-04）。

## 相关

- cv：[方法论](https://github.com/open-guji/open-guji-cv/blob/dev/doc/4-定字/字组/方法论/README.md)、[登记表规范](https://github.com/open-guji/open-guji-cv/blob/dev/doc/4-定字/字组/README.md)、[形近字组登记表 near_groups/2](https://github.com/open-guji/open-guji-cv/blob/dev/doc/3-识字/形近字组登记表.md)
- manager：[待审原因](https://github.com/open-guji/guji-manager/blob/dev/doc/参考/待审原因/README.md)（[Z 类梳理](https://github.com/open-guji/guji-manager/blob/dev/doc/参考/待审原因/Z类梳理.md)、[N01](https://github.com/open-guji/guji-manager/blob/dev/doc/参考/待审原因/near_form_guard/README.md)）、[5a 形近字对分类器](https://github.com/open-guji/guji-manager/blob/dev/doc/参考/5a形近字对分类器.md)、[形近字对归属表](https://github.com/open-guji/guji-manager/blob/dev/doc/参考/形近字对归属表.md)、[guji family](https://github.com/open-guji/guji-manager/blob/dev/doc/2-自动化流程/形近字族命令.md)、[AI 放行规则](https://github.com/open-guji/guji-manager/blob/dev/doc/3-文意与知识/AI放行规则.md)
- 本仓：[2d 实战经验](../../knowledge/2-自动化流程/特殊情况/实战经验-2d-形近字.md)、[形近字迁移框架](../../knowledge/2-自动化流程/特殊情况/形近字迁移框架.md)、[形近字族建库训练与聚类定名页](../../knowledge/2-自动化流程/形近字族建库训练与聚类定名页.md)、[混用字组规则](../../knowledge/3-文意与知识/混用字组规则.md)、[人标页与审阅页规则](../../knowledge/4-反馈迭代/人标页与审阅页规则.md)
