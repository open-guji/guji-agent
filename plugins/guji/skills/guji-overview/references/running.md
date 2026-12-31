# 跑命令之前

## 调用所装正式版

- `guji_runtime_status` 看三件事：所装 manager 装好没有、环境目录（`runtime`）、cv 状态。没装好或落后于最新正式版：`guji_runtime_setup` 装最新（项目外用户先问一句，它写本机磁盘）。没有 MCP 时用插件目录的 `mcp/runtime.py status`／`setup`。
- 有两个入口，不要混：
  - `guji-manager`：`python <插件目录>/mcp/runtime.py run -- <参数>`。只有 `version`、`check`、`pending-stats`、`iterate`、`review-pages`、`suggest`、`triage`、`progress-sync`、`api` 等少数子命令。
  - 只读查线上现状（各册进度与版本、产物包和现行 main、待审、任务）：优先用 MCP 工具 `guji_api_read`，先 `op=describe`。它只认只读令牌，用法见 `guji-overview`。
  - `guji <步> <命令>`（本 skill 里绝大多数命令）：`python <插件目录>/mcp/runtime.py guji -- <步> <命令> …`。`guji` 由 cv 提供，cv 要装进**同一个插件环境**，插件不装。这个入口会设好环境变量，免得 cv 把 manager 换成别的版本；不要绕过它直接调环境目录里的可执行文件。
- 提示插件环境里没有 `guji`：告诉用户 cv 没装，停下。不用 PATH 上的 `guji`。用户明确指定另一个 `guji` 时才用（环境变量 `GUJI_BIN`），并说明它不受插件环境约束。
- 册配置钉着 `cv_version`。装着的 cv 和它不一致时，按流程换钉（发正式版、改钉、推库）或装对应版本，不要为了过检查加 `--allow-cv-mismatch` 之类的参数。
- 部分脚本不在安装包里：`tools/…` 在 manager 仓，`scripts/…` 按各页注明在 cv 仓或 book-text 仓，需要对应的检出。
- 个别项目文档引用 ai-team 仓或项目内部脚本（例如落定清单校验 `settle_check.py`、写 AI 摘要的 `write_notes.py`）。拿不到就告诉用户缺什么，不要自己仿写。
- 升级 cv 后（`seed_admit` 改名 `char_decide`）每册先 `guji-cv decide migrate-name`，再谈重放，否则整册重算。
- 并发发站、并发 proofing-sync 会冲掉刚加的手加格；一次发站只带少数几册。

## 哪些命令默认就写

名字像“查看”或“收尾”的命令不一定只读。执行前用 `-h` 核实。

