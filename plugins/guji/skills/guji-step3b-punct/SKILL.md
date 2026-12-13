---
name: guji-step3b-punct
description: 第三步 3b 标点的做法：出段、模型直标、字流校验与修复、转 punct 线、local_check、小注引文引号、改字后局部重标、抽样验收。用户说"标点""断句""punct 线""书名号引号""小注引号""local_check""check_out""to_punct""标点验收""标点抽样"时用。判字用 guji-step3a-judge，专名用 guji-step3c-entity。
---

# 3b 标点

只写顺序、判断和入口。总图见 [第三步主流程](../../knowledge/3-文意与知识/主流程.md)；步骤细节见 manager wiki `文意与知识/标点与专名-步骤.md`。**3b 不改字**，写 book-text 的 punct 线，点号记 `(anchor, mark, pos)`。

## 顺序

1. **入口检查**：已出 v0.1、册配置冻结、页序正确（页序乱的册先出读序表，按读序拼正文，缺页接缝处硬断句）。
2. **出段**：`tools/dianjiao/build_segments_v2.py` 按自然段切小段（约 1500 字／段，大段容易空输出或超时）；标点与专名可同遍出（一遍同出时每批 9 段左右）。
3. **模型直标**：子会话直接逐字写出标好的段，提示里写明「不要写生成脚本」；漏段用缺段清单补派，不重派整批。
4. **校验与修复**：`check_out.py` 核「汉字未改」（约三成的段有单字偏差）→ `repair.py` 修字流 → `to_punct.py` 转 punct 线。
5. **小注引文引号**（用户 12-04 定）：小注里称引他人的话一律加「」，引中引用用『』；引文以逗号结尾时逗号放引号外，以。？！结尾时标点放引号内。
6. **入库检查**：`local_check.py`（含 strict、collated）全绿；另自检：引号书名号成对、相邻点号无异常、同一 `(anchor, mark, pos)` 无重复、`《》` 内不加「·」；手写的 `stats.points／commas／periods` 同步。
7. **验收抽样**：按段随机抽 200 处（句读、引号、书名号、小注都抽到），逐处记可接受／不可接受，报错率与 Wilson 95% 上界，**上界 ≤5% 才入库**；种子、清单、结果写进顶层 `review`。维基带标点本只作参照，不是真值。

## 坑

- 模型典型错：逗号错位一格、引文闭合位置不对、列举句少断、句末缺 `。／？`。
- 标题符前必须有分段符；册末最后一个标题符后也要分段符；标题头被排到上一段末尾的入库前要修。
- 模型爱写「·」（《易·下》）会让格序溢出；标签跨行断裂；`index.json` 的 headings 要用 `build_texts_index` 重算。
- **改字后局部重标**：单字替换只修锚点（`punct_redo.py` plan/apply），增删字、整句改要重标；改点号后同步 stats。
- 多个会话同改一册容易冲突：从 origin/main 新分支重做脚本，推后立即合。

## 脚本与命令

`tools/dianjiao/`：`build_segments_v2.py`、`check_out.py`、`repair.py`、`to_punct.py`、`punct_autojudge.py`（殿本与维基分歧自动判，只判不改）；book-text 仓的 `local_check.py`、`punct_redo.py`、`bump_original.py`（标点线改动大多只升 patch）。**3b 目前没有 `guji text` 命令入口。**

## 经验页

[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)标点节、[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)（汉书一遍同出的费用与偏差率）、[参校本标点对比做法](../../knowledge/4-反馈迭代/特殊情况/参校本标点对比-做法.md)。

## 要问用户

标点体例变更；验收线未过要不要放宽。其余流程内的事直接做。
