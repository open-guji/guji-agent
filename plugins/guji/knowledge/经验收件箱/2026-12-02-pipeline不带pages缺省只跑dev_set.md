---
step: 4c
applies_to: 0.7.85
updated: 2026-12-02
source: 脉经 99k3i35yww 第 2 册重跑核人裁绑定（2026-12-02）
---

# `guji pipeline`／`guji step` 不带 `--pages` 缺省只跑 dev_set 那几页，整册重跑要带 `--pages all`

## 现象

改了账（uid 账、人裁事件）后想让整册人裁重新绑上，跑 `guji pipeline guji_default <册> -w <工作区> --from char_decide --no-pack --force`，日志只有 4 页 `char_decide pNN: 完成`，其余页的产物时间戳没动，人裁仍是旧状态（`human_unbound` 还在）。结果会让人以为修法没生效。

## 原因

`guji step`／`guji pipeline` 的 `--pages` 缺省是册配置里的 dev_set；脉经第 2 册的 dev_set 刚好 4 页，与 `--force` 无关。（cv #2529 会在没给 `--pages` 时于开跑前打一行提示。）

## 做法

- 整册重跑带 `--pages all`（也可手列页号），重跑后核日志里 `char_decide p` 的行数＝页数，再去产物里核（`products/<册>/char_decide/pNNNN.json` 的 `evidence.human_unbound` 全册应为 0）。
- 改了钉子、重跑 `--from row_segment` 时，管线会自动给改动页入 uid 账（日志「字格身份账：N 入账」），本机账多了未推的行；要等中心库账修完再对齐时，先备份本机 `feedback/uid/2.jsonl`、去掉未推行，pull 后再 `guji uid advance`、推库读回 rev。
- 判断「绑没绑上」用产物里的 `channel`（human）和 `evidence.human_unbound`，别用单独读绑定缓存的结论：缓存按定字后状态算，步内按定字前状态算，两者的 `cells_sha`（有无 `@alt` 后缀）可以不同。

## 涉及

- 小步号：4c 定字（char_decide）
- 哪本书：脉经 第 2 册
- 命令／版本：guji pipeline、guji uid advance；cv 0.10.23、manager 0.7.85
