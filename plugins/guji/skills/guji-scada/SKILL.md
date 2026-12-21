---
name: guji-scada
description: 使用开源古籍监控与缺陷工单平台（guji-scada）：查全厂/单书实时监控数据、查文档与字段/标签/简称定义、查全部监控项与报警（Engine A/B/C/D、ISA-18.2）、查与更新 NCR 缺陷工单状态、触发云端快照刷新。当用户或会话需要“查 SCADA 数据”“看全厂监控/深度遥测”“查有哪些报警/缺陷工单”“确认某项异常是否已修复”“更新/关闭工单或备注”“触发快照刷新”“查 TVQ 标签或监控字段含义”时用。
---

# 使用 SCADA 监控与缺陷工单

本 skill 指导各会话如何**查询全厂监控数据、定位口径与定义文档、查看与更新报警和缺陷工单**。

> **唯一真源原则**：监控代码、全部表结构、TVQ 标签字典与 Schema 都在私有仓 `guji-scada`（同一件事只写一处，本 skill 只写“怎么查、去哪找定义、怎么改状态”，不抄整份规格）。跨步实战经验与误报排查教训见 [SCADA 监控与缺陷工单用法](../../knowledge/4-反馈迭代/SCADA监控与缺陷工单用法.md)。

## 一、先确定查云端还是查本机

SCADA 支持**云端只读快照**与**本机服务**两种入口（地址与密钥均通过环境变量传入，**严禁在对话、日志或公开仓中打印密钥**）：

| 模式 | 基址变量 | 鉴权与请求头 | 适用场景 |
|---|---|---|---|
| **云端快照（首选，0 D1 读）** | `SCADA_BASE_URL`（见 `ai-team` 环境说明） | `Authorization: Bearer $SCADA_ACCESS_KEY` + 非默认 `User-Agent`（如 `guji-scada-cli/1.0`，避免被 WAF 拦截 403） | 任意云端/本机会话查最新数据、报警、工单、触发刷新 |
| **本机控制台** | `http://127.0.0.1:8765` | 无需密钥 | 需要直接调用写接口（改工单状态、确认/搁置报警、本地重算） |

> **密钥与地址取法**：云端登录令牌（`SCADA_ACCESS_KEY`）已存入 `guji-dev-secret`（`secrets.env.age`），各会话可按常规方式用 `age` + `SECRETS_AGE_KEY` 在**内存中解密读取**，也可从当前环境变量直接读取；**严禁打印明文、贴进聊天或提交进任何仓库**。找不到 `SCADA_BASE_URL` 时见 `ai-team` 环境说明。

---

## 二、怎么查所有数据与定义文档

### 1. 查全部监控数据（优先读快照，零 D1 读成本）

云端快照位于 `$SCADA_BASE_URL/snapshots/latest/<文件名>`（本机对应 `/api/*`）。完整 16 个快照文件与接口对照表见 [references/endpoints-and-ops.md](references/endpoints-and-ops.md)。最常用的 6 个入口：

| 想查什么 | 云端快照 JSON | 本机 API |
|---|---|---|
| 快照新鲜度、版本号与文件校验 | `manifest.json` | `GET /api/cloud/meta` |
| 全厂总览、套书矩阵、工位、心跳、实时队列 | `snapshot.json` | `GET /api/scada/snapshot` |
| 套书级回炉率、切分细分原因、组配方对齐 | `series_intelligence.json` | `GET /api/series/intelligence` |
| 深度遥测（开关、候选深度、3a 覆盖、人裁反推）+ 四大检测引擎异常 | `telemetry.json` | `GET /api/telemetry/overview` |
| **缺陷工单（NCR/CAPA）汇总与逐条状态** | `tickets.json` | `GET /api/tickets` |
| 持久化报警（ISA-18.2）与高频 Bad-Actor | `isa_alarms.json` | `GET /api/alarms/isa` |

- **书名映射**：底层字段以 `book_id` 为主，可从 `snapshot.json` 的 `series_matrix[]`（`series_id -> name`）映射为可读中文书名。

### 2. 查字段、简称、报警码与 TVQ 标签定义

遇到不认识的简称（如 `TVQ`、`MAD`、`OLS`、`CUSUM`、`PackML`、`ISA-18.2`、`ILK-*`、`CAND-EMPTY`、`STAGE-STARVATION-3A`、`CONFIG-ROLLOUT-DRIFT`）或字段/表结构时，**不要凭记忆猜**，直接读 `guji-scada` 仓的真源文档：

