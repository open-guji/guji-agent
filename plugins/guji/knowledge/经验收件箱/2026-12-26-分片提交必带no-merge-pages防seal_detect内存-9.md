# 大册分片跑 `guji job submit` 必带 `--no-merge-pages`，防自动合并触发 `seal_detect -9`

- **现象（康熙 05 册，2026-12-26）**：
  - 整册 234 页（`#32009`）：`seal_detect` 落盘 32 页（约到 p34）后 SIGKILL（返回码 `-9`），退到 2 进程 / 1 进程仍 `-9`。
  - 拆成 4 片提交（`#32015..#32018`），未带 `--no-merge-pages`：队列自动把后 3 单标为 `duplicate→#32015` 合并回 198 页，结果 `seal_detect` 落盘 38 页（到 p76）后再次 `-9`（`cg_mem_mb` 升至 `7732 MB`）。
  - 小片 26 页（`#32014`，p35–60）：顺利 `succeeded`。
- **正确做法**：
  - 需要分片规避 `seal_detect` 内存增长 / `-9` 时，**每片必须带 `--no-merge-pages`**，并把单片控制在 **≤30 页**。
  - 提交后立即 `guji job ls --book-id <id>` 确认没有出现 `duplicate→#<id>`。
  - 顺带记录：同册若需从 `border_detect` 等中间步重放，`cv` 版本须与册 `corpus` 钉版本兼容（如 `b46` 语料配 `cv v0.12.22`；本地 `v0.12.39` 需 `corpus-base >= b49`）。
