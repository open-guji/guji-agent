# lib_missing 新字快审：数据准备、裁图、出页命令

[../SKILL.md](../SKILL.md) 的长命令表。依据与汉书 12-15 实例：[lib_missing 新字快审](../../../knowledge/4-反馈迭代/特殊情况/lib_missing新字快审-按字出char_card页.md)。

## 一、数据准备（云会话从零）

1. 环境：`uv venv --python 3.12`；`uv pip install -e "open-guji-cv[torch,dev,datastore]" -e guji-manager --extra-index-url https://download.pytorch.org/whl/cpu`；`export GUJI_WORKSPACE=<书仓>`（不设则 products、source 都找不到册配置）。
2. 册配置：`guji db pull --only books/ --no-rebuild`（只拉配置，不拉整库；这是仅拉配置的例外，**拉整库做入库时不加 `--no-rebuild`**）。
3. 产物包：每册 `rm -rf products/<册>` 后 `guji products pack fetch <册>`（★main 包，含 `cell_shrink`，约 100–200 MB 一册）。
4. 原图：`guji source pull <册> --to <目录>`（页图 `<页>.png`）。
5. 字体：`guji font fetch`；build 时加 `--font-dir <open-guji-cv>/fonts`，否则生僻字显成码位，页顶红条提示缺字体。

## 二、裁图（只裁格本身，用 cell_shrink 字框）

```bash
guji review-pages crop --cells ids.txt --shrink-dir "$WS/products/{vol}/cell_shrink" \
  --pack-dir "$WS/products/{vol}" --pages-dir '<原图目录>{vol}' --page-name '{page}.png' --out crops/
```

格号写 `<册>:<页>:<列>:<序>`（夹注半格带 a/b，如 `24:113:1:17a`），`ids.txt` 一行一个。出图后 `missing` 必须为 0。

## 三、出页、发布、收结果

items.jsonl 每格一行：`{id, pre(整理本字), pre_conf(A 档 high、B 档 mid), img(裁图路径), kind("机器首选X")}`。

```bash
guji review-pages build char_card --items items.jsonl --book <书ID> --out card.html \
  --per-card 3 --allow-missing-u --skip-seg-gate "<理由>" --font-dir <cv>/fonts
```

- 书有字格身份账而这些格查不到 u 时才加 `--allow-missing-u`；切分硬闸要越过就写理由（记进 `seg-hardgate/skipped.log`）。
- 发布带 `capabilities {"db":{}}`；结果在 db 集合 `review`：逐格 `c_<格号>`（`v`＝`unclear`／`seg`／`pick:<字>`），页文档带 `cards:[{char, pick, cells, bad}]`；整卡对则 `pick==char`。
- 参考量（汉书 12-15）：565 个 lib_missing 格、399 个整理本字；A 档 11 字、B 档 71 字，共 82 字 219 格约 9 页；用户一次点完，81 字对、1 字改（冇→有）、9 格看不清。

## 四、AI 预判（出页前，12-04 规矩）

把待审格按「判定字／参校字」排序拼成 1 倍图带上下文的对照图（每张 50 格），AI 逐格判：有把握写字，拿不准写 ?，切坏写 X。有把握的 `guji review-pages char ingest <结果> --level ai --reviewer claude-<书线> --batch <批次>`（level=ai、channel=vision、带锚框）；只把拿不准的出页给人。AI 判定不当文意放行证据。

## 五、速审页自动发布

闸门脚本 `plugins/guji/scripts/review_gate.py --good <对的列数> --total <抽样列数> --ws <速审工作区> --book <册> --out <页.html> --bad-cols <坏列>`：Wilson 下界 ≥0.95（80 列须全对，79/80 只有 0.933）才出速审页（`guji review-pages char sheet --unadmitted --per-char 3`），没过线退出码 1，列坏列回 2b 查因再重验。人点完 `guji review-pages char ingest --reviewer <审查人>`，然后 `guji db push`。
