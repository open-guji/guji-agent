---
step: 2b
applies_to: all
updated: 2027-01-02
source: 字貫，用户 2027-01-01 定新分类；cv dev ecadd5d2 起（下一版 cv）；cv doc/参考/页面分类page_layout.md
---

# 页面分类 page_layout：页类＋预设＋参数叠加；旧写法已删，要迁移

## 什么时候用

给一册写页型（封面、表格页、名单页、官衔页、卷首页、无参校本页、按页列数、自由版式的分块）时；或者新版 cv 读配置报「还在用 page_layout 之前的页级写法」时。旧写法（`page_kinds`、`table_cols`／`roster_cols`、五步 `expected_cols_pages`、`layout_hints`、`chars_per_line_pages`、params 里手写的 cover_pages 等）用户 2027-01-02 定删掉：新版 cv 读到就报错。

## 做法

1. 分两层：页类 `class` 是 cover／label／colophon／body／custom（custom 取代 uncertain，缺省不切）；body 下挑一个预设 `preset`：default、blank、roster、toc、table、edict、juanshou、juanti、guanxian。预设只是一包参数，书层、组层可以自己加（`page_layout.presets`，可 `extends`）。
2. 册 yaml 里写：

   ```yaml
   page_layout:
     pages:
       "1-2": cover
       "8-10": {preset: table}            # 按表格切（自动开表格三步）
       "11": {preset: table, cut: off}    # 表格页但整页跳过（旧 page_kinds.table 的行为）
       "30": {cols: 10, rows: 14, columns: {"9": banxin}}
   ```

   页号只写在册 yaml；书层、组层只写 `presets`、`default`。
3. 看一页最后生效什么、来自哪层：`guji-cv book show <册> --page N`。
4. 旧写法的册迁过来：`guji-cv book migrate <册>` 干跑（比合并参数和各步新旧口径指纹），相同才 `--apply`（注释不动，写后读回）；同时改版本加 `--cv-version X`；云端加 `--offline`；按页列数只写在部分步的加 `--fill-cols`。
5. **迁之前**：读这本书 yaml 的 cv（收单、land-web、执行机、本机）都得是认 page_layout 的版本——更旧的 cv 读到 page_layout 不报错、当没写（封面、表格页会按正文切）。顺序按 cv 文档「迁移顺序」：发版 → 读方升版并临时开兼容 → Ops 设最低版本 → 逐书迁 → 撤兼容。
6. **自由版式（有 `layout_hints`）的册**：改写前先在旧写法下对现有产物跑一次 `guji-cv fp-migrate`，把 manifest 存回产物包或书仓，再 `migrate --apply --fp-migrated`。不然现有产物整册报 block_detect 过期。

## 为什么

旧写法一个意思散在五六个字段、好几步参数里，各书写法不一。新写法一页一句话，参数像 CSS 一样层层覆盖（代码缺省 → 各层 default → 各层 pages，块继承页、列继承块）。编译出来的还是原来那些字段，所以 36 个书仓 643 册有页级写法的换写法前后参数逐项相同；旧产物靠 migrate 记的 `legacy_params_hash` 照认新鲜，离线干跑 612 册新旧口径指纹全同。

## 注意

- 表格页一册里要么都切、要么都不切（表格三步按册开）；要切就要格网版式。切出来的照旧进待审（table_hold_pass）。
- 半文半表页按列切表格，要在册里写 `layout: grid_table`；不写就照旧跳过那几列。
- 无参校本页写 `ref: none`（多半整册一段 `"1-140": {ref: none}`）。
- 探测、登记命令（`guji start pagekinds-detect --write`、官衔页参数）在写了 page_layout 的册上会写新写法。
- fmt、note（如 `big_min_w`）、marks、tiers 现在只解析，还没有步读；要用的步声明 `page_layout_keys`，只有写了的页会过期。

## 相关

- cv `doc/参考/页面分类page_layout.md`（写法、编译对照表、核对脚本）
- cv `doc/design/表格处理-CV1到4步.md`（表格切分算法）
