# guji-agent

开源古籍团队的**经验与智能体仓**：怎么用 [guji-manager](https://github.com/open-guji/guji-manager) 的命令把一整部书文本化，怎么用 AI 控制整个流程，做过的书攒下的经验、踩过的坑，都在这里。做成 Claude Code 插件（skill、命令、MCP），用不了插件时当 skill／文档仓直接读，供多个 Claude 账号共用。

## 三个仓怎么分工

| 仓 | 管什么 | 不管什么 |
|---|---|---|
| **guji-manager**（公开） | **命令集合**：`guji <步> <命令>` 的代码，加这些命令必需的规格（`doc/`：字段、表结构、验收标准、命令速查、待审原因）和面向人的介绍与教程（`wiki/`） | 高阶用法、经验、案例 |
| **guji-agent**（本仓，公开） | **怎么用**：五步流程的 AI 用法（skill）、**踩坑与经验**、各书案例、书仓目录与经验记录规范、MCP 查文档与只读查库；AI 控制整书文本化的做法都在这里，并随每本书继续积累 | 命令实现、规格 |
| **ai-team**（非公开） | **团队协作**：会话之间的通信（通讯录、`send.py`）、暂时的文档、项目方案与计划、不需要公开的信息 | 整理流程的做法与经验（已迁到本仓和 manager，不再往 ai-team 写） |

一句话：命令在 manager，怎么用和经验在 guji-agent，会话通信和不公开的东西在 ai-team。遇到事先问自己：它会随命令版本变（→ manager）？是怎么用、怎么避坑（→ guji-agent）？是通信、计划、临时稿或不能公开（→ ai-team）？

**各书自己的仓**（`guji-workspace` 组织下）记本书的事实与数字；跨书通用的经验提炼进本仓。目录与经验记录路径见 [书仓目录规范](plugins/guji/knowledge/1-新书启动/书仓目录规范.md)，可复制的模板在 `plugins/guji/templates/book-repo/`，随手记用 skill `guji-book-log`。

## 三个部分

本仓分三个互相独立、互相联系的部分，各是一个插件。结构、边界与迁移原则见 [docs/结构设计.md](docs/结构设计.md)。

| 部分 | 插件 | 管什么 | 入口 |
|---|---|---|---|
| 文本化 | `plugins/guji` | 一部书的正文：原图→整理本→标点→出 1.0 | `guji-overview` |
| 目录整理 | `plugins/guji-catalog` | book-index 的 Work／Book／Collection：逐条精整、版本资源、去重、质检 | `guji-catalog-overview` |
| 实体整理 | `plugins/guji-entity` | book-index 的 Entity：人物、地名、官署、朝代年号 | `guji-entity-overview` |

部分之间只走接口页（[docs/接口/](docs/接口/)）、稳定 ID 和文字指针，不互读文件；共守的约定见 [docs/共用约定.md](docs/共用约定.md)。以下「现在有什么」及之后各节讲的是文本化部分。

## 现在有什么

- **skill**：`guji-overview`（总览与路由）、`guji-step1-start`…`guji-step5-output`（按步）、`guji-new-book`（开新书）、`guji-iterate`（迭代：降人审、待审统计与 benchmark、压待审、收单换包、冲 1.0）、`guji-contribute`（写回经验）、`guji-book-log`（书仓里记经验）。
- **经验仓** `plugins/guji/knowledge/`：按小步号 1a–5b 查，见下「经验仓 knowledge」。
- **MCP**（零依赖，标准库）：查 manager 文档与本仓经验、安装并检查锁定的 guji-manager、只读查库。
- **命令**：`/guji:version`、`/guji:note`（随手记一条经验）。

## 目录

```
guji-agent/
├── .claude-plugin/marketplace.json   本仓同时是一个 marketplace（名 open-guji），收录插件 guji
├── plugins/guji/
│   ├── .claude-plugin/plugin.json    插件清单；故意不写 version → 版本＝提交号，推一次就算新版
│   ├── runtime.lock.json            锁定的 guji-manager 版本（版本号、wheel 的 sha256、tag 的提交）
│   ├── STAMP                         版本戳（整数），测更新用
│   ├── skills/<skill>/SKILL.md       skill
│   ├── knowledge/                    经验仓：整理好的经验页、案例、收件箱（约定见其 README）
│   ├── commands/*.md                 斜杠命令（/guji:version、/guji:note）
│   ├── .mcp.json                     MCP 服务器登记
│   └── mcp/                          MCP 服务器（server.py，stdio，只用标准库）、文档查询（docs.py）、锁定环境（runtime.py）、只读接口（managerapi.py）
├── tests/                            离线测试：安装、回退、哈希不符、断网、文档来源、只读接口（替身）
└── scripts/
    ├── check.py                      提交前自检（JSON、锁文件、frontmatter、MCP 握手、戳一致）
    ├── update_lock.py                把锁文件换到某个正式版
    └── bump_stamp.py                 戳 +1
```

## 不同地点怎么接入、怎么更新

更新的单位是**这个仓的一次提交**，跟账号无关：哪个账号的会话拉到新提交，就用新版。

| 地点 | 接入 | 新提交多快生效 |
|---|---|---|
| **终端**（美国服务器、本地 Windows、桌面 App 本地会话） | 一次性：`claude plugin marketplace add open-guji/guji-agent`，`claude plugin install guji@open-guji`，在 `/plugin` → Marketplaces 里打开 **Enable auto-update** | 自动：新会话发第一条消息后 10 分钟内在后台拉新版，提示 `Run /reload-plugins`。手动立刻：`/plugin marketplace update open-guji` → `/reload-plugins` |
| **Claude 云端会话**（claude.ai/code） | 云端会话**不装** marketplace 插件，也不读仓里 `.claude/settings.json` 开的插件。做法：会话里 `add_repo open-guji/guji-agent` 克隆下来，按需读 `plugins/guji/skills/*/SKILL.md`（见下「云端引导」） | 每次克隆或 `git pull` 就是最新；**会话中途也能更新** |
| **claude.ai 网页／Cowork** | 每个账号在 claude.ai 上传或启用插件（按账号，不跨号） | 各号各自重新上传，不适合频繁迭代，暂不用 |

### 云端引导（准备加进 ai-team 的 CLAUDE.md）

```
需要古籍流程的 skill 时：add_repo open-guji/guji-agent（只读即可），
克隆到 /home/claude/guji-agent（已有就 git pull），
先读 plugins/guji/skills/ 下对应的 SKILL.md 再做事。
```

### 锁定的 guji-manager

插件只用 `plugins/guji/runtime.lock.json` 里锁定的正式版，不追 `latest`、`main` 或 `dev`。

```
python3 plugins/guji/mcp/runtime.py status            # 查状态，不联网
python3 plugins/guji/mcp/runtime.py setup             # 下载 wheel、核对 sha256、装进独立环境
python3 plugins/guji/mcp/runtime.py run -- version    # 用锁定版本跑 guji-manager
python3 plugins/guji/mcp/runtime.py guji -- db -h     # 跑锁定环境里的 guji（要先装 cv）
```

终端里也可以用 MCP 工具 `guji_runtime_status`、`guji_runtime_setup`；云端没有 MCP，用上面的命令。Windows 把 `python3` 换成 `python`。安装要 Python 3.10 以上。

- **环境：** 每个版本一个目录，在 `~/.guji/runtimes/` 下（`GUJI_RUNTIME_HOME` 可改）。MCP 启动时不下载、不安装；没装好时，查文档照常可用。
- **每次调用前都核对**实际装的版本，不符就拒绝，不改用其他版本。再跑一次 `setup` 会重装。
- **cv 单独安装，插件不锁也不装。** 用哪版 cv 由 manager 的依赖声明决定；`setup` 照常解析依赖，manager 声明以后会一起装上（v0.7.34 还没有声明）。依赖里的包不归本锁文件核对 sha256。
- **`status` 里 cv 的状态：** `missing` 没装、`incompatible` 不兼容、`compatible` 兼容、`error` 检查出错或 cv 跑不起来（如只装了 wheel、没装资源包）。
- **`guji` 命令由 cv 提供**，所以 `guji_commands` 要等 cv 装进锁定环境才能用，不会去找 PATH 上的 `guji`。要用别处装的，设 `GUJI_BIN`，这时不受版本锁定约束。
- **不跟 `main`：** cv 的 `ensure_manager` 会把 manager 更新到 `main`。锁定环境的子进程设 `GUJI_NO_ENSURE_MANAGER=1`，并去掉 `GUJI_MANAGER_PY`、`GUJI_MANAGER_DIR`（`ensure_manager.sh` 不认前一个变量）。
- **执行机不受影响：** 它们照旧跟 manager `main`，版本可能和插件不同。

升级：`python3 scripts/update_lock.py X.Y.Z` → `python3 scripts/check.py` 和 `python3 -m unittest discover -s tests` → `runtime.py setup` 实装 → 提交。
回退：撤销改锁文件的那次提交，更新插件并重载。旧环境还在就直接用，不用重新下载。

### MCP 服务器

工具（除 `guji_runtime_setup` 外全部只读；只有 `guji_api_read` 读 D1、R2，经 manager 和只读凭据）：

| 工具 | 做什么 | 需要 |
|---|---|---|
| `guji_doc_search` | 全文搜 guji-manager 的 `doc/`、`wiki/` | 能访问 GitHub，或本地检出 |
| `guji_doc_read` | 分段读一篇文档、列目录 | 同上 |
| `guji_command_lookup` | 按关键词／步骤查命令速查 | 同上 |
| `guji_pending_reason` | 列待审原因；按英文名或分类码看说明 | 同上 |
| `guji_runtime_status` | 查锁定版本、安装情况和 cv 状态 | 无 |
| `guji_runtime_setup` | 安装锁定的 guji-manager（写本机磁盘） | 能访问 GitHub、Python 3.10 以上 |
| `guji_commands` | 跑 `guji <步> commands` | 锁定环境里装了 cv |
| `guji_plugin_info` | 报版本戳（测热更新） | 无 |
| `guji_api_read` | 只读查册状态、产物包、待审、任务 | 锁定版本带 `api` 子命令、只读令牌（见下） |

#### 只读接口 `guji_api_read`

跑的是锁定环境里的 `guji-manager api <op>`。参数、返回字段、错误码以 manager 仓 `doc/参考/api只读接口.md` 为准，也可以用 `op=describe` 查。

```
{"op": "volume_status", "params": {"book_id": "<书 ID>"}}
```

- **版本：** 锁定的版本没有 `api` 子命令时，工具直接说明，不跑别处的 manager。返回的 `api_version` 不是 1 时拒绝。
- **操作：** `describe`、`volume_status`、`pack_list`、`pack_get`、`pending_stats`、`pending_list`、`job_list`、`job_get`。名单写在插件里，manager 加了新操作要改插件才开放。`pending_*` 另要 cv 装在锁定环境里。
- **令牌：** 中心库和产物包用 `GUJI_DATA_TOKEN_READ`，任务库用 `JOBSDB_TOKEN_RO`，设在启动 Claude 的环境里。不回退到别的变量。
- **子进程环境：** 只带系统、代理、证书变量，不含凭据的 `GUJI_*` 配置，和上面两个只读变量；其余令牌一律不带。
- **返回：** manager 的 JSON 原样给出（中文不转义）；失败时另加 `exit_code`，部分错误码带 `hint`。
- 超时 360 秒。MCP 服务器一次处理一个请求，慢查询期间别的工具要等。
- 没有 MCP 时（云端）：`python3 plugins/guji/mcp/managerapi.py <op> [params.json 或 -]`。

文档来源：缺省下载锁定版本那个提交的压缩包（约 29 MB），只在内存里保留 Markdown，每个 MCP 进程只下载一次。每条结果都写明版本和提交。
`GUJI_DOCS_REF` 换分支（如 `dev`，缓存 10 分钟，结果里会注明没按锁定版本）；`GUJI_DOCS_DIR` 指向本地检出，文档查询就不联网。
以前用的 `GUJI_MANAGER_DIR` 不再影响文档来源：cv 用它指跟随 `main` 的 manager 目录，会绕过锁定版本。

- 终端：随插件自动起，`python3` 跑 `mcp/server.py`。Windows 上 `python3` 往往只是微软商店的占位程序，起不来：把环境变量 `GUJI_PYTHON` 设成 `python`（或 python.exe 的完整路径），再重启 Claude。不用改 `.mcp.json`。
- 插件更新后 MCP 进程不会自己换，要 `/reload-plugins`。`guji_plugin_info` 同时报"进程启动时的戳"和"磁盘上的戳"，两者不一样就是没重载。
- 云端：暂时直接跑 `python3 plugins/guji/mcp/server.py` 自测；要给云端会话常驻用，以后再考虑远程 HTTP MCP（部署在美国服务器，所有账号一改全生效）。

## 热更新测试步骤

1. 在 A、B 两个账号各开一个会话（终端装好插件；云端按「云端引导」克隆）。
2. 两边跑 `/guji:guji-hello`（终端）或让 Claude 读 guji-hello（云端），记下戳，应该都是同一个数。
3. 任意一处：`python3 scripts/bump_stamp.py "第 N 次测试"` → `python3 scripts/check.py` → 提交、推 `main`。
4. 终端：`/plugin marketplace update open-guji`，再 `/reload-plugins`，重跑 hello，看戳变没变、要多久。云端：`git pull` 后重读。
5. 把每个地点的结果（生效方式、用时）记进下表。

| 日期 | 地点 | 账号 | 旧戳→新戳 | 方式 | 用时 | 备注 |
|---|---|---|---|---|---|---|
| 2026-11-28 | 本机模拟（两套独立配置目录当 A、B） | 模拟 | 0→1 | `marketplace update` + `plugin update` | 约 0.5 秒／号 | 新版进新缓存目录，旧版标 `.orphaned_at`；MCP 新路径报戳 1。运行中的会话仍要 `/reload-plugins` |

## 经验仓 knowledge

古籍整理的经验正文放 `plugins/guji/knowledge/`，按"现在要做什么"或小步号（1a–5b）查，入口是 [knowledge/README.md](plugins/guji/knowledge/README.md)，页面 frontmatter 约定也写在那里。装了插件的用 `guji-contribute` skill 和 `/guji:note` 写回经验；没装插件的 AI 读 [AGENTS.md](AGENTS.md)。`scripts/check.py` 会校验经验页的 frontmatter、小步号和相对链接。

## 开发规矩

- 规格与事实以 guji-manager 仓的 `doc/`、`wiki/` 为准；skill 只写什么时候用、步骤骨架、命令和验收，细节链回去，不抄（同一件事只写一处）。
- 改完跑 `python3 scripts/check.py` 和 `python3 -m unittest discover -s tests`；不要在 `plugin.json` 里加 `version`，否则用户会一直停在缓存版。
- 公开仓：不写令牌、密码、内部地址。
