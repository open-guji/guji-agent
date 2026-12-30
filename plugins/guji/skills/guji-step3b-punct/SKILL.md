---
name: guji-step3b-punct
description: 第三步 3b 标点的做法：出段、模型直标、字流校验与修复、转 punct 线、local_check、小注引文引号、改字后局部重标。用户说"标点""断句""punct 线""书名号引号""小注引号""local_check""check_out""to_punct""标点验收""标点抽样""build_segments""repair""分段符""标题符"时用。判字用 guji-step3a-judge，专名用 guji-step3c-entity。
---

# 3b 标点

**这页是可直接照做的手册**：顺序、命令、校验清单、坑、停下来问的条件都在本页；一遍同出（标点＋专名）的提示词与脚本在 [templates/3b3c](../../templates/3b3c/)，成本与实测数据在 [references/runbook-numbers.md](references/runbook-numbers.md)。依据在 [3b3c 可复用流程](../../knowledge/3-文意与知识/3b3c-标点专名对位-可复用流程.md)、[后汉书实测与省钱做法](../../knowledge/3-文意与知识/3b标点专名一遍-后汉书实测与省钱做法.md)、[第三步主流程](../../knowledge/3-文意与知识/主流程.md)。**3b 不改字**，写 book-text 的 punct 线，点号记 `(anchor, mark, pos)`。**3b 目前没有 `guji text` 生产命令**，走 `tools/dianjiao/` 脚本（脚本参数现查各脚本 `-h` 或读脚本头；模板里的路径写死为后汉书，换书时改 book id 与目录）。

## 入口检查

- 新册（2026-12-30 起）：2d 出口判停已过、3a 文意判字完成并已仅重跑 `char_decide` 升后 3a ★main，本地暂存（`guji text stage-export` 产出 `reports/<册>/_staging/`，含 `<章>.char.json` 与 `umap.json`）已刷新，册配置冻结；已上线老册照旧读 `book-text`。
- **页序正确**：页序乱的册别硬标，先出读序表，按读序拼正文，缺页接缝处硬断句。
- 本册没有未判完的 3a 疑问格；有就先 3a（无疑问格时标点专名可直接一遍同出）。
- 字符线之后若有改字：见第 8 步。

## 一轮的顺序（每册）

1. **出段**：`tools/dianjiao/build_segments_v2.py <暂存或book-text的<册>.char.json> 空q.jsonl 空lay.jsonl <工作目录> --vol NN --prefix S`（q、lay 传空文件；约 1500 字／段，加前后各 2 列只读上下文；本地暂存已自带 `umap.json`）。不要写 `--pages`，缺省就是整册；看末行「出段字数／全册字数」是否相等。大段容易空输出或超时，空输出就拆半重跑。标点与专名可同遍出（一遍同出时每批 9 段左右）。
2. **模型直标**：子会话按提示词一遍标（模板 `templates/3b3c/prompt_3b_v1.md`，换书改人名地名例）。提示里必写：**不要写生成脚本，直接逐字写出**；不用「·」「~」；不增删改任何汉字；`⟨pN⟩` 页标去掉、跨页句连写。每个子会话做 7–13 段（单段单起子代理贵三倍，别这样做）。**多个子会话共用 /tmp 脚本名会互相覆盖：要求各用独立目录。** 漏段用缺段清单补派，不重派整批。
3. **字流机检（必做）**：`OUTDIR=<目录> python3 check_out.py <目录> SNN A`，必须 OK（核「汉字未改」；约三成的段有单字偏差：汉书 33%、全唐文 9%）。不过的用 `repair.py` 得 `SNN.A.fixed.json`（去 `·`、多余 `~`、修字流），仍不过重做。
4. **转 punct 线**：`mk3b.sh NN`（`templates/3b3c/`）调 `to_punct.py` 生成 `<章>.punct.json`／`<章>.entity.json`（要 `umap.json`）；**缺段、缺字、缺页会报错停下、不写书**，按列出的段补派后重跑，别加 `--partial` 绕过。随后补标题符前断行与末尾断行，写 `version` 0.1.0。新册直接放到 `_staging/<章>.punct.json` 跑 `guji text punct check <暂存目录> <章>`，交 **3d** `guji text launch prepare --staging …` 随 `char/cord/norm` 一次落 `book-text`；已上线老册照旧写 `index.json` 的 `punct_version`／`entity_version` 并拷入 `book-text`。
5. **小注引文引号**（用户 12-04 定，各书一律）：小注（夹注、双行注）里称引他人的话一律加「」，引中引用用『』；引文以逗号结尾时逗号放引号外，以。？！结尾时标点放引号内。
6. **入库检查**：`build_texts_index.py` 重建 index（headings 只能这样算）→ `local_check.py`（含 `--dev`／strict／collated）全绿；另自检：
   - [ ] `check_punct_coverage.py`（已并入 local_check）漏标 0 处；「整段没有专名」的提示逐条看过，确是本来没有名字（表、历法、药方）才放过
   - [ ] 引号、书名号成对；`《》` 内不加「·」
   - [ ] 相邻点号无异常；同一 `(anchor, mark, pos)` 无重复
   - [ ] 每个标题符前一字带分段符；册末最后一个标题符后有分段符
   - [ ] 手写的 `stats.points／commas／periods` 同步
   - [ ] index.json 各册 `punct_version`／`entity_version` 与文件一致
   通过后推 book-text `dev`（标点线改动大多只升 patch，`bump_original.py`）。
