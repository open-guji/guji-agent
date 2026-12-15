---
name: guji-step3c-entity
description: 第三步 3c 专名的做法：书名、人名、官名、地名匹配 book-index 实体，省称与同名消歧，库无清单与建档，回挂，朝代合理性。用户说"专名""实体匹配""new_candidate""ambiguous""matched""库无""回挂""book-index""书名人名官名地名""专名验收""entity_match""朝代合理性""省称""建档""cell-map"时用。判字用 guji-step3a-judge，标点用 guji-step3b-punct。
---

# 3c 专名

**这页是可直接照做的手册**：顺序、匹配规则、判断表、停下来问的条件都在本页；一遍同出的回挂脚本在 [templates/3b3c](../../templates/3b3c/)，史記与全唐文的补标、建档、回挂规则全文在 [references/matching-rules.md](references/matching-rules.md)。依据在[批量匹配规则](../../knowledge/3-文意与知识/专名全书复核的批量匹配规则.md)、[先过朝代合理性](../../knowledge/3-文意与知识/专名重配先过朝代合理性只纠错链不降级.md)、[第三步主流程](../../knowledge/3-文意与知识/主流程.md)。**3c 不改字**，写 book-text 的 entity 线，匹配 book-index 实体。**3c 目前没有 `guji text` 生产命令**，走 `tools/dianjiao/entity_match/`（脚本参数读脚本头）；`guji text entity sample／record／check` 只用于做金标集与机检。

## 入口检查

- 同 [3b](../guji-step3b-punct/SKILL.md)：已出 v0.1、册配置冻结、页序正确；专名与标点可同遍出，改字后要局部重标。
- 本机有 book-index 克隆（大，先留磁盘）；`pip install opencc-python-reimplemented`（匹配要用）。

## 一轮的顺序

1. **标注**：人名（含字号谥号庙号）、书名、官名、地名、朝代年号一遍标出（与 3b 同遍用 `⟦人:…⟧⟦地:…⟧⟦官:…⟧⟦朝:…⟧⟦号:…⟧` 标签，书名用《》）；产出 `matched`／`matched_multi`／`new_candidate`／`ambiguous`。**拿不准的标待确认，不硬挂。**
2. **匹配**：`templates/3b3c/run3c.py <册…>` 调 `entity_match/match.py`（type 映射 people→人、place→地、office→官、dynasty→邦、reign→時）。规则（全文见 references）：
   - 先**归一**再比，再说库无；
   - 同名多条先**过朝代合理性**：候选池按朝代过滤（库里明清人占大头，先秦两汉的同名会被乱链；正文限先秦至东汉，注文按注家朝代放宽）；
   - 别名分档：精确名与硬别名（諡號 廟號 異體 避諱 訛名 常用名）可直接 matched，字和别名等软别名只给 ambiguous；
   - 2 字别称（懋功、子房、襄王）不自动命中；≥3 字才可直接命中；
   - 省称书名要看撰人、前缀，排除泛称；单字省称近处有全名则回指。
3. **回写**：**只写「唯一候选且非 weak」为 matched**；单字邦名（宋唐梁）与国名／姓混用，不回写；其余不动。entity 文件头 `version` 升 0.1.1（不是 `text_version`，那仍等于当前文本版本），index.json 各册 `entity_version` 同步，否则校验器报不一致。
4. **库无清单与建档**：小批量直接在 book-index 建（新铸号车道先合，条目后合：`mintid.py` 的 `LANE_MACHINE` 与 `LANE_KINDS` 都登记，否则 CI 的 id-unique 不放行），大批量交实体库项目，**地名暂不建**。建前对全库同名匹配，防重复建。回挂时 `new_candidate` 改 `matched`，省称并入同步 `end_offset`、`anchor.end`、删被吞 span。
5. **入库检查**：`local_check.py`（含 strict／`--dev`）全绿；`《》` 对与 work 实体起止一致；`matched` 的 `entity_id` 存在；同 `(type, text)` 不既 matched 又 new_candidate；落库后用 `bump_original.py` 升 patch。
6. **不再按书验收抽样**（用户 12-13 定）。金标集由用户标一次、存 dataset。要分类型报错率时参考殿本 11-13 数字：人名 4.2%、书名 9.0%、地名 9.0%、官名 7.0%、朝代年号 2.9%。

## 判断表

