---
step: 2d
applies_to: 0.7.x
updated: 2026-12-06
source: GM2 实现 guji family（接口 GM4 定）
---

## `guji family`：形近字族流水的命令

流程见 `形近字族流程.md`；命令是 `family_flow.py` 的薄包装，用法全文见 manager `doc/2-自动化流程/形近字族命令.md`。

- 四步：`guji family cluster <书> <族>` → `name-page`（出名页，发页人手）→ 收票后 `train` → `register [--with-family]`。`--dry-run` 只打印命令与读写文件。
- spec 用 YAML，**必填**：`name`、`chars`、`outsiders`、`fold: volume_mod_5`、`p_min`、`sim_model`、`norm_stroke`；缺一项 exit 2。`sim_model` 要和 cv 当前 `glyph_match.sim_model` 一致，否则分类器和匹配用的嵌入不同，登记后失效。
- 重聚类会作废旧页：`cluster` 后没重新 `name-page`，`train`／`register` 直接 exit 3，别拿旧页的票训新聚类。
- 登记不许退档：新 `pair_clf` 任一对 tier 低于现行，`register` exit 1、不拷文件；补齐旧刻例标签重训，不提供 `--force`。
- 坑：他类（outsiders）留出折以前用 `hash(str(id))%5`，Python 字符串哈希每进程不同，留出成绩不可复现；现在统一册号%5（库 patch 型带来源册号 `X:v<册>:…`，没册号的旧嵌入用 crc32）。
- `register` 不自动推库，之后 `guji db pull` → `push --dry-run` → 推 → 读回。
