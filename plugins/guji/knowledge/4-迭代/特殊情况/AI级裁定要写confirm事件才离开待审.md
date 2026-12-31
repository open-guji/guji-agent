---
step: 4a
applies_to: all
updated: 2026-12-11
source: 殿本 ZM 12-01、全唐文 QTW 12-02；12-11 按 manager feedback/levels.py（settles_cell）与 review/settle_sync.py 重写成一条规则（Agent，用户要求「清晰、简单、准确」）
---

# 一格怎么离开待审：一条规则

**一格离开待审，当且仅当有一条事件同时满足下面四条**（代码口径只在 manager `feedback/levels.py::settles_cell`，网站 Worker 是镜像，后台对账 `settle_sync` 同口径）：

| # | 要满足 | 不满足会怎样 |
|---|---|---|
| 1 | `kind = confirm` | `ctx_ruling`、`vision_check`、`vis_glyph`、`wenyi_glyph` 是依据或缓存，**永远不落定**（它们没有 level） |
| 2 | `target.unit = cell`，且（册，u）配得上这一格（u 只在册内唯一，只按 u 配会跨册误配） | 配不上的事件不影响这一格 |
| 3 | `payload.v` 是下面之一：`confirm`（定字，字写 `shape`）、`seg_defect`、`not_a_char`、`damaged`、`figure`、`unrec`、`nochar_ack` | 别的值不落定 |
| 4 | `payload.level` 是 `human` 或 `ai`；`payload.source` 不是 `vision`／`llm`／`knn_infer`／`auto` | 缺 level、level=machine、或带这几个 source，算模型判断，不算钉 |

就这四条。落定之后人裁、AI、机器的高低看另一页（[判AI还是人裁看level与批次覆盖表](判AI还是人裁看level与批次覆盖表.md)），与「离不离开待审」无关。

**例外**：复审格（条目 `doc.recheck`）要裁定**晚于**复审开出才关。

## 写法（confirm 事件最小样板）

- `kind: confirm`，`payload: {v: "confirm", shape: "<字>", level: "human"｜"ai", by: "<账号>", channel: "console"｜"web_vote"｜"opinion"｜"script"｜"llm"｜"vision"}`，`target: {unit: "cell", key: "<册>:<页>:<列>:<格>", anchor: {u, v: 1, source_rev}}`。
- `level=human` 的 `by` 必须是点按钮的人的账号，不能是 AI 名；AI 判字、真人点按钮确认算 human（用户 11-30 定），AI 自己写入的算 ai。
- 锚要带页表版本 `source_rev`（册 yaml 里的；`RevGate().rev(册)` 取），否则整批被页表闸拒。
- u 取**现行账**，不用旧切分的 u；写事件前对实时库核每格已有裁定，已落定的剔除。
- 写完 `guji db push --only feedback/events/<批>.jsonl`（先 `--dry-run`），核 `unpushed=0`。

## 看没看到效果

- **网站待审数**读时现算，事件推库后几秒内就减；不用等别的。
- **中心库 `pending_items` 的 open 条目**是另一份：靠后台对账（`pending-settle`，整库）或单格 `guji pending resolve`（见下节）标 resolved，会滞后，别拿它当「网站还剩多少」。

## 自检（事件写了、格没离开）

1. 事件 `kind` 是不是 `confirm`（最常见的错：写成 `ctx_ruling`，例：全唐文 12-10 𠎝 簇 81 格，用户点选落成 ctx_ruling，一直开着）。
2. `payload.v` 在不在上面的集合里；`payload.level` 有没有、是不是 human／ai；`payload.source` 有没有写 vision／llm／knn_infer／auto。
3. `target.key` 的册＋格号与条目对不对得上；u 是不是现行账的。
4. 复审格：事件时间是否晚于复审开出。

可以直接在 Python 里验：`from guji_manager.feedback.levels import settles_cell; settles_cell(event_dict)`，False 就是上面哪条不满足。

## 单格关中心库条目（网站已减、库里条目还 open 时）

事件满足上面四条而中心库条目仍 open、`collect --batch` 也没扣时，只关这几格，不动整册（全唐文 044 149:7:9、054 31:6:14，12-02）：

1. 先 `guji pending resolve <册> <格号> --event <事件id> --by <线> --dry-run`，确认无误去掉 `--dry-run` 真跑。
2. `guji db sync --only feedback/lists/pending/` 推回中心库。
3. 整册 land 和整库 `pending-settle` 是全站对账，会一次标很多条，只在统一清理时由 GM 线跑，不要为单格去跑。