| 情形 | 做法 |
|---|---|
| 库里唯一同名 | 不等于安全：同名人（太祖、王建、馬氏）、同名异地、帝号、字号省称要上下文佐证 |
| 单字人名、帝号称呼（禹、湯、紂、桀） | 要人裁；库里挂在大禹、商湯名下，加别名归并表 |
| 国名＋王（趙王、楚王） | 抽样错率约 10%，**别落**，写 `ambiguous` 加候选；要做就按各国年表逐年跟踪君王 |
| 「X將軍／X丞相／X生／X公／X子」 | 随语境换人，单拎出来按语境核再落 |
| 全书同名书名（衛青傳在史記与漢書） | 不落 |
| 纪年串（某王某年、干支日期） | 不是年号，reign 标记删；真年号才挂年号条 |
| 篇名挂上位书 | `coarse: part_of_work`；注家标签（索隱、述贊）与泛称（詩書）不是书名 |
| 朝代名（漢周夏殷匈奴蜀漢） | 挂朝代条，不建地名；漢周夏等别标成 place |
| 库里有明显错条（「吏部選人」被建成人名） | 不挂，去掉标注 |
| 官名 | 优先具体官职，没有再退概念条；2 字官名只补「唐代唯一具体官职」，并排除后接臺省寺府監院署廳衙 |
| 疑错配：单字人名和帝王公侯称号错朝代 | 解除挂接；全名 3 字以上保留，其余改 `ambiguous` 留人审 |
| 降级旧链 | 同时满足：朝代不符、旧条名与文本不等才降；避諱字（元→玄）不能因唯一候选就改挂 |
| 库无同名的 3–4 字人名 | 用户定「批量建档，不写朝代」，`description.sources` 写出处句，`ai_note` 注明 |
| 换包／增删格 | 一律带格级对照表（`--cell-map`），不带表的 auto_remap 会切坏专名 |

## 要问用户

**新增实体类型、批量建档的朝代口径、爵位前缀等标注体例变更、花钱超 30 美元**。其余（小批量建档、回挂、升版推库）流程内直接做、做完报一行。要改 guji-format 规范：不自己改，先告诉用户。

## 坑

- 回挂别家结果前先对当前 entity.json 数实数（`new_candidate` 数、jsonl 行数核），不信总结文字；汇总表是旧状态，按 `(text, entity_id)` 在当前文件里重找。
- 多个会话同改 entity.json 易冲突：从 origin/main 新分支重做脚本，推后立即合；写回保持原缩进格式（`json.dumps(indent=2, ensure_ascii=False)+'\n'` 可原样往返）。
- 专名里的混用字（己已巳等）不放行给 3a（`in_name`）。
- 归一表要自己补：opencc 不折 攷／葢／𢑴／𫎇，只用 t2s 漏配约三成；还要补黒／黑、隂／陰、歴／歷、臯／皋、㑹／會、𤣥／玄。
- 「唐、虞」并称的唐是陶唐氏不是唐朝；儀禮／禮記／周禮篇名与吳澄《儀禮逸經》篇名要分清；卦名／爻位误标书名：删实体连同《》并同步 punct stats。
- 末尾「人」（朱守殷人）是量词要收窄；林慮山人、許眞人是名号保留。
- 别的会话留在 dev 的 `#TBD` 不要全局替换。
- 凡「先粗略挂、以后细化」的链接，在 target 里留可检索的 flag，别只写 note。
- 最大的未链块不是「库无」而是「重标后待匹配」（换包后挂法被清）：先做朝代年号确定性回挂最便宜；字号省称不自动挂。
- 地名同名消歧需要库的 place 条有朝代信息；`history[]` 有起止年可按文本时代筛，国名区域名与单字名要黑名单。

- **书名号内不识别专名**（殿本金标 12-14 暴露）：《》内只留 work 自身，人名、地名、朝代、官名、年号不标。**机构名（官署如禮部、翰林院）不算官名**，但与 11-02 方案 A 冲突，用户决策未定，**结论前不批量改**（官名、地名金标错 20%、17%，未过每类 ≤10%）。机检用 `tools/dianjiao/entity_lint.py <default目录> --out 清单.tsv`（只读；R1＝书名号内，R2＝机构名挂官名）。见[收件箱页](../../knowledge/经验收件箱/2026-12-15-专名金标暴露两条口径-书名号内不标专名与机构名不算官名.md)。

## 脚本入口

| 要做什么 | 用什么 |
|---|---|
| 匹配回挂 | `templates/3b3c/run3c.py`、`tools/dianjiao/entity_match/match.py` |
| 新铸 id | book-index 仓 `mintid.py` |
| 入库检查与升版 | book-text／book-index 仓 `local_check.py`、`bump_original.py` |
| 金标集抽样 | `guji text entity sample／record／check` |
| 口径机检（书名号内、机构名挂官名） | `tools/dianjiao/entity_lint.py` |

## 经验页

[专名全书复核的批量匹配规则](../../knowledge/3-文意与知识/专名全书复核的批量匹配规则.md)、[先过朝代合理性](../../knowledge/3-文意与知识/专名重配先过朝代合理性只纠错链不降级.md)、[常见坑](../../knowledge/3-文意与知识/特殊情况/常见坑.md)专名节、[各册经验](../../knowledge/3-文意与知识/特殊情况/各册经验.md)。
