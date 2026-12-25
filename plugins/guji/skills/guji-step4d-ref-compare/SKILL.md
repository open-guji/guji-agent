---
name: guji-step4d-ref-compare
description: 第四步 4d 参校本对照：用独立于管线的参校本做二遍逐字对比，出复核页点选，guji refvotes 落人裁事件；含参校通道（witness3、rare_ref、match_ref）的错放风险、异版参校本 ref_unsure_min_cov、参校缺字占位、参校本标点对比、维基文库抓取、网站参校复核卡、圈号 ○ 漏放行。收尾挑错字用四方对照 four_way.py。用户说"4d""挑错字""查漏""参校本对比""二遍对比""参校复核""refvotes""witness3""同源参校""维基文库""参校本标点""注内引号""圈号"时用。字形库自检用 guji-step4c-glyph-audit。
---

# 4d 参校本对照

**这页是手册**；依据与细节在[二遍对比与复核页](../../knowledge/4-反馈迭代/参校本二遍对比与复核页-收尾流程.md)、[参校通道的风险与标点对比](../../knowledge/4-反馈迭代/特殊情况/参校通道的风险与标点对比.md)、[4c 与 4d](../../knowledge/4-反馈迭代/特殊情况/4c字形库自检与4d参校对照.md)。脚本与页模板在 `templates/ref-compare/`（含 `punct/`）。

放行字用过参校本通道（`witness3`、`rare_ref`、`match_ref`、`coord_fallback`）的书，必须拿**独立于管线的另一个版本**再对一遍。同源参校本（如史記的三个 witness3 证人其实是同一份殆知阁语料）「一致」不是证据（史記 104 格里 57 格书文错，其中 47 格纯机器放行）。

## 入口检查

- **谁、何时**：各书线自己做，GM4 只验收，不代跑；v0.1 之后迭代到待审清零，各书收尾阶段、冲 1.0 之前；4c 已过。
- 有一份**独立参校本**（管线用的不算；史記用维基三家註，殆知阁不算）。
- 先看库首位：错放格里库首位多半是对的，**错在放行规则信参校本胜过库**，不是库错。

- 核各份参照本的来源：同源的只算一票。跑 `four_way.py` 看「参照本相同率」，接近 1 就是同源。

## 先跑四方对照

`templates/ref-compare/four_way.py` 把书文、管线参照本、独立参照本、字形库首位逐格放在一起，出三份清单：**疑错**（首位＝独立参照本≠书文，全部看）、**列末少笔**（全部看）、**两边同错**（只交文意）。换包或大批改字之后重跑。条件、实测收益、核字次序和看不见的错怎么补查，见[四方对照](../../knowledge/4-反馈迭代/参校本二遍对比与复核页-收尾流程.md)。

## 一轮的顺序

1. **第一遍**：书文对管线用的参校本整本对位，差异按异体、己已巳日曰、占位符、增删、其他分类，只有「其他」要看图。同源只能找出 OCR 与参校本不同处。
2. **第二遍**：拿**另一个版本**再对一次。对位用 8 字唯一锚＋最长递增链＋difflib 填缝；覆盖率比同源低（史記 73% 对 97%），小注次序不同的区段对不上是正常的。
3. **去噪**：去掉单字替换里的同字异体（cv 变体表、简繁折叠）、避讳、整片的版本习惯，剩孤立差异（前后各 2 字吻合、字对出现 ≤3 次）。可用 `templates/ref-compare/varfilter.py`。
4. **筛**：按格框裁图，PP-OCR 给「书文字」「参校字」打分，保留图上更像参校字的（差>0.15）；**分数只当筛子，不当结论**（`score.py`）。
5. **出复核页**（`mkpage.py`＋`tpl.html`，也可用 `templates/review-page-ctx/`）：按字对分簇，每格带上下各一字的列图，红框是字框外扩 4px；选项「书文／参校字／别的字／看不清」。出页前 `cut_recheck.py --ids` 逐格复核切分，交付说明写「已复核 N 格，钉 M 格」。点选走 Book 队列。
6. **落事件**：
   ```
   guji refvotes <读回目录> --items <page_items.json> --batch H-<人>-<MMDD>-ref2 --out <文件> --dry-run
   ```
   **先 `--dry-run` 报数**，再去掉 `--dry-run`。命令保证 level=human／by／channel=console 齐、payload 不写 source、skip＋retract 放回待审、换过图源的册 anchor 带 `source_rev`（否则中心库拒收）。看不清、别字走 skip＋retract 回待审。
7. **推库**：`guji db push --dry-run --only <文件>` 看 voids，推，`guji db status` 看 unpushed 为空；book-text 要等 `guji feedback collect` 落 dev，别拿 book-text 当已改。
8. **报**：几格复核、几格书文错、几格书文对、几格回待审、**推翻了几条旧人裁**。
9. **出口**：参校通道放行的格抽 **60 格书文错 ≤3**；**同源通道全复核**。

## 风险与判断

