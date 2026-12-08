# bench 单 `--dataset-ref` 写缩写 sha，整批 blocked

- **现象**：任务库 bench 单（cut-gate、cut-gate-cell 等）blocked，原因「缺资源 gold：自动取测试集仓失败：fatal: couldn't find remote ref 09c4a593c」。12-05 cut-bench 1.9.0 重标一次交 45 单，全因此作废（#22309–22353）。
- **原因**：执行方按名 `git fetch` 金标仓，缩写 sha 远端不认，只认完整 40 位提交号或分支名。
- **做法**：`--dataset-ref` 一律写完整 40 位（先 `git rev-parse` 展开）。重交后把旧单 cancel，免得 blocked 单堆在队列里被误当失败。
- **防护**：manager #2126 让新交单拒收缩写；`guji job retry` 原先不重新校验（旧缩写单重排仍 blocked），manager #2150 补上。