| 想查什么 | 去 `guji-scada` 仓读哪份文件 |
|---|---|
| 全部工业简称、团队线代号、报警码、4 大引擎分工与状态机 | `docs/GLOSSARY_AND_SYSTEM_GUIDE.md` |
| TVQ 5 段式标签每一位含义（`<SCOPE>.<ID>.<VOL>.<STATION>.<METRIC>`）、全部 37 张 SQLite 表字段、16 个快照 JSON 说明 | `docs/DATA_AND_TAG_DICTIONARY.md` |
| 机器可读 OpenAPI / 标签字典 / 39 道工序 Schema | `docs/schemas/openapi.json`、`tag_dictionary*.json`、`step_specs*.json` |
| D1 读成本保护与 `light`/`full` 模式边界 | `docs/D1_COST_AUDIT.md`、`docs/CLOUD_DEPLOYMENT.md` |
| 运营排障与上游零术语解耦边界 | `docs/OPERATIONS_PLAYBOOK.md`、`docs/UPSTREAM_MODULAR_CONTRACT.md` |

---

## 三、怎么查与更新监控、报警和工单

### 1. 铁律：证据闭环（数据证实才算修复）

- **自动验证（`VERIFIED`）只认真实数据**：当对应责任线修完上游数据/配置后，触发一次快照刷新；只要真实数据中该异常消失，工单引擎会自动将其从 `OPEN` / `DISPATCHED` / `IN_PROGRESS` 转为 **`VERIFIED`**；若以后复发，自动重开为 **`OPEN`**。
- **口头或消息回复不能当关闭证据**：在 `ai-team` 收件箱看到“已修复”时，必须通过刷新快照核对真实数据，不能直接手改 `VERIFIED`。
- **只有两类情况才手动更新状态**：
  1. 标记跟进中（`IN_PROGRESS`）或补充核查备注（`note`）；
  2. 经核实属于**口径误报 / 合法例外 / 旧单作废**时，标为 `CLOSED` 并在 `note` 写清原因——若是检测口径本身太粗，应同步修正 `guji-scada` 里的检测规则，防止反复误报。

### 2. 常见更新操作路径（命令模板见参考页）

1. **触发云端刷新（让最新修复反映到监控与工单）**：
   - `light`（日常增量，约 700–950 行 D1 读）：`POST $SCADA_BASE_URL/api/cloud/refresh?mode=light`（带 120s 冷却）或触发 `guji-scada` 的 `cloud-snapshot.yml`（`mode=light`）。
   - `full`（刷新候选深度/配置开关/人裁近 30 天窗口，约 2 万行读）：仅在批量修完 `cv 3c` / 开关 / 人裁口径后按需触发 `mode=full`。
2. **更新工单状态或备注**：
   - **本机模式**：直接调 `POST http://127.0.0.1:8765/api/tickets/{ticket_id}/state`（合法状态：`OPEN` / `DISPATCHED` / `IN_PROGRESS` / `VERIFIED` / `CLOSED`）。
   - **云端只读模式**：云端快照为只读发布；如需修改云端持久化的工单状态/备注，须由具备 R2 权限的运维会话拉取 `state/guji_scada.db.gz`，调用 `guji_scada.tickets.update_ticket_state()` / `mark_tickets_dispatched()` 更新后，重新上传 `state/guji_scada.db.gz` 与 `latest/tickets.json`（详细步骤见 [references/endpoints-and-ops.md](references/endpoints-and-ops.md)）。
3. **确认/搁置 ISA-18.2 报警**：
   - 本机调 `POST /api/alarms/isa/{alarm_key}/ack` 或 `/shelve`（需注明 `actor` 与理由）。
4. **向上游派单时遵守术语隔离**：
   - 给书线、`CV*`、`GM*` 发消息时，一律用**纯中文大白话 + 书名 + 具体册号/格号样例**，不出现 `PLC`、`PackML`、`ISA-*`、`NCR`、`CAPA`、`TVQ` 等监控内部术语。

## 四、不要踩的红线

- **严禁恢复高频全表轮询**：查监控优先读快照，不要直接全表扫中心库 `pending_items`（184k 行）或任务库 `job`（19k 行）。
- **严禁在 `LIVE` 模式下改写线上待审数或造假数据**：SCADA 对上游生产库严格保持只读（0 写入）。
- **严禁泄露密钥**：`SCADA_ACCESS_KEY`、`GUJI_DATA_TOKEN_READ`、`JOBSDB_TOKEN_RO`、`CLOUDFLARE_API_TOKEN` 等变量只做存在性检查与内存调用，绝不打印或写入文件。