| 命令 | 不加开关时 | 只看计划 |
|---|---|---|
| `guji pipeline <管线> <册>` | 整册无失败页会自动存产物包到 R2，并可能回库改字形库、入字格身份账 | 试跑：沙箱产物目录（`GUJI_PRODUCTS_DIR`）、`--no-pack`、`GUJI_AUTO_BACKFILL=0`（关回库）；字格身份账入账没有核到开关，启用了身份账的册按会写对待 |
| 同上加 `--text-id` | **自动收尾并写回**：条目、推库、发站 | `--land` 只出计划；`--no-land` 不收尾 |
| `guji feedback collect` | 写裁定、推 book-text、推库、发站 | `--dry-run`（仍会拉库，在独立 worktree 里提交，不推） |
| `guji feedback swap run` | 收尾、推库、发站、写 book-text | `--dry-run` |
| `guji feedback swap book-text` | 在独立 worktree 里提交 | 不加 `--push` 就不推 |
| `guji land` | 只出计划（会拉条目文件到本机） | `--apply`、`--text-apply` 才写 |
| `guji pipeline products pack promote` | **标 main**，并联动：写后台看板和「迭代轮次」、启用字格身份账的册按新包入账并推库、上过站的册后台自动 `land --apply`（推库、发站；首发册没有 `landed.json` 时跳过，`GUJI_AUTO_LAND_FIRST=1` 才恢复）。0 页产物、空跑包不能标 main | 没有只看计划的开关。`GUJI_AUTO_ONLINE_LISTS=0` 只关自动 `land`，`GUJI_UID_ON_PROMOTE=0` 只关身份账；看板照写 |
| `guji pipeline iterate auto-round` | **直接写后台**「迭代轮次」 | `--dry-run` |
| `guji pending-settle` | 只算 | `--apply`、`--sync` 才写 |
| `guji pending-parity` | 只读，对账中心库 open 数与网站数 | — |
| `guji-manager pending-stats`、`guji feedback pending-stats` | 只读出报告（读库要读令牌；离线 `--from-dir` 不连库） | 写到 `--out` 目录，不写库；`--all-open`、`--legacy-files` 是旧口径 |
| `guji bench list／fetch／run／ab／guard／show` | 取资源到本机缓存、跑、写本地结果；`--publish` 才写中心库 | 不加 `--publish`；子命令和参数以 `guji bench -h` 为准；`run` 在小盘机器上要留意缓存空间 |
| `guji pending notes <册> -w <工作区>`（manager ≥0.7.88） | 把最新 AI 摘要挂到开着的待审条目，幂等 | `--dry-run` |
| `guji feedback collect --auto-h-batches／--new-votes-only`（≥0.7.86） | 前者把 H- 前缀手写人裁批并入落票；后者只收有新票的册（定时收单用） | `--dry-run` |
| `guji land … --text --only-pages 176,47-50`（≥0.7.87） | 只看这几页，范围外按 book-text 现行（一次一册） | 不加 `--text-apply` |
| `guji db history --ws <工作区> <文件>`（≥0.7.88） | 只读，查谁哪一次改了某文件 | — |
| `guji feedback cellvotes draft` | 只读出草稿 | `cellvotes write` 才写 |
| `guji feedback freeze register` | 只出计划 | `--execute` 才做 |
| `guji feedback opinions …` | 多数直接写意见池 | `--dry-run`；`auto prepare --dry-run` 仍会在 book-text 建分支和提交 |
| `guji feedback pending` 的改动类子命令、`guji feedback pinstate` | 直接改 | `--dry-run` |
| `guji db push` | 写中心库；缺省**不推**字形库账本（`--with-glyph` 才推） | 先 `guji db status`、`guji db push --dry-run` |
| `guji db sync` | 写中心库；缺省**会**导出并推字形库账本，还把待落库的人裁落进字形库 | `--dry-run`；不碰字形库加 `--no-glyph`，只不落库加 `--no-admit` |

## 书 ID 一律显式写（缺省不再指向殿本，12-12 起）

下面的参数不给会直接报错（旧版会悄悄查殿本），都要显式写：

| 命令 | 参数 |
|---|---|
| `guji feedback pending-stats` | `--ws <中心库工作区 id>`、`--text <书 ID>` |
| `guji pipeline job submit` | `--book-id <书 ID>` |
| `guji feedback swap …` | `--text-id <书 ID>` |

`collect`、`land` 缺省按工作区认书（`workspace.yaml` 的 `text_id`、目录名前缀），认不出就报错要 `--text-id`；仍要核对输出里的书 ID。整轮交单用 `guji pipeline job submit-round`，`--book-id` 必给。

## 连库

- 令牌只放环境变量，不写进文件、PR、日志、对话。变量名见 `doc/00-总览/环境与令牌.md`。缺令牌就停下告诉用户。
- 推库要设 `GUJI_ACTOR`。
- **推库后核 `unpushed=0` 再报数**：事件写了没推不算放行；同一本书别和定时收单线同时写。推之前看 `guji db status` 和 `push --dry-run`：待推的只有本批；出现成批删除，或没打算推字形库而 `glyph_exported` 为真，就停下。
- 新机器上 `db pull` 加了 `--no-rebuild` 之后，本机字形库是空的，这时 `db sync` 或 `db push --with-glyph` 可能清掉中心库字形表。先完整 pull；只推事件、条目时用 `db sync --no-glyph`，或不带 `--with-glyph` 的 push。
- 不用 `--allow-delete`、`db pull --force` 去消除报错。`--force` 会丢掉本机未推的内容；确实需要时先备份、列清后果再做，做完报（12-10 起不再问）。
- 只要一个语料文件：`guji db pull --only corpus/<文件>`（按路径取，不整拉）；`--only` 的路径也可以是 `feedback/events/…` 这类单个文件。
- 写库固定分钟窗口（全唐文、殿本）缺省关了（12-12），不再有「几点能写」的限制；要恢复设 `GUJI_WRITE_WINDOW=1`。长作业写库前仍看 ai-team `domain/<书>/写库锁.md`。
- 细节：`wiki/中心库与产物包.md`、`wiki/反馈迭代/反馈迭代-常见坑.md`。
