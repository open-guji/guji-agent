---
step: 4c
applies_to: cv 0.10.23, guji-manager 0.7.85
updated: 2026-12-02
source: 脉经 99k3i35yww 第 2 册重跑核人裁绑定（2026-12-02）
---

# `guji pipeline … --from char_decide --force` 不带 `--pages` 只重跑了几页，要把页号列全

## 现象

改了账（uid 账、人裁事件）后想让整册人裁重新绑上，跑 `guji pipeline guji_default <册> -w <工作区> --from char_decide --no-pack --force`，日志只有 4 页 `char_decide pNN: 完成`，其余页的产物时间戳没动，人裁仍是旧状态（`human_unbound` 还在）。结果会让人以为修法没生效。

## 做法

- 用 `--pages` 把要重跑的页号列全（`ls products/<册>/cell_shrink` 取页号拼成逗号串），重跑后核日志里 `char_decide p` 的行数＝页数，再去产物里核（`products/<册>/char_decide/pNNNN.json` 的 `evidence.human_unbound` 全册应为 0）。
- 改了钉子、重跑 `--from row_segment` 时，管线会自动给改动页入 uid 账（日志「字格身份账：N 入账」），本机账多了未推的行；要等中心库账修完再对齐时，先备份本机 `feedback/uid/2.jsonl`、去掉未推行，pull 后再 `guji uid advance`、推库读回 rev。
- 判断「绑没绑上」用产物里的 `channel`（human）和 `evidence.human_unbound`，别用单独读绑定缓存的结论：缓存按定字后状态算，步内按定字前状态算，两者的 `cells_sha`（有无 `@alt` 后缀）可以不同。

## 涉及

- 小步号：4c 定字（char_decide）
- 哪本书：脉经 第 2 册
- 命令／版本：guji pipeline、guji uid advance；cv 0.10.23、manager 0.7.85
