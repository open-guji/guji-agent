---
step: 4a
applies_to: all
updated: 2026-12-04
source: GM2 史記 13 条 AI 网站票撤回 12-04；GM4 对照 cv／manager 代码整理
---

# 撤一条已写的 AI／人裁事件：三种途径对照

事件日志只追加。要让一条已写进去的裁定不再被采信，有三条路，用法和后果不同。先看要撤的是什么，再选。

| | ① u_void 作废行 | ② 人跳过（`v=skip`） | ③ ruling_void 入口 |
|---|---|---|---|
| 撤什么 | 任意一条事件（按事件 id）。AI 网站票、旧人裁都可 | 这一格之前所有的钉（人裁或 AI 钉） | 文意裁定（`kind=ctx_ruling`，`feedback/rulings/*.jsonl`） |
| 谁来写 | 写 `feedback/lists/u_void/<册>.jsonl` 的人（manager／会话），推库 | 必须是**人裁**级的 skip 事件（cv `events.is_user_ruling`）；AI 不能用它撤 | `python -m guji_manager.datastore.ruling_void --ws <册> --key/--u … --by … --reason …`，先演练、再 `--apply` |
| 怎么写 | 一行 `{"kind":"u_void","stream":"events","id":"<事件id>",…}` | `confirm` 事件，`payload.v="skip"`，带 level／by／channel | 演练给指纹；命中人判的裁定要 `--approve-voids <指纹>`（用户点头后） |
| 原事件 | **不删**，读口按表跳过（cv `bindings.voided_event_ids`，cv ≥0.10.0） | 不删；该格回待定，之后的 AI 钉压不过这次跳过 | **删掉**那行，并在 `feedback/lists/u_void/<册>.jsonl` 留档（`stream=rulings`），可据此恢复 |
| 反悔 | 同 id 再写一行 `kind=u_unvoid`，后到的覆盖 | 再写一条人裁定字 | 按留档恢复 |
| 作用范围 | 只在读口生效；已落进 book-text 的字**不会自己改回** | 需读口 `by_u` 开（collect 现行取 `by_u="prefer"`）；已落字也不自己改回 | 文意裁定的采信（seed_admit） |

## 选法

- **撤 AI 网站票或别的非文意事件**（如史記 `SJ-lac-1129`／`SJ-pua-1129` 的 13 条 `confirm level=ai channel=web_vote`）：走 ①。原事件留着，可审计、可反悔。
- **人看过这格、认为旧字不对又给不出字**：走 ②，要由人裁级的 skip 事件产生（`is_user_ruling`），不是会话替人写。
- **模型文意裁定判错了**：走 ③，且只认 `ctx_ruling`。缺省别拿它撤 `confirm`：manager PR #1709 合并后才支持 `--kind confirm`（此前只认 `ctx_ruling`），用前以 `--help` 为准。
- 三条路**都只改「以后采信谁」**。book-text 里已经落的字不会自己改回；撤完要让对应书线重落（重跑 collect 或按 dry-run 落回机器首选／参校字），并读回那几格确认。

## 红线

- 撤的若是**人裁**，一律走作废硬闸：演练出指纹，用户点头后带 `--approve-voids`，不绕过。
- 撤 AI 事件不涉推翻人裁，但仍先看这格之后有没有更晚的人裁或手改；有就停下来出卡。
- 同一批人裁作废只出**一张**卡：出卡前先和写这批的线、GM2 对好由谁出。