| 情况 | 做法 |
|---|---|
| `witness3` 同源 | 「三证人一致」等于参校本自己，不是独立证据；必须拿独立版本或图上证据复核 |
| 书文＝参校本 | 不要当成对 |
| 旧人裁（匿名票、旧批次、读者意见）也会错 | 复核页点选一律按用户本人人裁覆盖，**覆盖前先 dry-run 报数**（推翻旧人裁属流程内，有依据、留痕、做完报） |
| 页上数字 | 是看图结论，不是全书误差率；全书误差率要对「高风险通道全量」另做抽样（1.0 验收标准 G5） |
| **异版参校本**（现代排印，如北行日錄《攻媿集》） | unsure 档靠整理本放行错放可观（28 格里看图错 3 格）；册配置 `references[].accuracy` 照实标（`low`＋`accuracy_evidence`），只让文档清楚、拦不住错；真正能拦的是 cv `seed_admit.ref_unsure_min_cov`（缺省关；北行 0.98 拦住全部 3 错、误拦 4 格对的），**只给参校本异版且准确度低的书开**，开前按书抽 30 格看图量错率；全局开会把同版整理本书一到两成放行打回待审 |
| 查法 | `char_decide` 产物里 `admit=true`、`channel` 属 `match_ref／ref_lib／rare_ref／match_replace`、`evidence.verdict=="unsure"`、`evidence.cov<0.98` |
| **参校缺字占位**（Kanripo □） | 只认一个判据，□ 不当参校字，**不能作第二独立证据**；此前被误放行或误标的格要 relabel／局部重跑，各书线自己做。规则变动当次：从「机器自放行」新增格按册分层抽 ≥100 格只看图不看机器分，**错放率 >5% 就撤回该批（`release_withdraw`）**并报 CV0／书线 |
| 圈号 ○ 漏放行 | 框架缺省已开 `symbol_ref_blank=○`、`symbol_ref_blank_from=口囗□日四`（cv #2782，设空串才关）；已出产物的册要靠重跑或按符号写人裁事件（用户同意圈号可按符号批量定人裁）。查某格为何没自动放行，先看**产物是不是早于规则**，再看参数，别先怀疑切分；`symbol_shape` 要先开 5-b 符号字表（[圈号符号放行](../../knowledge/4-反馈迭代/特殊情况/圈号符号放行-symbol_shape要先开5-b符号字表.md)） |

## 参校本标点对比（有带标点的独立参校本时）

与字对比同一套对位，多比一层点号；维基是现代点校，**只当参考不是真值**。脚本 `templates/ref-compare/punct/`（路径写死处先改）：

1. `fetch.sh` 抓维基整卷原文（`index.php?title=…&action=raw`），**必须带自报家门的 User-Agent**（不带或走 API 会 429），每卷隔 3 秒。
2. `wikiparse.py` 展开模板（`{{專|…}}{{書|…}}` 取内文，`{{green|…}}{{deepPink|…}}` 是注文，`{{CBox}}{{gap}}` 删，`{{刪|x}}` 当有、`{{增|x}}` 丢，`<ref>` 删）。
3. `align.py` 全书连成一条对位（覆盖率约 81%）；`cmp.py` 只比「前后两字都对上且连续」的边界，点号拆成句内外点号与引号两串分别比。
4. 分类、挑能自动改的、其余出清单。**自动改只有一类**：本书连续 ≥16 字无任何点号、维基此处有逗号／句号，补维基的点号（`fix_comma.py`／`apply_add.py`）；疑问／感叹互换、并举顿号、引号不闭合留清单。
5. 写回用 `lib.dump_punct`（与 punct.json 逐字节一致），再 `bump_original.py <default 目录> --line punct --level patch`、`local_check.py --dev`、推 dev；多会话同改一册时 rebase 冲突在 punct.json 上，取上游再按 u 重放自己的补点。
6. **注内引号规矩（用户 12-04 定）**：小注里称引别人的话（某某曰、某某云后的引文、引书引诗）一律加「」，引中引用『』；引文以逗号结尾，逗号放引号外，以。？！结尾放引号内（点校规范第 7 项，manager #1814）；新落字、人裁字进注时用 `local_check` 查。注内引号是体例差，不自动改，体例差由用户定。

## 网站参校复核卡（12-07 上线）

- 页面 `/proofing/ref-review/<书>/<册>`，读 COS `proof/<书>/ref_review/<册>.json`；条目字段 `a、u、book_c、ref_c、ref、set、ctx_book、ctx_ref` 必有（缺任一拒收，补不上就留待审，不手填）。
- 发布：json 提交到 kaiyuanguji-web 的 `ops/proof-static/<书>/ref_review/<册>.json`（不带 `proof/` 层，工作流自动加），再手动触发 `proof-static-upload`（target=production），或请 Web 代发；发布后读回条数。`book_c` 为「□」的条目卡上要加注。
- 用户点选后 `guji refvotes --from-inbox` 落事件：kind=ref_review、键 `rf:<书>:<册>:<u>:<voter>`；匿名票只记不落；choice=unclear 退回待审。

## 要问用户

复核页让用户点走 Book 队列；推翻旧人裁属流程内（有依据、留痕、做完报）；注内引号体例这类体例差由用户定；给某本书开 `ref_unsure_min_cov` 前先量错率再报。

## 脚本与页入口

`templates/ref-compare/`（`four_way.py`、`cmp2.py`、`mkpage.py`、`score.py`、`strips.py`、`varfilter.py`、`votes_to_events.py`、`punct/`）、`guji refvotes`、网站复核卡。

## 经验页

[二遍对比与复核页](../../knowledge/4-反馈迭代/参校本二遍对比与复核页-收尾流程.md)、[参校通道的风险与标点对比](../../knowledge/4-反馈迭代/特殊情况/参校通道的风险与标点对比.md)、[4c 与 4d](../../knowledge/4-反馈迭代/特殊情况/4c字形库自检与4d参校对照.md)。
