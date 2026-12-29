# 一个形近字组从收数据到开放行：速通流程（12-07 定稿）

> 现行统一流程见 [guji-near-group-flow](../../guji-near-group-flow/SKILL.md)（12-29）：标注改用整行选字页、门槛按对按模型定。本页的簇页、`family_flow` 做法与它冲突处以统一流程为准。

目标：下一个字组按一套脚本、半天内走完，用户只点 1–2 批簇页（每批 ≤15 分钟）。
来源：12-07 三组实跑——全唐文 嗚鳴（试通）、全唐文 候侯俟／刺剌（放行 1,117 格）、史記 陰隂／關闗（取消暂归一），加上 12-06 跨书摸排、汉书借刻例看图、己已巳验证。
原理与每段细节见 [cluster-label-train.md](cluster-label-train.md)；本页只给**顺序、命令、门槛、耗时、谁拍板**。

## 总览

| # | 段 | 主要命令 | 耗时（4 核云端） | 过关条件 |
|---|---|---|---|---|
| 0 | 环境 | `gsecrets export`；`guji db pull`；`guji model fetch`（**不带 -w**）；取包 | 20 分钟 | 模型、语料、`config/groups/` 都在 |
| 1 | 找字组（检测） | `pending_near_scan.py`（网站／`--cells`／`--pack`） | 5 分钟 | 字对 ≥20 格或 ≥2 本书才值得做 |
| 2 | 分类（三问） | 查登记表、`carve_pairs/<书>.tsv`、`wenyi.json` | 10 分钟 | 刻形能分 → 往下；混用 → 3a 文意，不走本流程 |
| 3 | 收数据 | `family_flow.py gold → scan → crops → outsiders` | 30 分钟 | 每字 ≥几十格、跨 ≥10 册 |
| 4 | 聚类出页 | `family_flow.py cluster --first 15` → `review-pages build pair_whitelist` | 5 分钟 | ≤30 簇、每簇 12 格、≤15 分钟点完 |
| 5 | 用户点簇 | （用户）；读回 `review_pair` | 用户 ≤15 分钟 | 点几页就够，不用点完 |
| 6 | 收标签、补轮 | `ingest --none-as-other`；少数字不够再 `cluster --round 2 --no-pre` | 5 分钟 | 每字几十个不同册的样本 |
| 7 | 训练验收 | `train`、`splitval.py val`（或 `k30`） | 秒级 | 验证集 p≥0.98 给字 0 错 |
| 8 | 登记 | cv `shape_pairs.json` 小 PR；`clf`；`guji family register` | 30 分钟 | 不退档 |
| 9 | 实验（decide-bench） | 书层**原样配置**，带／不带新 pair_clf 各一次 | 小册 30 分钟；大书交 CV4 | 无新增放错 |
| 10 | 推库、开开关 | 备份→`db push`→读回；暂归一的删 codepoints 映射 | 10 分钟 | 读回 0 改动 |
| 11 | 作用在现有格 | `apply_scan.py` → 异义对再过 3a 三路盲判 → 放行闸写 AI confirm | 1–2 小时 | 抽 30 格看原图 0 错 |

## 0 环境（云端新会话）

- add_repo：open-guji-cv、guji-manager、guji-agent、ai-team、密钥仓；`/opt/guji-venv` 里 cv、manager 已装（Default 环境没有时：`uv venv /home/user/venv && uv pip install -p /home/user/venv/bin/python -e <cv 克隆> -e <manager 克隆>`，约几秒），**seed 版 manager 可能旧**，缺命令时 `PYTHONPATH=<guji-manager 克隆>`。
- 环境变量：`GUJI_DATA_HOME`、`GUJI_ACTOR`、`GUJI_CV_ROOT=<open-guji-cv>`；`family_flow` 加 `--cv`，否则找不到 sim 模型。
- 包：`guji pipeline products pack fetch <册> -w . --steps glyph_match,char_decide,cell_shrink`（老包里定字步叫 `seed_admit`；全唐文 120 册只留这三步约 7GB、10 分钟；整包每册约 183MB）。
- 模型：`guji model fetch`（不带 `-w`）；拉不到时把 cv 仓 `models/*` 软链进 seed 目录。sim 模型按书：全唐文 `glyph_sim_qtw_v2`（书层实际 `fuse:mean`），史記／文渊阁 `glyph_sim_wyg`。
- 缺件清单：manager #2107 起 `round-check` 起跑前一次列全；`config/groups/pair_clf.json` 要 `db pull --only` 单拉。

