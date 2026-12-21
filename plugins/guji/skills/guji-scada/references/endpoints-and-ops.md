# SCADA 接口、快照文件与操作速查

> 本文档为 `guji-scada` skill 的操作速查表。完整字段与表结构以 `guji-scada` 仓 `docs/DATA_AND_TAG_DICTIONARY.md` 与 `docs/schemas/openapi.json` 为准。

---

## 1. 全部 16 个云端只读快照文件与本机 API 对照

云端统一前缀：`$SCADA_BASE_URL/snapshots/latest/<文件>`（请求必须带 `Authorization: Bearer $SCADA_ACCESS_KEY` 与自定义 `User-Agent`）。

| 快照文件 | 本机对应 API | 主要内容 |
|---|---|---|
| `manifest.json` | `GET /api/cloud/meta` | 生成时间、`cursor_rev`、各文件字节数与 SHA-256 |
| `snapshot.json` | `GET /api/scada/snapshot` | L1–L4 总览、`series_matrix`（含 `series_id -> name` 书名表）、工位、心跳、任务队列 |
| `reasons.json` | `GET /api/scada/reasons?book_id=...` | 按书索引的待审原因分布 |
| `benchmarks.json` | `GET /api/plc/benchmarks` | `bench_runs` 评测台账与 `progress_metric` 迭代指标 |
| `tags.json` | `GET /api/plc/tags` | 统一工业标签字典与当前值 |
| `steps.json` | `GET /api/plc/steps` | 39 道工序规格定义（`S10..S53`） |
| `gates.json` | `GET /api/plc/benchmarks/gates` | 基准硬门禁与观察项评估结果 |
| `anomalies.json` | `GET /api/monitors/anomalies` | 基础异常检测结果 |
| `isa_alarms.json` | `GET /api/alarms/isa` & `/bad-actors` | ISA-18.2 持久化报警与高频 Bad-Actor 排行 |
| `historian.json` | `GET /api/historian/burn-delta` 等 | 相邻快照真消缺 vs 纯改标、托盘流水、单步记录 |
| `packml.json` | `GET /api/packml/states` & `/commands` | PackML 当前状态与命令回执日志 |
| `drivers.json` | `GET /api/drivers/status` | 上游只读驱动健康状态 |
| `inbox.json` | `GET /api/inbox/scada` | 收件箱只读镜像（去重折叠） |
| `series_intelligence.json` | `GET /api/series/intelligence` | 套书回炉率、切分细分原因、组配方对齐 |
| `telemetry.json` | `GET /api/telemetry/overview` | 深度遥测汇总（配置开关、候选深度、3a 覆盖、人裁反推）+ 4 引擎异常（`Engine A/B/C/D`） |
| `tickets.json` | `GET /api/tickets` | NCR/CAPA 缺陷工单汇总（`counts`、`total`、`tickets[]`） |

---

## 2. 只读查询示例（Python 标准库，0 外部依赖）

```python
import json, os, urllib.request

base = os.environ["SCADA_BASE_URL"].rstrip("/")
key = os.environ["SCADA_ACCESS_KEY"].strip()

def fetch_snapshot(filename: str) -> dict:
    req = urllib.request.Request(
        f"{base}/snapshots/latest/{filename}",
        headers={
            "Authorization": f"Bearer {key}",
            "User-Agent": "guji-scada-cli/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

# 1. 查全部缺陷工单与状态计数
tickets = fetch_snapshot("tickets.json")
print(tickets["counts"], "total=", tickets["total"])

# 2. 查最新遥测与 4 引擎异常
telemetry = fetch_snapshot("telemetry.json")
print(telemetry["anomaly_engines"]["summary"])

# 3. 查 book_id -> 可读中文书名映射
snap = fetch_snapshot("snapshot.json")
book_names = {s["series_id"]: s["name"] for s in snap.get("series_matrix", [])}
```

---

## 3. 触发快照刷新（验证修复是否真正落库）

### 方式 A：调用云端刷新网关（有 120 秒冷却）

