---
name: guji-near-group-pending-audit
description: 分析任意一本书的待审格形近字分布、定义/配置漂移、按图模型门槛曲线与标注缺口，判断哪些组该调门槛、哪些该补标重训、哪些只是多字组串扰或旧人裁回滚，并产出「整行选字」P1 候标清单。用户说"分析待审形近字""检查某书形近字""哪些形近字要重训""哪些要补标注""门槛曲线怎么调""为什么某组错这么多"时用。通用训练与上线流程见 guji-near-group-flow。
---

# 待审格形近字专项诊断（通用流程）

本 skill 把全唐文实操中沉淀的分析方法、脚本和避坑规矩一般化，适用于任意工作区 `<ws>`。它回答三个核心问题：
1. **哪些形近字对只需重算门槛就能止损**（不用补标）？
2. **哪些是真错、脏标签或模型缺失**，必须补标/清洗/重训，或者改走文意？
3. **哪些高报错其实是统计假象**（多字组串扰）或 **D1 旧人裁回滚**（只改 `book-text` PR 会反复被 `收单` / `land-web` 覆盖回去）？

训练、验证、发布和监测的完整上游闭环见 [guji-near-group-flow](../guji-near-group-flow/SKILL.md)；压审排桶见 [guji-step4a-compress](../guji-step4a-compress/SKILL.md)；判定细表与常见误判见 [references/thresholds_and_triage.md](references/thresholds_and_triage.md)。

## 适用范围与前置数据

准备以下输入（缺哪项脚本会跳过对应章节并注明，不崩溃）：

| 输入 | 来源 | 用途 |
|---|---|---|
| 待审卡 JSON（必需） | 现网 `/api/pending-index?book=<ws>` + 逐册 `/api/pending?book=<ws>&vol=<册>`，或离线导出 JSON 列表 | 统计 `open` 格的 `pending_reason`、`recheck_origin`、`cands` 字对 |
| `book-text` 目录（推荐） | `open-guji/book-text` `Book/.../<ws>/default/*.char.json` | 按永久号 `u` 关联现字与 `±10` 字上下文（避免格号漂移对错） |
| `near_steps.json`（推荐） | `open-guji-core/guji-scada` `guji_scada/near_steps.json` | 读该书四步统计、`admit_wi`/`admit_wo`、`models` 逐模型错数、11 档门槛曲线与 `conf` 混淆对 |
| `pair_clf.json`（推荐） | 本书或系列组的 `config/groups/pair_clf.json` | 核对 `version`、`sim_model`、`context`、`tier`、每形样本数 `n`、现行 `p_min` 与 `th_config` |
| `wenyi.json`（推荐） | `open-guji/open-guji-cv` `config/near_groups/wenyi.json` | 核对全局 `global mixed` 混用组是否漏进本书 `pair_clf.context` 或误留在 `pairs` 里 |
| `pair_attribution.yaml`（可选） | 本书 `config/groups/pair_attribution.yaml` | 核对 `merge` / `context` / `shape` 归属与 `stages.pair` 配置是否矛盾 |

## 一条命令跑出诊断报告与 P1 候标清单

本 skill 自带纯标准库脚本 [scripts/audit_pending_near_groups.py](scripts/audit_pending_near_groups.py)（不写死书号、不碰令牌）：

```bash
python3 plugins/guji/skills/guji-near-group-pending-audit/scripts/audit_pending_near_groups.py \
  --ws <书id> \
  --pending-json /path/to/live_cards.json \
  --book-text-dir /path/to/<ws>/default \
  --near-steps /path/to/near_steps.json \
  --pair-clf /path/to/pair_clf.json \
  --wenyi /path/to/wenyi.json \
  --out-dir /path/to/out_audit
```

也可直接加 `--fetch-live`（限速 2 并发 + 重试，从 `www.kaiyuanguji.com` 拉取实时待审卡）。

产出文件：
- `report.md`：按「定义/配置漂移 → 可调门槛止损 → 高分档退化/脏标重训 → 缺模型高待审 → 多字组串扰提示 → Top 候标簇」组织的诊断报告
- `audit.json`：完整结构化指标，供后续生成 `th_config.json` 草案或看板对比
- `p1_heterosemantic.tsv`：异义组 P1 候标清单（优先补标、按 `u` 对齐上下文）
- `p1_variant_user_click_only.tsv`：异体组 P1 候标清单（**只用用户整行点选，严禁用字形库人裁标签**）

## 六步诊断流程

### 1. 拉取现网待审卡并按 `u` 关联 `book-text`
- 用 `u`（而非纯格号 `a`）把待审卡关联到 `book-text dev`，提取现字 `bt_char` 与前后 `±10` 字上下文。
- 统计 `pending_reason`、`recheck`、`recheck_origin`（注意 `X04 recheck` 已废弃，不再作为原因码）。
- 提取候选前两字排序对（如 `刺/剌`、`裦/襃`），找出占待审大头的集中簇。

### 2. 核对定义、继承与册层配置一致性
- 对比 `wenyi.json` 的全部 `global mixed` 组 vs 本书 `pair_clf.json` 的 `context` 与 `pairs`：
  - 漏进 `context` 的混用对（如 `戍戌`、`汨汩`）补进 `context`；
  - 仍留在 `pairs` 里的混用对（如 `冑胄`）移出 `pairs`。
