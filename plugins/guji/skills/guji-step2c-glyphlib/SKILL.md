---
name: guji-step2c-glyphlib
description: 第二步 2c 少见字入库与字形库维护的做法：库里缺刻例的字头怎么补、快审页、冷启动一条龙、快照与钉版本、撤库与键漂、lib_missing／stage_missing 待审怎么重标 land。用户说"少见字入库""字形库快照""库里没有这个字""刻例""lib_missing""stage_missing""glyph.db""撤库""键漂""冷启动""g 钉版本"时用。一轮怎么走用 guji-iterate；切分用 guji-step2b-cut；形近字用 guji-step2d-near-groups。
---

# 2c 少见字入库与字形库

只写顺序、判断和入口。总图见 [第二步主流程](../../knowledge/2-自动化流程/主流程.md)。**切分没稳不补字**：补了会被重切作废。

## 出口（12-15 复盘）

**新字清零才出 v0.1**：`lib_missing` 且 `detail=all_zero:*` 的格＝0。`guji launch prepare --gate-only` 会数，非 0 退出 2（`--allow-first-entry` 为人定放行，收口单写明）。这类格不是「留人审」，不要带进待审单上线拖成 4a。每批新册 2a 第一轮标 main 后当天出一次按字归并的快审页，备数据、分档、裁图、收结果见[lib_missing 新字快审](../../knowledge/4-反馈迭代/特殊情况/lib_missing新字快审-按字出char_card页.md)；`own_zero_borrow_has` 走 `guji glyph-db backfill`。

## 顺序

1. **先量**：待审里 L01／L03／L04／L05／R03 占多少；`lib_missing` 先查是不是**执行机 glyph.db 读不到刻例**（版本旧），不是真缺样本——同字已补过刻例仍待审，先查开关和库读取，不再补。
2. **分档补**：`scan` 按自有样本 =0／<4／<8 分档，先补 =0、<4 的字头，每字头约 3 个代表格；形近组字头、日曰己已巳（混用）、印章遮挡格、小注格不上快速页。
3. **页**：快审 char_grid（默认全对只点错）→ 高置信 → 低置信 char_card → 难认字；无参校格用 `templates/lib-confirm-page/`。第一次进库的字点页是人的事，每批新册集中出一次。AI 预判（level=ai）只用于入库前缩小人审范围，不当文意放行证据。
4. **入库与钉版本**：`db pull`（不加 `--no-rebuild`）→ `push --dry-run` 只增不删 → `push --with-glyph` → `glyph-db snapshot --pin N` → `snapshot-upload --execute` → `pin-verify` → 册 yaml 钉新 `g`，下一轮从 `glyph_match` 起跑。upload 前不要 GET blob 地址（404 会被缓存 4 小时）。
5. **新书零刻例**：冷启动一条龙 `templates/glyph-coldstart/`（对位一致格自动扩库，盲读 ≥100 格错 ≤1% 才入库）；自动入库闸默认**不开**。

## 重标待审（lib_missing／stage_missing）

云端自取执行条件，不等执行机：`guji db pull -w <书仓克隆>`（带 glyph.db）→ `guji pipeline products pack fetch <册> -w .`（★main 包）→ `GUJI_ACTOR=… guji land <册> -w . --text-id <书ID> --no-pull --no-publish --apply`。D1 过载整批回滚，重跑幂等。重标后抽 C01、seg_defect 各约 10 格看图核；seg_defect 校准只信人核。

## 坑（详见经验页）

- 人裁一律按 `册＋u` 绑，不按格号；无框旧人裁重切后会「自己比自己」。
- 撤库、改库事件要记 consumed 账，否则后续 `db sync` 重放；缺产物包撤库事件静默不落。
- 借库刻例带进别书写法；不用 `set-edition` 补，跨书共用走组库。
- 单边倒字对（参校全是 A、库首位全是 B）多是库覆盖缺口，补参校字一侧。
- 键漂只报不拦，判据只挑候选，要看原页图定。

## 脚本与页（都有）

| 要做什么 | 用什么 |
|---|---|
| 扫描、取样、盲读闸、入库 | `tools/开书/字形快速入库_自动.py`（manager）、`templates/glyph-coldstart/` |
| 库体检 | skill `glyphdb-audit`；`guji glyph-db ncc-check／ai-audit／keep-human／selfcheck` |
| 速审页自动发布 | [速审页自动发布](../../knowledge/2-自动化流程/速审页自动发布.md)（`scripts/review_gate.py`；`guji review-pages char sheet／pull／ingest`） |
| 人看的页（Artifact） | `review-pages build` 的 `char_grid`、`char_card`、`lib_audit`（刻例标错改字或撤库）、`ref_check` |

## 经验页

[字形库维护与刻例](../../knowledge/2-自动化流程/特殊情况/字形库维护与刻例.md)、[实战经验-2c](../../knowledge/2-自动化流程/特殊情况/实战经验-2c-字形库.md)、[库外反证](../../knowledge/2-自动化流程/特殊情况/库外反证-整册上能救的格很少先对人裁和异体码位.md)、[常见坑](../../knowledge/2-自动化流程/特殊情况/常见坑.md) 2c 节。

## 要问用户

码位真归一／暂归一（一律问）；新放行规则、新阈值；不可恢复的批量永久删除。入库、推库、撤库、升钉都是流程内的事，直接做、做完报一行。
