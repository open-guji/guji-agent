# 2a 一轮的命令表与交单细节

[../SKILL.md](../SKILL.md) 的长命令表。参数以 `guji pipeline job -h` 等为准；依据见 [实战经验-2a](../../../knowledge/2-自动化流程/特殊情况/实战经验-2a-跑批与标main.md)、[常见坑](../../../knowledge/2-自动化流程/特殊情况/常见坑.md) 2a 节。

## 一、交单前（precheck）

```bash
guji db pull                    # 先看 dry-run：出现 glyph_exported:true 或成批 delete 就停
guji uid check-vol              # 册名并存（02 与 2）手查
guji pipeline job precheck --book-id <书id> --books <册段> --cv <tag> --code <k> --glyph-pin <g> [--corpus <c>]
```

- 逐册列生效的 `cv_version`／`code`／`glyph_pin`／`corpus`／`model` 及来自哪一层（`*`＝册 yaml 自己钉的，会压过基础配置）。全批不一致、与本轮要钉的不同、书仓 `code/` 没有 `k<N>`、册名并存（数值相同又互无 `aliases`）都退出 1，不许交单；是同一册就在现名册 yaml 写 `aliases`。
- manager ≥0.8.10 起 `submit`／`submit-round` 自动核三件事（不过就拒交）：语料钉子账解出的底库对目标 cv 的 sha（CorpusDrift）、配置里 `models/…` 在目标 cv 仓或模型登记表、用目标 cv 构造各步参数不报错。交单机要有 cv 仓 git 检出；`--no-precheck` 别用。
- 组配置升级：看组版本说明里的最低 cv 与语料底库号（没写先问 CV3，别猜）；只用满足要求的**正式 tag**；`guji db pull --force` 后 `guji corpus pin --vol NN --global-ver <底库号>`（三层版本等于最新总号时直接把册 yaml 的 `corpus:` 改成该总号并 `db push`）；先 1 册试跑，交后 10 分钟内看第一批 prep（`guji pipeline job show`），同因失败立刻撤整批。
- 册配置要改中心库数据目录里的，不是工作区 `config/`；册 yaml 用文本追加，改完核对 `params_hash`；新开关看 manifest 的 `param_parts`；包名用 `pack list` 查实名（重试的包带 `-a2`）；换语料、换借库各自单独一轮，轮中不推库。
- 缓存：升 cv、换 k 要清 `cache/<册>/{column_image,column_raw,char_patch}`；缓存字块出的图只当参考。
- `GUJI_AUTO_ONLINE_LISTS=0`，`guji land` 收尾交给 GM4（发站全站统一发）。

## 二、交单

```bash
guji pipeline job submit-round --book-id <书ID> --vols <册> --cv <tag> --why "<要回答什么>" \
    [--pin X.Y.Z] [--ledger <tsv>] [--ws-repo <书仓>]        # 缺省干跑，--go 才真交
guji pipeline job submit <spec.json> [--dry-run]              # 单册；spec 放书仓 jobs/rN/<册>.json
guji pipeline job show <号>
guji pipeline job ls --book-id <书ID>
```

- `--book-id` 一律显式给，缺省不再指殿本；`--pin` 钉死执行机 manager 版本（评测、重标要可复现时用）；`--ledger` 记「册、种类、单号、时间」。
- spec 的 `why` 写全 cv／k／g 版本、中心库 rev 下限、base 包、起跑步骤、出包后要核什么；base 写带 job 号的包标签，防基线漂移。
- `--finish` 缺省带上（`--no-finish` 关；局部页的包不带）。大册某步被 -9 杀：分段交单，p1–100 先出包（缺铺底加 `--no-base-check`），第二段 `--base <第一段包> --after`，仍被杀报 CV。
- 执行机失联（日志「worker 失联，次数用完」）与产物无关，用同一份 spec 重交。
- 查失败单：`attempt.log_tail` 只留末尾 8000 字，真因常在中间，读全再下结论。

## 三、收轮检查与标 main

```bash
guji pipeline job submit … --kind roundcheck      # 或本机 guji pipeline round-check
guji pipeline seg gate <候选目录> --base <main 目录> --ledger <台账> --book <书>
guji pipeline products pack list                  # ★ 在新包上
guji pipeline products pack promote … --label <标签>
```

- 标 main 条件：改错 ≤ 改对；没有新「原对现错」；清格无伤字（抽固定种子 30 格看）。与 main 逐格一致的册不重标（对位等中间产物变了则十册都标，版本统一）。
- 比对口径以图为准：逐格对 main 分改字／新放行／新退回，另看格数、人裁有无丢、绑定丢失数。
- 格号变了：走 4a 换包（`guji feedback swap …`），不要直接标 main。

## 四、bench 与 A/B

```bash
guji bench list / fetch
guji bench run <bench> --book <书> [--publish]
guji bench ab                 # A 现行、B 加参数，出翻转清单
guji bench guard [--job]      # 发版护栏总表；--job 按 bench×书拆单并行，再 --collect <清单> --wait
guji bench show
guji bench rebaseline         # 按册表交单、写完整 sha 与 manager-min；promote 前停给用户
```

- bench 交单：`--dataset-ref` 完整 40 位 sha（先 `git rev-parse`），缩写交单被拒；跑完先核 `skipped_pages=0` 与分母变化；金标变与 cv 变要有对照臂；计分口径变了基线等含该改动的正式版再重标；升基线前 `promote --dry-run`。
- A/B 两臂各用独立 `GUJI_PRODUCTS_DIR`，各自 `--force --from <被测步>`，核两臂产物 params 确实只差被测键；要含 torch、要真实册配置（云端无中心库册 yaml 时开关前后逐位相同）。
- 判据至少在三套不同版式的书上量过才谈缺省。

## 五、2d 出口判停、导暂存与 3d 出 v0.1（原 2e 迁至 3d）

```bash
# 2d 出口：只判停 + 导本地暂存（不写 book-text、不发待审上网）
guji text launch prepare <册> -w <工作区> --label <2d★main 包> --gate-only
guji text stage-export <册> -w <工作区> --label <2d★main 包>

# 3a（含只重跑 char_decide 升后 3a ★main）+ 3b 标点 + 3c 专名完成后 → 3d 出 v0.1：
guji text launch prepare <册> -w <工作区> --label <后3a★main 包> --book-text <检出> --title <章题> \
    --staging <工作区>/reports/<册>/_staging [--skip-punct-entity] [--promote "<理由>"]
guji feedback land <册> -w <工作区> --text-id <书ID> [--apply]
guji feedback live-check <书ID> --vol <册>
guji pipeline close-check <册> --tier rough --pages <全部页>
```

非 vol 编号的册名（如 bxgb）：`launch prepare`／`出v01.py` 要显式 `--chapter`，`guji land` 要显式 `--text-id`。`decide_gate`（定字出口只检测闸）：粗校档只报数不挡 v0.1，终校档 fail 判未过；补跑先 `guji pipeline status` 确认 `char_decide` 新鲜，再 `--from char_decide`；3d 出过 v0.1 的册默认不再整册重跑。

## 六、自动重算

钉子／裁定落库后想让机器自动补跑受影响的页：见 [自动重算（A／B／C 级）](../../../knowledge/2-自动化流程/自动重算（A-B-C级）.md)（缺省不开，B 级照抄现行 main 配方）。