7. **不再按书验收抽样**（用户 12-13 定：各书标点算法没有区别）。金标集由用户标一次、存 dataset；`guji text punct sample／record／check`（manager）只用于做金标集与机检。
8. **改字后局部重标**：单字替换只修锚点（`punct_redo.py` plan／apply）；增删字、整句改要重标；改点号后同步 stats。

## 判断表

| 情形 | 做法 |
|---|---|
| `check_out` 不过 | `repair.py`；仍不过重做该段 |
| 模型写了「·」（如《易·下》） | `repair.py` 去掉（会让字流多一字、格序溢出） |
| 子会话漏段 | `to_punct.py` 会列出缺段，按清单补派 |
| 册内页序乱 | 先读序表，不标 |
| 跨段引号不闭合 | 接受（跨页句已连写，跨段难免） |
| 标题头被排到上一段正文末尾 | 入库前修 |
| 类目行里有异体字（如「𩔖」） | 要识别，否则 `##` 缺失报 F-OV-12 |
| 二路抽检 | 只表稳定性（标点位置 F1≈0.89、专名 F1≈0.80），不是准确率 |

## 要问用户

标点体例变更（如小注引号、书名号体例）。要改 guji-format 规范：不自己改，先告诉用户。大批量模型调用花钱超 30 美元先问（后汉书全 32 册约 800 段；汉书 29 册约 30–45 美元，按每段约 1.5–2 万 token 预算，别按 3 万估）。其余流程内的事直接做、做完报一行。

## 坑

- **整段漏标不会自己冒出来**：2026-12 三部史书 26 册第 204 页以后没有标点，另有 61 处长段有标点没专名、8 处中间没标点，都是事后全仓扫才发现。原因是出段脚本页码写死、子会话跳段、转换脚本缺段照写。现在三处都会报错或提示，看到提示要查，不要当噪声。
- 模型典型错：逗号错位一格（落在「撰」前，应在撰后）；引文闭合位置不对（把提要作者的话包进 `」`）；列举句少断；句末缺 `。／？`。三个及以上并列名词用顿号，提示里写条款能小改善，句号／逗号取舍是主观面，最终靠人复核。
- 对维基文库的停顿一致约 77%–79%，维基不是真值。
- 标题符前必须有分段符，册尾要有分段符，否则 V2 校验不过。
- 标签跨行断裂；`char_offset` 是锚字 0 基序号；段间要重叠。
- 正文并入的下一条标题要单独成段。
- 多个会话同改一册容易冲突：从 origin/main 新分支重做脚本，推后立即合；写提交信息别用带 `%` 的 printf，用 `git commit -F`。
- book-index 克隆大，先留磁盘。
- 看图一路不用（用户 12-13 定）。

## 脚本入口

| 要做什么 | 用什么 |
|---|---|
| 出段、机检、修复、转 punct | `tools/dianjiao/build_segments_v2.py`、`check_out.py`、`repair.py`、`to_punct.py` |
| 分歧自动判（殿本与维基，只判不改） | `punct_autojudge.py` |
| 提示词与册脚本 | `templates/3b3c/prompt_3b_v1.md`、`mk3b.sh` |
| 入库检查与升版 | book-text 仓 `local_check.py`、`punct_redo.py`、`bump_original.py`、`build_texts_index.py` |
| 金标集抽样记录 | `guji text punct sample／record／check` |

## 经验页

[3b3c 可复用流程](../../knowledge/3-文意与知识/3b3c-标点专名对位-可复用流程.md)、[后汉书实测与省钱做法](../../knowledge/3-文意与知识/3b标点专名一遍-后汉书实测与省钱做法.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)标点节、[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)（汉书一遍同出的费用与偏差率）、[参校本标点对比做法](../../knowledge/4-反馈迭代/特殊情况/参校通道的风险与标点对比.md)。
