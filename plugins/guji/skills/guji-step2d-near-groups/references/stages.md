# 各阶段的设置项与处理方法（2026-12-06 现状）

一格形近字从登记到落进 book-text 要过的每一处，写「读什么设置、能做什么、谁改」。数字与开关以 cv、manager 现行文档为准，这里只做地图；有出入以链过去的页为准。

## 1. 登记（一次定，多步共读）

**真源口径（CV3 12-06，对 cv dev 0856b45 核过）**：形近字组表的真源是 cv 仓的**输入表**，`config/near_groups/v2.json` 是生成物，**不要直接改**。输入表有：`config/near_groups/` 下的 `registry.json`、`shape_pairs.json`（刻形字对，**新成员最干净的入口**，如 cv #2694）、`type_override.json`、`handling.json`、`wenyi.json`；`config/` 下的 `near_groups.json`、`near_groups_drop.tsv`、`confusable_font_degraded.json`、`confusable_human.json`；`config/ids/` 两张形近对表；`config/dicts/variants.pairkind.tsv`、`config/hanzi/core/edges.tsv`。改了任何一张都要重跑 `scripts/build_near_groups_v2.py`（`--check` 校验）。读口 `open_guji_cv/groups/near_registry.py`。类型到 v2 只分 `variant`／`near` 两类。新异义对、异体对，书线自己登记、跑测试、推 cv dev（步骤见[总览](../../../knowledge/形近字组/总览.md)第六节）；动看图方法、处理方式、注册组的，和 CV 线一起改；单格判定走网站待审。

| 文件 | 在哪 | 管什么 | 谁改 |
|---|---|---|---|
| `config/near_groups/registry.json` | cv 仓 | 格式 `flow_groups/1`：注册组的成员、类型（这里仍写 `variant`／`near_form`，到 v2 才统一为 `near`）、`veto_pairs`／`veto_pair_groups` 否决对 | CV4，改了同步 `registry.py` 的 `DATA_SHA` |
| `config/near_groups/handling.json` | cv 仓 | 只列约 25 组人定覆盖，其余按 `default_handling` 生成（组里有 flow 看图解法或 ADMIT_METHODS——cnn_small、rr/wu/hou/part/pair_shape、book_knn——就是 `admit`，否则 `evidence`）。每组处理方式：`methods`（允许的看图方法，`[]`＝不做字形区分）、`context`（收尾走不走文意）、`aspect`（宽高比一路）、`action`（`admit` 可放行／改字，`evidence` 只出证据）、`threshold` | CV4；`methods` 的方法实现归 CV3 |
| `config/near_groups/v2.json` | cv 仓（**生成物，只读**） | 上面两份加字体形近表、人裁表、IDS 形近表合成的登记表（组数见[字组与模型总表](../../../knowledge/形近字组/字组与模型总表.md)）；每对带 `dict.class`（same／veto／one／related／none）和 `scope` | `scripts/build_near_groups_v2.py` 生成，`python -m open_guji_cv.groups.catalog` 刷新总表与组卡 |
| `config/near_groups/shape_pairs.json` | cv 仓 | 刻形判法字对；新成员先加这里（要进 `guji family` 的族，成员两两须在登记表里） | CV3 |
| `config/near_groups.json`（剔除 `config/near_groups_drop.tsv`）、`config/near_groups/type_override.json` | cv 仓 | 字对来源表、类型覆盖 | CV3 |
| `config/near_groups/wenyi.json` | cv 仓 | 混用字组登记：`wenyi_kind`（mixed 只按文意、走混用附加规则；partial 先看图）、`layer`（global／series／book／vol，低层盖高层）、`human_page`、`uncertain`（human／llm_majority） | **新增混用组要用户拍板** |
| `config/codepoints.yaml` | 中心库 | 同义异体的码位结局（照录刻形、真归一、暂归一） | 逐对用户点头；定了还要建 `cp_*` 码位组 |
| `config/groups/pair_clf.json` | 中心库数据目录（书级） | 按对分类器：每对 tier（0 借／1 起步／2 可用／3 终判／context 归文意）、权重、`p_min`；`context` 人定归文意名单（己已 已巳 己巳 日曰 千干 天夭） | 重建见 cluster-label-train.md；退档拒绝登记 |
| `config/groups/pair_attribution.yaml` | 中心库 | 一对字归刻形／文意／暂归一的总表（`guji pipeline pair-attr show|check`） | 人定。`char_decide`（旧名 seed_admit）的 `pair_form`（缺省关；全唐文开着）读它（`groups/pair_attr.py`）：分类器给了字、这对又归刻形时改放那个字；**只有 `variant: true` 的对自动改字**，异字对只记证据 |
| `config/groups/<组>/` | cv 仓或数据目录 | 文意规则 `rules.yaml`、L2 提示词 `prompt.md`、IDS 模板 `ids_bank.json`、本书 HOG 模板 `ids/<组>.json`、U-Net | 各组卡写怎么生成；数据目录的优先于仓里 |

## 2. cv 管线里

**字形匹配 glyph_match（含 `pair` 阶段）**
- 书配置 `params.glyph_match.stages.pair: {model: config/groups/pair_clf.json, final: false}`。不写不跑；`final:false` 只写证据 `stage.pair.lean`；`final:true` 时档 3 的对可在此直接定字（`via=pair:<对>`）。**缺省口径（用户 12-08 定）**：每本书都开 `pair`（`final:false`，只出证据），不再问用户；`final:true`／组 `action: admit` 不问用户，但必须过闸：decide-bench 放错 0，首轮放行每波抽 30 格看原图 0 错。已冻结的册不在冻结期改。分类器文件进 `stages_sha`，换了第 5 步就过期，所以重建放在一轮开头。