## 1 找字组（检测）

- 网站待审：`pending_near_scan.py`（公开接口，不要令牌）→ `by_pair.tsv`，R1/R2/RW 已登记、U1–U3 未登记、F 假形近（切分、缺例、参校异文，回 2b/2c/4d，不是字组问题）。
- 上站前：`--pack <册包目录>`（直接读 char_decide／align_ref／glyph_match，另出 `pack_cells.tsv`）或 `--cells <round-check pending_cells>`，`--min-cells 5`。
- **含人裁的待审**也要算（用户 12-06）：中心库 `pending_items` 全状态＋人裁事件按册＋u 对，人点过的都是自动没放的。
- 值不值得做：同一对 ≥20 格或 ≥2 本书（前移登记门槛）。头部字对多已被码位结局和组表消耗，剩长尾按书批量做。

## 2 分类（三问，详见 SKILL.md）

1. 同义还是不同义；2. 刻形分不分得开；3. 有无可信参照。
- 刻形能分（隷隸、陰隂、關闗、候侯、刺剌、嗚鳴）→ 本流程。
- 图上分不开（己已巳、日曰）→ 3a 文意，**不训分类器**：12-07 借刻例校准 己/已 任何阈值都有错；LLM 盲看 30 格只 11 一致。
- 同义拆不开 → 码位结局（照录／真归一／暂归一），用户拍板。
- 新书零刻例 → 借**同版式**人裁刻例看图（`templates/near-groups/borrow_vis.py`，史記＋wyg 互借留出 0 错；借殿本等异版式错四成）。
- 查 `carve_pairs/<书>.tsv`：在里面的对，放行规则第 3 节「刻形字对不放行」→ 必须分类器（看图）＋文意三路盲判都一致才放，**分类器单路不放**。

## 3 收数据

spec 抄 `templates/shape-family/li.example.yaml`，速通要加：
```yaml
pre: 侯            # 预选主字（金标少时类心会指错，不用最近类心）
minor: [候, 俟]    # 少数字，首批优先出含它们的簇
p_min: 0.98
min_train: 30
outsiders: [...]   # 组外陪衬要含池里常混进来的字：ci 组漏了 勅 賴 㓨，分类器就把勅硬判成剌
sim_model_path: models/glyph_sim_wyg/model.pt   # 史記；全唐文用 qtw_v2
```
`gold`（只收 level=human）→ `scan`（`cand_score` 要设，0.9 以下多是别字）→ `crops`（4 千格约 20 分钟，两组可并行；先清失效 symlink）→ `outsiders`。

## 4–6 聚类定名（用户点簇＝本人人裁）

- `cluster`：k≈n/40（`CL_SIZE`），每簇 12 格（8 近类心＋4 离群）；`--first 15` 首批 3 页×5 簇，少数字簇和最大簇优先。
- 出页：`guji review-pages build pair_whitelist --items items.json --book <书> --out page.html --per-page 5`，`publish_files` 后 `declare_capabilities {db:{},user:{}}`；页里图多，只组织内开。
- 读回：`db_list` 集合 `review_pair`，文档 id `i_<类>`，字段 `pick`；**只取点过的簇**（预选＝主字，用户没改的簇点「页OK」才算看过；没有文档的簇不是标注）。
- `ingest --picks picks.json --none-as-other`：「都不是本族字」并进他类（只训练，不写事件）；「混杂」进 remix 下一轮重聚。
- 第 1 轮点 OK 只会确认多数字。少数字不够 → `cluster --round 2 --no-pre`（只聚未标格、不预选，页头写产物现判分布）→ `ingest --map cl_mapr2.json --append`。
- **样本口径**（用户 12-07）：每个字几十个「不同分布」（跨册、跨簇）的样本就够，不追全量；剌 这类池里稀缺的字单列或当弃权类。

## 7 训练验收（不再另出抽查图）

- `family_flow.py train`（按册 5 折，出 audit.tsv）。
- `splitval.py val`：每字最远点 30 格（每册 ≤2）作验证集，p≥0.98 给字 0 错＝验收通过（用户 12-07：标注者本人点的簇不再另抽 30 格看图）。
- `splitval.py k30`：每类 30 格训练、其余全测，看各门槛给字量（候侯俟 1,028 格、刺剌 1,083 格给字 0 错）。
- 验证集判反的低把握格，多是整簇定名时混进的错标：暂不进金标、先弃权，有人单格看再说。
- 局限要写进报告：同簇字形近，成绩偏乐观；少数字测试量小。

## 8 登记

