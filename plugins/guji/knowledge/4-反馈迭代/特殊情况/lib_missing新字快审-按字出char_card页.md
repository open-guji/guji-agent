---
step: 4a
applies_to: all
updated: 2026-12-15
source: 汉书 12-15 lib_missing 新字快审（82 字 219 格，用户点完 81 字对、1 字改）
---

# lib_missing 新字快审：按字出 char_card 页

**归属（12-15 复盘）**：这套是 **2c 的出口**，新册 2a 第一轮标 main 后就该做，不是 v0.1 之后的 4a 活；汉书拖到 v0.1 后才做是流程漏洞，已加硬闸（`guji launch prepare`）。老册遗留才在 4a 补。

**什么时候用**：待审里 `lib_missing`（整理本有字、字形库该字零样本，`detail` 为 `all_zero:字`）的格，一批里同一个整理本字常有好几格。机器无从匹配，要人看一眼定字，定了才能回库（回库归 CV3/GM2，书线只出页、收结果，不直接落字）。常规做法见 manager wiki 的[字形快速入库](https://github.com/open-guji/guji-manager/blob/main/wiki/自动化流程/字形快速入库.md)，本页是其中「整理本有字、库没样本」这一支的数据准备。

## 一、先分档（只靠文本证据，不判字）

从各册待审明细（round-check 的 cells.tsv，列有 `pending_reason`、`ref`＝整理本字、`top`＝机器首选、`tok`、`detail`）取 `pending_reason=lib_missing` 的行，按整理本字归并：

| 档 | 条件 | 怎么处理 |
|---|---|---|
| A | 同一整理本字 ≥3 格，机器首选始终是同一个字，无 near_form 标记 | 出页，高置信，排最前 |
| B | ≥2 格，无 near_form | 出页 |
| C | 单格或带 near_form | 单格字另批；近形的先查形近字组，不上本页 |

**形近的要先挂形近字组**（用户 12-15 指出：𨽻 应该有形近字组）：整理本字与机器首选是形近真字（浙／折、舂／春、熏／重、住／任）或罕用字有近形字时，不要当孤立新字快审，先按[形近字组-从待审格分析](../形近字组-从待审格分析.md)判是否进组，进组的走形近线。

## 二、数据准备（云会话从零）

1. 装环境：`uv venv --python 3.12`；`uv pip install -e "open-guji-cv[torch,dev,datastore]" -e guji-manager --extra-index-url https://download.pytorch.org/whl/cpu`；`export GUJI_WORKSPACE=<书仓>`（不设则 products、source 都找不到册配置）。
2. 册配置：`guji db pull --only books/ --no-rebuild`（只拉配置，不拉整库）。
3. 产物包：每册 `rm -rf products/<册>` 后 `guji products pack fetch <册>`（取★main 包；含 `cell_shrink`，约 100–200 MB 一册）。
4. 原图：`guji source pull <册> --to /home/user/img<册>`（页图 `<页>.png`）。
5. 字体：`guji font fetch`；build 时加 `--font-dir <open-guji-cv>/fonts`，否则生僻字显成码位，页顶红条提示缺字体。

## 三、裁图：只裁格本身，用 cell_shrink 字框

不要手写 quad_page 裁图（会带进邻字和栏线，人当成切分问题；还踩过坐标镜像，见[按格号取原图](按格号取原图-坐标系与夹注半格的坑.md)）。用：

```bash
guji review-pages crop --cells ids.txt --shrink-dir "$WS/products/{vol}/cell_shrink" \
  --pack-dir "$WS/products/{vol}" --pages-dir '/home/user/img{vol}' --page-name '{page}.png' --out crops/
```

格号写成 `<册>:<页>:<列>:<序>`（夹注半格带 a/b，如 `24:113:1:17a`），`ids.txt` 一行一个。出图后看 `missing` 为 0。

## 四、出页、发布、收结果

items.jsonl 每格一行：`{id, pre(整理本字), pre_conf(A 档 high、B 档 mid), img(裁图路径), kind("机器首选X")}`。

```bash
guji review-pages build char_card --items items.jsonl --book <书ID> --out card.html \
  --per-card 3 --allow-missing-u --skip-seg-gate "<理由>" --font-dir <cv>/fonts
```

- `--per-card 3`：同字一卡看 3 格、其余跟随，页上有「本页其余都对」批量键，点一格存一格；不要自己手写 HTML（手写版无批量选项、样式不统一，被用户退回，12-15）。
- 书有字格身份账而这些格查不到 u 时加 `--allow-missing-u`；切分硬闸要越过就写理由（会记进 `seg-hardgate/skipped.log`）。
- 发布带 `capabilities {"db":{}}`；已发过的同一链接**原地重发**，别另开新页。
- 结果在 db 集合 `review`：逐格文档 `c_<格号>`（`v`＝`unclear`/`seg`/`pick:<字>`），页文档带 `cards:[{char, pick, cells, bad}]`；整卡对则 `pick==char`，被改字的卡 `pick` 是新字。读回后：`pick==整理本字` 的字可交 CV3/GM2 回库；`pick` 不同的字是整理本疑错（汉书 冇→有，原图是普通「有」），转改字流程；`unclear` 的格留待审。
- 发给用户前自己要实点一格读回，确认 db 存上；页顶红条「没连上后台存档」时先别标。

## 五、数字（汉书 12-15）

565 个 lib_missing 格、399 个整理本字；A 档 11 字、B 档 71 字，共 82 字 219 格上页，约 9 页。用户一次点完：81 字整理本字对，1 字改（冇→有），9 格看不清。
