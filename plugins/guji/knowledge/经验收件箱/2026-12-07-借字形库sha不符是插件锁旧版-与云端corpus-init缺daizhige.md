---
step: 1c
applies_to: 0.7.x
updated: 2026-12-07
source: 全上古三代秦漢三國六朝文（Book 98y4ks162q）001/002 册冷启动卡点复盘；GM1 查根因
---

# 借字形库报「还原后 sha 不符」是 manager 太旧；云端 cv wheel 的 corpus init 缺 daizhige

## 1. 借库 `glyph_lib.borrow` 后 `db pull` 报 MaterializeError「还原后 sha 不符 2 个」

- **现象**：workspace.yaml 加 `glyph_lib.borrow: [{from: 995ejelvk0, scope: human}]`，`db pull` 报 `还原后 sha 不符 2 个（output/glyph_store/evictions.jsonl、exemplars.jsonl）`；`--repair-gaps` 无效。
- **根因**：不是被借库（全唐文）的数据坏了，是本机 manager 太旧。插件 `runtime.lock.json` 曾锁在 0.7.38，而字形库四表（glyphs／exemplars／admissions／evictions）自 manager 0.7.102 起「按主键升序的文件，导入不再推只是行号变了的行」，库里这几张表的 `src_line` 允许过时；还原时要按主键排回才对得上 sha，这个读法 0.7.38 没有，按行号拼就必然 sha 不符。
- **验证**：12-07 用 manager 0.7.106 整拉 995ejelvk0 的 `output/glyph_store/`（约 76,750 张图、67 MB、194 秒）成功；同一批行按行号拼 sha 不符、按主键拼 sha 相符。
- **做法**：借库前先 `guji --version`／`pip show guji-manager` 确认 ≥ 0.7.102（建议当前最新）；旧了就升（`guji_runtime_setup` 装锁定版；锁 12-07 起已升 0.7.106），不要靠 `--repair-gaps` 绕。
- 凡是 `db pull` 报「还原后 sha 不符」且涉及字形库四表，先查 manager 版本，再怀疑数据。

## 2. 云端 cv wheel 环境 `corpus init` 报「引擎仓的文件与底库 b38 不符」

- 原因：wheel 的资源包不带 `corpus/external/daizhige_*.txt`；`guji corpus fetch` 要先有册钉的清单，形成鸡生蛋。
- 解法：用 manager 环境的 python 读 base 清单（`ops.corpus_pack.base_manifest_path(ws, 38)`），把缺的文件按 sha 经 `BlobCache`／`WorkerSource` 从 R2 取回，放到 site-packages 同级 `corpus/external/`，再 `corpus init`，写出 v1，`corpus verify` 干净。

## 3. `guji font fetch` 与稀有字模板首建约 33 分钟

首次建稀有字模板（42,703 字）要后台跑；字体与模板都在本机缓存里，换会话／容器即丢。见 GM1 对缓存提速的评估（另记）。