**看图方法 glyph_near（cv 3b）**
- 只跑 `handling.methods` 允许的方法：`cnn_small`（官宫宮）、`rr_shape`（入人八）、`wu_shape`（嗚鳴）、`hou_shape`、`part_shape`（剌刺）、`pair_shape`（大太、王玉、還遺）、`book_knn`（门族、辶族）、`stroke_veto`（于千子干）、`flow_shape`、`pair_clf`、`group_disc`、`family_clf`（K 类＋他，隷组、寇𡨥；**只出证据、不放字**）。书级不许放宽 `methods`。放不放行归收尾（cv 4d，CV4）。

**定字收尾 `char_decide` 字组流程（旧名 seed_admit）**
- 三种模式：补放 `lift`、联合判 `joint`、复核 `review`。`action=admit` 的组看图结论过门槛可放；`evidence` 只出证据送审。`admit` 是现役行为，不用开任何开关；`handling_read` 只让 `evidence`、`context=false`、`aspect=false`、`methods` 限制这几种**收紧**生效，开它还必须同时开 `group_decision.enabled`。
- 常用书级开关（缺省都不开或空，开了进参数指纹）：

| 开关 | 做什么 | 例 |
|---|---|---|
| `group_flow_tolerate_extra` | 组入口允许的陪衬字（入口要求分差内候选都在组里，组外字会挡门） | 史記 `{ry: 田四囬臼}`；殿本 yr 陪衬加 子 |
| `group_flow_provisional`（缺省开）／`_skip` | 同义组拆不开时兜底放成最常见字形，证据 `decision: provisional` | 史記 sui 关掉 |
| `follow_ref` | 按字对白名单照录整理本形（核过的对） | 殿本 9 对 |
| `follow_ref_variants` | 整本书同义异体按参校本取字（只限高置信参校本） | 史記开，殿本不能开 |
| `group_flow_abstain_ref_ok` | 同义组全弃权且放行字＝整理本时不降审等 | 史記 [jys, zh]（仅同义异体，红线同上） |
| `follow_ref_seen`＋`_conflict` | 字形本来一样、只是码位不同的对按整理本字 | 殿本 七=𠤎 |
| `handling_read`（须同开 `group_decision.enabled`） | 让 handling 里的收紧项（evidence、context/aspect 关、methods 限制）生效 | 各书按需开 |
| `final_pairs`（cv #2610） | 人定可在 5a 直接放的对 | 隷组暂不放 |
| `family_clf: {path, group, sim}` | 挂字族 K 类分类器 | 全唐文 隷、寇𡨥 |

## 3. manager：待审原因（每格一个主原因）

| 码 | 原因 | 意思 | 去向 |
|---|---|---|---|
| Z01 | `group_abstain` | 字组没给出字 | llm |
| Z02 | `group_conflict` | 解法给了 ≥2 个不同字 | llm |
| Z03 | `group_demoted` | 复核推翻放行字 | llm |
| Z04 | `group_ref_dissent` | 给了一个字，参校本是另一个真字 | llm |
| Z07 | `group_unconfirmed` | 给了一个字，缺第二路 | llm |
| N01 | `near_form_guard` | 参校字与机器字是手工否决对，或库护栏 conflict／never_match | llm |
| H01 | `hard_pair` | 极难形近（己已巳、日曰等） | 3a 文意 |
| V01／V02 | `variant_pair`／`variant_form_open` | 组外异体对／写法待定 | 人审／算法 |

很多形近格并不落在这些码里：参校与库首位是形近对、但没进任何组的格落在 `ref_ocr_diff`、`ref_final_diff`、`ref_gap`、`garble_gate`。所以**从待审格找形近字对不能只按原因码筛**，要看格里争的是哪两个字（见 4a 页的脚本）。

## 4. 3a 文意（GM3）

- 放行口径只有一套四步（取答案→硬拦→按置信度数证据→记录），见 [3a 放行规则](../../../knowledge/3-文意与知识/3a放行规则-各档定义.md)；字组只是在这套流程里改几个词。
- 混用组（以 `wenyi.json` 为准）和 `context=true` 的组走规则→缓存→大模型，**只按文意，AI 不看图**（用户 12-12/13 定）；各路同字且都 high 就放，2:1、中低把握退待审（大批走三路盲判，门槛见[总览](../../../knowledge/形近字组/总览.md)第五节）；人名、号、地名、书名里的混用字留人审。
- 千干 12-12 特批进混用（A 档），不再「先 3b 看图」。
- 未末（partial）仍先用已有的字形判别、分不出回文意。
- AI 判的格要写 `kind=confirm`（level=ai、channel=llm、带 u）才离开网站待审。

## 5. 第四步（GM4）

- 网站点票 → `guji land-web` → 人裁事件 → book-text dev。用户在网站、审阅页上的点选算人裁（level=human），可当金标；混用组按文意点的票算人裁但不当字形金标。
- 已出 v0.1 的册不重跑：规则改了，靠事件改字（批裁），不整册重跑。
- 4c 字形库自检：库里标错的刻例会把一对字带偏，自检放在下一波开跑前。
- 4d 参校复核：参校本二遍对比里冒出的异文对，同样过一遍三问再决定是不是字组问题。
