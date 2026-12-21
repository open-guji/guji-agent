---
step: 2a, 3a, 4a
applies_to: all
updated: 2026-12-21
source: guji-scada 云端上线、深度遥测四引擎与 2026-12-21 GM2 核查闭环实战
---

# SCADA 监控与缺陷工单用法：证据闭环、术语隔离与误报校准

## 什么时候用

跨书查看全厂健康度、核对 `cv 3c` 空候选 / `GM 3a` 积压 / 配置开关一致性 / 长期趋势漂移，或跟进与关闭监控派出的缺陷工单时用。具体接口与快照拉取命令见 `guji-scada` skill。

## 做法

1. **优先读只读快照，不直接全表扫生产库**：全厂巡检、跨书对比与工单核查优先读 `guji-scada` 的静态快照（`snapshot.json`、`telemetry.json`、`tickets.json`、`series_intelligence.json`），零 D1 读成本；避免直接扫描中心库 `pending_items`（184k 行）或任务库 `job`（19k 行）。
2. **查定义回真源仓，不靠猜**：简称、报警码、TVQ 5 段式标签每一位含义与 37 张表字段定义，以私有仓 `guji-scada` 的 `docs/GLOSSARY_AND_SYSTEM_GUIDE.md`、`docs/DATA_AND_TAG_DICTIONARY.md` 与 `docs/schemas/` 为准。
3. **坚持证据闭环，不凭回复关单**：
   - 责任线回报“已修完”后，必须触发一次快照刷新（`light` 或 `full`），**只有真实数据更新确认异常消失，系统才自动将该工单置为 `VERIFIED`**；若复发会自动重开 `OPEN`。
   - 只有确认属于“合法例外 / 口径误报 / 拆单作废”时，才手动标记 `CLOSED` 并写清 `note`。
4. **发现假阳性先修监控口径，不硬压工单**：
   - 2026-12-21 实测案例 1（`line_is_column`）：它不是全厂通用开关，而是每份参校本（`references[]`）的属性；监控口径修正为“仅对带殆知阁/文渊阁参校本的书校验”且按单书拆单后，5 部漏配书补齐即验过，7 部无参校本或非列对齐参校本的合法例外自动退出误报。
   - 2026-12-21 实测案例 2（`HUMAN-SEG-RATE-HIGH`）：统计 `text_decision` 必须剔除 `batch LIKE '%~u'` 补行重复记录，并按滚动时间窗口统计，避免数月前旧版 CV 的历史数据永久挂红。
5. **派单严格术语隔离**：工业标准词（PLC、SCADA、PackML、ISA-18.2、NCR、CAPA、TVQ）只保留在监控平台内部；向书线、`CV*`、`GM*` 发核查消息一律用**纯中文大白话 + 书名 + 册号/格号样例**。

## 为什么

- **回复不等于落库**：团队并行多线推进时，经常出现“本地改了但未推库”“改了部分书漏了其余书”或“只修代码未重跑受影响册”；只有下一轮客观数据消失才是真正闭环。
- **合并总单会掩盖局部进展**：把多部书打包成 1 张总工单时，哪怕修好了 5/12 部，总单仍停在 `DISPATCHED`，容易误以为毫无进展；按单书粒度和保留 `last_seen_at` / `occurrence_count` 能让每次修复立刻可见。
- **D1 成本治理**：Cloudflare D1 按读行数计费，将常规巡检沉淀为 R2 静态快照 + 本地 SQLite 历史库，可把月度读取压在极低水平。

## 注意

- 云端站点是只读快照模式，直接改 `latest/tickets.json` 而不更新 R2 持久化的 `state/guji_scada.db.gz`，会在下一次定时快照时被覆盖。
- 历史 `text_decision` 的 `ingested_at` 是入库时间而非人裁发生时间；若旧数据被重新导入中心库，滚动窗口按 `ingested_at` 过滤仍可能包含旧批人裁，排查时需核对原始事件时间。
- 公开仓严禁写入访问密钥、内部域名与本机绝对路径。

## 相关

- 操作速查与接口表：`guji-scada` skill（`plugins/guji/skills/guji-scada/SKILL.md`）
- 跨步规矩与提交红线：[总则](../总则.md)
- 待审口径与统计：[待审口径与报数格式](待审口径与报数格式.md)、[待审统计与 benchmark 用法](../2-自动化流程/待审统计与benchmark用法.md)