- 组表缺字对 → cv `config/near_groups/shape_pairs.json` 小 PR（投 dev，CI 绿自合）；`v2.json` 是生成物不直接改。
- `family_flow.py clf`（`--prev` 比档位）→ `guji family register <书> <族> [--with-family]`：**任一对退档就拒绝**。
- 推库前先**备份现行 `pair_clf.json`**：中心库不能按版本取回旧内容（12-07 候侯推后再撤，旧版取不回）。

## 9 实验：decide-bench（推库之前做）

- **顺序**：bench 放错 0 → 再推库。12-07 候侯先推后 bench，hou/ci 组 cv 里 `action=admit`，推进 pair_clf 后下次出包就会放字，只能先撤 4 个新对。
- **用书层原样配置**：先读 `book_defaults.yaml`／书 yaml 有没有 `glyph_match.stages.pair`、`char_decide.pair_form`（旧键 `seed_admit`）、`sim_model`（全唐文其实早已接 pair_clf，`fuse:mean`）。CV4 一度用 `--params` 覆盖成精简配置跑 A/B，「无新增放错」只对精简配置成立，要按书层原样补跑。
- 跑法：史記等小书 `dyn.py` 挑 1–3 册，带与不带新 pair_clf 逐格对比（史記 01–03 共 7,644 格零差异）；全唐文 `guji bench run decide --book <书> --arg set=qtw-new` 在 4 核云端跑不动（单册 18 分钟、分片中止），交 CV4 大机器。
- 判据：放错只看「新增」；旧错（与本组无关）照报不挡。

## 10 推库与开开关

- `guji db pull` → 拷入 `config/groups/` → `guji db push --dry-run`（只增不删）→ push → 再 dry-run 读回 0 改动。`db push` 会被权限检查拦，在决定卡上让用户点一次。
- 暂归一的字组（codepoints `X: Y`）：bench 过后删映射、推 `config/codepoints.yaml`、读回；book-text 里按刻形改字属「改已出版文本」，先出受影响格数。
- 改书配置开关（加 `stages.pair`、`final:true` 等）：v0.1 已出的书不重跑，改了只影响以后新跑的包，收益要先算；一般走第 11 段直接作用在现有格上。

## 11 作用在现有格（放行）

1. `apply_scan.py <spec> --work <dir>` → `apply_scan.tsv`：未放行／与现判不同／现判组外／同。
2. 「现判组外」（勅 賴 剝…）剔除，补 outsiders 重训；「与现判不同」会改已出版文字，先看图（12-07 31 格看图全是现判对），不自动改。
3. 「未放行」的异义对交 3a 文意（12-07 实跑时是两路；**现行是三路全同且都高把握**，见[总览](../../../knowledge/形近字组/总览.md)第五节）：与分类器同字、各路一致的按放行闸写 confirm（`level=ai`、带 u、ai_notes 写清各路证据），不一致留网站待审。全唐文 1,558 格 → 放 1,078＋俟 39。
4. 写后抽 30 格（≥1 倍原图）0 错，有错按批 `ruling_void --kind confirm --batch <批>` 撤回。
5. 人名地名格、整理本异文格不放；刻形字对若用户裁成另一字而不在 `ruling_override_groups` 白名单，`char_decide` 可能不认，重放后用 `guji text rulings-hits` 核命中。
6. 夹注半格：12-07 用户定门槛同正文（每波抽 30 格 0 错才维持）。

## 谁拍板（用户 12-07 定）

- **不用再问**：用户本人点的簇算人裁；验证集 0 错 → 登记 → bench 放错 0 → 推库 → 删暂归一映射 → 开放行，做完报结果。小事保守做，拿不准就留网站待审。
- **仍要问**：新增混用组、码位真归一／暂归一、放宽放行门槛、改已出版文本前报受影响格数、v1.0／冻结。
- 能自己跑的实验自己跑（用户 12-07「不要等 cv，尽量自己做」）；只有 4 核跑不动的 bench 才交 CV4。

## 常见坑

- 重新聚类后必须重新出页再发（`cluster_id` 不对 exit 3）。
- 首轮不预选时页面会预选空；首轮预选现判会让少数字找不到。
- 留出按册分，但同簇字形近，成绩偏乐观。
- 「全唐文没有 stages.pair」这类判断先读书层配置再说。
- `cd` 到没克隆的仓，后面的 git 会落在原目录；一律 `git -C <仓>`。
- D1 并行拉会 503，串行或退避；`pending_items` 是按版本追加的日志，统计读当前视图。
