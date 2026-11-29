# guji-agent

开源古籍团队的智能体插件仓：把 [guji-manager](https://github.com/open-guji/guji-manager) 五步流程整理成 Claude 的 skill、命令与 MCP 工具，供 A、B 等多个 Claude 账号共用。

> 现在有一个测热更新的 `guji-hello`、一个路由占位 `guji-overview`、一个零依赖、提供只读查询的 MCP 服务器。其余范围另定。

## 目录

```
guji-agent/
├── .claude-plugin/marketplace.json   本仓同时是一个 marketplace（名 open-guji），收录插件 guji
├── plugins/guji/
│   ├── .claude-plugin/plugin.json    插件清单；故意不写 version → 版本＝提交号，推一次就算新版
│   ├── STAMP                         版本戳（整数），测更新用
│   ├── skills/<skill>/SKILL.md       skill
│   ├── commands/*.md                 斜杠命令（/guji:version）
│   ├── .mcp.json                     MCP 服务器登记
│   └── mcp/                          MCP 服务器（server.py，stdio，只用标准库）与文档查询（docs.py）
└── scripts/
    ├── check.py                      提交前自检（JSON、frontmatter、MCP 握手、戳一致）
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

### MCP 服务器

工具（全部只读）：

| 工具 | 做什么 | 需要 |
|---|---|---|
| `guji_doc_search` | 全文搜 guji-manager 的 `doc/`、`wiki/` | 能访问 GitHub，或本地检出 |
| `guji_doc_read` | 分段读一篇文档、列目录 | 同上 |
| `guji_command_lookup` | 按关键词／步骤查命令速查 | 同上 |
| `guji_pending_reason` | 列待审原因；按英文名或分类码看说明 | 同上 |
| `guji_commands` | 跑 `guji <步> commands` | 本机装了 guji-manager |
| `guji_plugin_info` | 报版本戳（测热更新） | 无 |

文档来源：缺省下载公开仓 `dev` 分支的压缩包（约 29 MB），只在内存里保留 Markdown，缓存 10 分钟，过期后下一次查询会重新下载。
`GUJI_DOCS_REF` 换分支；`GUJI_MANAGER_DIR` 指向本地检出则完全不联网。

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

## 开发规矩

- 规格与事实以 guji-manager 仓的 `doc/`、`wiki/` 为准；skill 只写什么时候用、步骤骨架、命令和验收，细节链回去，不抄（同一件事只写一处）。
- 改完跑 `python3 scripts/check.py`；不要在 `plugin.json` 里加 `version`，否则用户会一直停在缓存版。
- 公开仓：不写令牌、密码、内部地址。