- 对比 `pair_attribution.yaml` 的 `merge`/`context`/`shape` 标注与 `stages.pair` / `hou_shape` 开关，找出归属矛盾。
- 按**册段**对比 `books/*.yaml` 的 `cv_version`、`stages.pair.final_pairs`、`ruling_carve_pairs` 与 `config/book_defaults.yaml`，避免新开试点册回落默认配置而与老册行为不一致。
- 检查 `pair_clf.json` 与 `family/*.json`、`calib.json`、`near_groups.json` 的更新时间和 `sim_model` 哈希（不同相似度模型绝不能混用权重）。

### 3. 解读 SCADA `near_steps.json`：**先排假象，再看真错**
- **铁律**：不要直接按 `pair_clf` 的原始 `wi` / `wo` 排重训优先级！
  - 多字组（如 `men` 27 字）里 `near_steps.py` 会用组内两字对 `pair_clf` 去评组内所有字，非本对成员会被记成 `wi`；
  - 组外字（如 `玉王` 碰到 `三/五`、`日目` 碰到 `曰/白/自`）会被记成 `wo`。
- **真错判断看三件事**（见 [references/thresholds_and_triage.md](references/thresholds_and_triage.md)）：
  1. 该组最终放行 `admit_wi` / `admit_wo` 是否 > 0（以及 `conf[admit]` 的具体字对）；
  2. 同组 `pair_clf` 与老 `flow_shape` / `pair_shape` 的对比（如 `未末` `flow_shape` 错 `189` 而 `pair_clf` `3,018/0` 满分，说明只需淘汰老模型）；
  3. 看 **11 档门槛曲线**：高分档准确率上升 → 属**门槛偏低**（收紧 `p_min`）；高分档持平或反降 → 属**标签脏/样本偏斜/特征不可分**（要清洗重标或改文意）。

### 4. 检查 D1 `text_decision`：防脏标入训、防旧人裁回滚
- 对 `admit_wi`/`admit_wo` 最高的前 5 组，反查 D1 `text_decision` 中 `value` 的主要来源批次（`SELECT level, batch, COUNT(*) ... GROUP BY 1,2`）：
  - 若大量错误集中在一个历史整簇点选批或早期人裁批（例如误把 `僧祇` 标成 `祗`、把 `刺史` 标成 `剌`），**先做文意复核清洗，绝不能直接把脏标喂回下一版 `pair_clf`**。
- 在准备任何 `book-text` 修正 PR 前，**必查** D1 `text_decision`（`ws=<ws>`, `book=<册号>`, `u=<u>`, `level='human'`）是否有冲突的旧人裁：
  - **有冲突旧人裁** → 单独列出请用户授权写新的 `level='human'` 覆盖裁定，否则 `收单 items` / `land-web` 会反复把文本回滚回去！
  - **无冲突旧人裁** → 可直接提 `book-text` PR + `level='ai'` 裁定。

### 5. 产出 `th_config.json` 草案与 P1 候标清单
- 按 `open-guji-cv` `doc/3-识字/形近字对给字门槛.md`（`open_guji_cv/groups/pair_thresholds.py` `PARAM_KEYS`）生成草案：
  - 曲线高分档显著变准的对 → 在草案 `pairs` 中建议收紧 `p_min`；
  - `tier=0` 无正/负例、极小样本（`min(n) < 8`）、曲线退化的对 → 草案建议 `"off": true`；
  - **切记**：修改缺省参数或降低异义对门槛必须问用户；所有新门槛必须经按册留出 + `decide-bench` 后再上线。
- 按 [guji-near-group-flow](../guji-near-group-flow/SKILL.md) §4 规矩拆出两份 P1 清单：
  - **异义对**（优先 `admit` 真错对、样本严重偏斜对、`NO_PAIR_CLF` 高 `open` 对）：`p1_heterosemantic.tsv`
  - **异体对**（**只用用户整行选字点选，禁用字形库人裁标签**）：`p1_variant_user_click_only.tsv`
- 单张选字页建议不超过 ~1,500 格，按待审量/错误影响从高到低排，衔接 `plugins/guji/scripts/near_pick/`（`collect.py` → `crop.py` → `embed.py` → `rows.py` → `cands.py` → `mkpage.py` → `readback.py` → `train.py`）。

### 6. 全书文意/正则补扫（可选，从数据找问题）
- 除待审格之外，对 `book-text` 全文扫高精度错对（如 `twin_sweep.py` 或书内已证实的典型误字，避开 `巖廊`、`尸利` 等古汉语正用词和已知合法木刻异体字），能额外拦截漏进正文但没出待审卡的错字。

## 红线与汇报清单

- 本分析流程全程**只读**：不自动改线上 `pair_clf.json`、不自动改 `books/*.yaml`、不未经授权写 `level='human'`、不把 `pair_clf` 自己放行的格收回当训练样本。
- 汇报必须给出：① 现网待审总量与涉及册段、② 定义/配置漂移项、③ 「调门槛即可」vs「需洗标重训/补标」vs「多字组假象」三张分桶表、④ 需用户拍板的项（混用组变更、降低异义门槛、旧 `human` 覆盖授权）。
