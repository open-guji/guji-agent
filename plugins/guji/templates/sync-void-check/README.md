# 推库作废体检：旧撤库事件被重放，还是真作废

| 文件 | 用途 |
|---|---|
| `sync_void_check.py` | 在干净数据目录跑两次 `guji db sync --dry-run`（带／不带 `--no-admit`），对照 events 里的 glyph_audit 事件、`feedback/consumed/glyph_audit.jsonl` 账、字形库 `evictions.jsonl`／`admissions.jsonl`，判定「旧事件被重放」还是「真待落」，出一页报告 `report.md`（现象→原因→要补的 consumed 行数→建议命令）和明细 `classes.json`。只读，不推库 |

## 什么时候用
- 推库或 collect 报「这次推库会作废 N 格人裁」、缺省拒推；
- 本地莫名多出一批 `feedback/consumed/*.jsonl` 改动；
- 改过字形库（撤库、改标）之后，自查有没有没记账的事件。

## 用法
```bash
# 读令牌在 GUJI_DATA_TOKEN 或 GUJI_DATA_TOKEN_READ（脚本不打印令牌）
python3 sync_void_check.py --ws <工作区仓根> --out <报告目录>                  # 新建临时数据目录、整库 pull（大书 1–2 GB）
python3 sync_void_check.py --ws <工作区仓根> --data-home <干净数据目录> --out <报告目录>   # 用已有的干净副本
python3 sync_void_check.py … --fix-plan     # 另写出补好的 consumed 文件，只打印补账命令
```

## 怎么读结果
| 类 | 处置 |
|---|---|
| 已生效、重放会作废人裁 | 事件效果早在 evictions 里，其后又按人裁回库。补 consumed 行（改中心库账，先请用户点头），只推这一个文件 |
| 已生效、重放无害 | 一并补 consumed 行，免得以后再被重放 |
| 真待落 | evictions 里没有，撤库还没生效：按正常流程落，**不补账** |
| 其他 glyph_audit | 改标、回库等，逐条看 |

不要 `--approve-voids`，不要推本地多出来的 consumed 改动。收单急用时：干净数据目录加 `--no-admit`（或 `GUJI_AUTO_ADMIT=0`），只落文本。

来由与避免办法见 [写事件与落票的坑](../../knowledge/4-反馈迭代/特殊情况/写事件与落票的坑.md) 末节（史記 2026-12-09：743 条 11-27 撤库事件没记 consumed，sync 重放会作废 370 格人裁）。本脚本在那份数据上复现出 370／373／0／0。
