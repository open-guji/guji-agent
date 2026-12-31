---
step: 1f
applies_to: all
updated: 2026-12-14
source: 后汉书 12-12 实测（QTW 4a 试跑 12-14 补 frontmatter）
---

# 新书首次落字 book-text（出 v0.1）的步骤与坑（后汉书 12-12 实测）

适用：书在 book-text 里还没有条目，要出各册粗校 v0.1（不上站）。

1. add_repo open-guji/book-text（push），`git clone --depth 1` 到 /home/user/book-text，推 `dev`，不开 PR。
2. 手建条目（12-14 起用脚本：`python3 plugins/guji/scripts/book_text_init.py <书id> --book-text <检出> --source-name … --total <章数>`，先看打印再加 `--apply`；下面是它做的事）：`Book/<末三位逆序…>`，路径＝书 ID 倒数第 3、2、1 位各一级再加书 ID（988g25ri0x → Book/i/0/x/988g25ri0x）；放 `manifest.json`（抄同类书，改 id、source_name、note，chapters_total 随章入库自动更新）和 `default/index.json` 骨架（version_label、revision 0.1.0、book_id、guji_markdown 0.2.0、chapters []、total_chapters 0、source{name,license}、fetched_at；缺 source/fetched_at 会过不了 V2）。
3. 每册三步：`guji text launch prepare <册> -w <ws> --label <main 包> --book-text <检出> --title "<卷N至卷M>" [--force]` → `guji uid init <册> -w <ws> --from-book-text <检出> --text-id <书ID>` → 同一条 prepare 再跑一遍（加 `--no-fetch`）。第一遍出无 u 的章，V2 会报「没上 u」；uid init 后第二遍才出 char v0.6 并全过。
4. 章号按册号位数（27 不是 027）；`--title` 里的「卷…至卷…」要写成「卷十上考證至卷十三」这种，juan 由它推，推错（如「卷一上考證…」只取到首个卷号）要事后核 index.json 的 juan。章题别从 yaml 注释整行取。
5. 判停有「算法再处理」格：用户同意时加 `--force`（后汉书 12-12 例）；不加会退出码 2。
6. 全部册出完再 `git pull --rebase origin dev` 后推 dev；提交信息放「版本记录」行。`python3 scripts/local_check.py --dev` 要全过。
7. 书仓侧：`guji db sync -w <ws>`（Stale 时先 db pull，再 sync）把 u 账推中心库；`guji glyph-db set-edition --edition <书ID> --apply` 补字形库 edition。
8. 批量跑 32 册用前台分批（见书线自续规矩）；`nohup` 后台会被停。
9. 任务库 command 单：`--run` 每条一个命令串，可重复，`products pack fetch` 与 `close-check` 都要带 `-w {ws}`；cv 写 `v0.10.62` 这类 tag（短 sha 找不到）。close-check 第 12 项（Step9 的 N.md）、第 15 项（国内书影页面范围旁车）在任务库单里必挂：第 12 项本机补 `guji output export -w <ws> md <册>`（需 GUJI_PRODUCTS_DIR 指向已取包），第 15 项要 `guji source pagemeta <书> <册> --src-sizes`，属 G2 前置。
