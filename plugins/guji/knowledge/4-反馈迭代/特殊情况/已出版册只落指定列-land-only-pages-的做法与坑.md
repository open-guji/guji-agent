---
step: 4c
applies_to: all
updated: 2026-12-04
source: 脉经第 1 册（已出 v0.1）钉 4 列后按列落 book-text 的实做
---

# 已出版册只落指定列：用 `guji land --only-pages 页:列`，先只读看计划，再 `--text-apply`

## 场景
册已上线，后来钉了几列（切分修正），重跑那几页。重跑的页里还会带出别的变化（字形库、新人裁带出的字），这些不想一起落进已出版文本。换包落 book-text 的老命令只能整册落，没法只落几列。

## 做法（manager ≥ 0.7.93 / dev 含 #1789）
1. 只读计划：`guji land <册> -w <工作区> --text-id <book-text 条目 id> --text --only-pages 13:8,54:6,18:12 --book-text <book-text 仓>`。`页:列` 可写区间（`12:3-5`），也可混写整页；一次一册。看 `reports/<册>/_land/text-plan.tsv`，应当只剩你要落的格。
2. 计划对了，同一条命令把 `--text` 换成 `--text-apply`：范围外的页和列按 book-text 现行不动，独立 worktree 里升 patch、跑检查、推 dev。
3. 读回：用提交里 `1.char.json` 逐格比（`git show <提交>:<路径>` 和它的上一个提交，按 u 比字、比格集），确认只有要落的格变了。

## 坑
- **`--text-id` 缺省是殿本。** 非殿本的书不给会报「book-text dev … 里 N 没有 text_version：不导出、不写 book-text」，看着像书没入库，其实是 id 缺省。
- **先把本机 book-text 拉到 origin/dev。** 落的是独立 worktree（每册重置到 origin/dev），但本机检出落后很多时，计划里的「现行字」可能是旧的。
- **`guji events route` 不带批次名会路由所有待回流的批次**，把别人的批也消费掉。要路由自己的批，先确认命令里批次名不为空；误跑了用 `guji db pull --force` 退回再重来。
- **钉了列之后，该列不再走备选列（alt）识字。** 开头或列尾的并排两字（a/b）如果钉成单个 `char` 格，识字会出成未放行（本例：开头「豆｜重」变「輕」、列尾「在｜之」变「璧墨」）。钉的时候把并排字钉成夹注格 `jiazhu_a`/`jiazhu_b`，重跑后再逐格比 id 和字。
- **钉时把格底收在版框上沿之上**，别压到黑条上，不然字框会裹进黑条读错字。
- **格身份（u）账：钉错一版再改回，旧 u 会丢。** `guji uid advance` 只拿本页**上一份**切分对照。本例 18:12 第一版钉把开头夹注 1a「豆」(u2573)／1b「重」(u2575) 并成一个 char 格，advance 照实记「2575 并入 2573」；改回夹注后它只看到「2573 拆成两半」，给 1b 发了新号 14780（split_from 2573），不会去认回 2575——尽管框一模一样。结果 `u_retired` 里 2575 指向「豆」，按旧号找「重」会找错格。
  - 防：钉之前先出草稿看叠框图（`guji seg pin` 不加 `--write`），别把错的一版推库再改；改格种类用 `--kind`（manager ≥ #1817），别手改分片。
  - 查：落完看 char.json 的 `u_retired`，或 `guji uid show <册> --u <旧u>` 看来历；`into` 指向的格字不对就是这类。
  - 修（身份账维护者做）：确认没人裁／票挂在旧 u 后，`guji uid retire-into <册> 旧u:新u --why …`（先干跑、再 `--write`），`guji db push --only feedback/uid/<册>.jsonl`，另取一份干净副本读回 `uid show`、`uid verify`。本例改成 2575→14780（GM2 12-04）。book-text 的 `u_retired` 等下次落文本才跟上。
- 重跑只改 12/13/18/54 这样的页，也会带出这些页上别的格的字变化；只想落钉的列就必须用 `--only-pages`，不要整册 `swap book-text`。
