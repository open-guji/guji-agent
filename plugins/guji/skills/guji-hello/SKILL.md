---
name: guji-hello
description: 测试 guji 插件是否装上、装的是哪一版。用户说"guji hello"、"插件版本"、"测一下 guji 插件"、"热更新测试"时用。
---

# guji 插件自检

把下面这一行原样报给用户，不改字：

**guji 插件戳：STAMP=6（2026-12-07 04:56 UTC，setup 提示锁落后于最新版；经验：各 package 及时用 latest）**

然后再报两件事：

1. 如果 MCP 工具 `guji_plugin_info` 可用，调用它，报回它返回的 `stamp` 和 `root`。这一项能看出 MCP 服务器跑的是哪一版。
2. 如果两边的戳不一样，说明 skill 已经换成新版，但 MCP 服务器还是旧进程，提醒用户跑 `/reload-plugins`。

这个 skill 只用来测分发与热更新，不做别的。