```bash
# 轻量刷新（常规增量，约 700–950 行 D1 读）
curl -X POST "$SCADA_BASE_URL/api/cloud/refresh?mode=light" \
  -H "Authorization: Bearer $SCADA_ACCESS_KEY" \
  -H "User-Agent: guji-scada-cli/1.0"

# 全量刷新（重扫候选深度、配置开关与近 30 天人裁，仅批量修复后按需调用）
curl -X POST "$SCADA_BASE_URL/api/cloud/refresh?mode=full" \
  -H "Authorization: Bearer $SCADA_ACCESS_KEY" \
  -H "User-Agent: guji-scada-cli/1.0"
```

### 方式 B：通过 GitHub Actions 触发（有 `guji-scada` 仓库权限时）

```bash
gh workflow run cloud-snapshot.yml --repo <guji-scada-repo> -f mode=light
# 需要刷新候选深度/配置开关/人裁窗口时改用 -f mode=full
```

刷新完成后（约 40–60 秒），重新拉取 `manifest.json`（核对 `generated_at`）与 `tickets.json`：
- 若异常在真实数据中已消失，对应工单会自动从 `OPEN` / `DISPATCHED` / `IN_PROGRESS` 变为 `VERIFIED`，并记录 `verified_at`。

---

## 4. 更新工单状态与备注

### 本机模式（FastAPI 运行在 `127.0.0.1:8765`）

```bash
# 列出特定状态工单（可选参数：state, owner, book_id, limit）
curl "http://127.0.0.1:8765/api/tickets?state=OPEN"

# 更新状态或补充备注（state 取值：OPEN | DISPATCHED | IN_PROGRESS | VERIFIED | CLOSED）
curl -X POST "http://127.0.0.1:8765/api/tickets/NCR-XXXXXX/state" \
  -H "Content-Type: application/json" \
  -d '{"state":"IN_PROGRESS","actor":"<your-role>","note":"已核查，正在补跑 3c"}'
```

### 云端持久化状态库同步（运维会话专用）

云端站点对外只读，跨小时状态保存在私有 R2 桶的 `state/guji_scada.db.gz`。如需在云端手工修改工单状态或标注派单：
1. 下载 `state/guji_scada.db.gz` 到临时目录解压为 `guji_scada.db`；
2. 调用 `guji_scada.tickets.update_ticket_state()` 或 `mark_tickets_dispatched()` 更新状态并写入审计事件表 `ncr_ticket_events`；
3. 重新生成 `tickets.json`（`list_tickets(db, limit=300)`），并将更新后的 `state/guji_scada.db.gz` 与 `latest/tickets.json` 上传回 R2；
4. 删除本地临时目录，避免残留。

> **注意**：不要直接手工覆盖 `latest/tickets.json` 而不更新 `state/guji_scada.db.gz`，否则下一小时定时快照跑完会把改动冲回旧状态。

---

## 5. 四大异常引擎与排查指向速查

| 引擎 | 典型 `interlock_code` | 代表什么问题 | 先查哪里 |
|---|---|---|---|
| **Engine A**（静态阈值/饥饿） | `CAND-EMPTY`、`STAGE-STARVATION-3A`、`HUMAN-SEG-RATE-HIGH`、`HUMAN-TOP1-LOW` | 空候选、长期未跑 3a、近 30 天人点切分错偏高、候选首选命中率低 | `telemetry.json` 的 `candidates` / `stages` / `human_feedback` / `human_ranks` |
| **Engine B**（Robust MAD） | `TVQ-SPIKE`、`TVQ-DROP` | 某指标较历史中位数突然跳变 | `GET /api/telemetry/tvq?tag=<TAG>` |
| **Engine C**（同族一致性） | `CONFIG-ROLLOUT-DRIFT` | 某开关（如文渊阁 `line_is_column`）或资产（`book_prompt.json`/`pair_clf.json`）在多数活跃书齐备但单书缺失 | `telemetry.json` 的 `switches` / `assets` |
| **Engine D**（OLS + CUSUM） | `TVQ-TREND-RISING`、`TVQ-TREND-FALLING` | 连续多轮次缓慢恶化或均值偏移 | `GET /api/telemetry/tvq?tag=<TAG>` |
