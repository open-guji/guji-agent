# 4a–4b、4d　反馈迭代（文本 0.x）

**各小步的顺序、判断与坑在专门 skill**：4a [guji-step4a-compress](../../guji-step4a-compress/SKILL.md)、4b [guji-step4b-clear](../../guji-step4b-clear/SKILL.md)、4c [guji-step4c-glyph-audit](../../guji-step4c-glyph-audit/SKILL.md)、4d [guji-step4d-ref-compare](../../guji-step4d-ref-compare/SKILL.md)；本页是命令与核对表。

总览：`wiki/第四步-反馈迭代.md`、`wiki/反馈迭代/反馈迭代-步骤.md`。小步对应：换 main 在 2a 与 4a 之间，出包收尾、收单落票、改个别格、格号变了换包、标 main 后收尾都算 4a，待审归零是 4b，参校本对比是 4d（旧编号 4a–4e 已废，对照见 ai-team `domain/GM/GM4/第四步新旧编号映射-1204.md`）。数据关系：`doc/00-总览/待审条目-裁定事件-book-text格子.md`；表结构以 `doc/数据库/待审条目与裁定事件.md` 为准。

三样东西：book-text 现在显示什么字；待审条目是还要不要人看；裁定事件是谁定过什么（只追加）。没有“整张换单”和单版本号；文档或参数里残留的 `rev` 是旧写法。

票是零散持续来的，按增量处理，不假设“投完了”。条目发出后尽量不动图源、切分、手工格线。

**口径与分工**：待审数只认线上待审单扣落定（等于网站 `/api/pending` 的 `cells`），用它报数、记基线（见 SKILL.md 判断分流与「用 pending-stats 与 benchmark 驱动一轮迭代」）。落票（`collect`）和 `db sync` 常由执行机定时跑；会话里只管把确定的格写成裁定事件并推库，不自己再跑一遍收单，先确认没有定时任务在做同一批。压待审的通用做法见 [../../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md](../../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md)，规矩见 [../../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md](../../../knowledge/4-反馈迭代/v0.1后不重跑改走待审单.md)。


本页「停下」按 [总则](../../../knowledge/总则.md)第三节写的是项目内会话：标 main、land、推库、推 book-text dev、发站（按节流）都直接做、做完报。项目外用户另外在每个写操作前先问（见 SKILL「写操作」）。
## 0.x 册换 main（2a 第 5–7 步，之后接 4a）

手上有还没标 main 的新包时走这里；已经标过就从「出包收尾」或「格号变了」接。

- **前提**：为什么重跑说得清（见「改个别格」的规矩）；要投的票先收完（4a）。
- **做什么**：照 [rounds.md](rounds.md) 的 2a 步骤表第 4–5 步：收轮检查（含和现 main 逐格比）→ `pack promote`。第 4 步没做过就先补。
- **停下**：收轮检查不过、放行字有改错、人裁丢失时不标。上过站的册标 main 会在后台自动 `land --apply`（见 [running.md](running.md)），报结果时一并说清；只想标 main 不上线就设 `GUJI_AUTO_ONLINE_LISTS=0`。
- **之后**：格号没变走 4a 出包收尾，变了走 4a 换包落 book-text。

## 4a　出包收尾（待审条目上线）

- **前提**：有新的 ★main 包，且这册已在 book-text。先确认文本版本仍是 0.x。`land` 以当前 ★main 包为准：先标 main 再 land；同包同产物整册会跳过；已裁的格不会因图块指纹变化而重开，人裁、手加格不被机器改动；两边同时写同一本书会撞，和定时收单错开。
- **做什么**：`guji land <册> -w <工作区> --text-id <书ID>` 出计划 → 看增、改、关多少条，会改哪些字（`--text`），和预期对得上 → `--apply`（需要写文本时加 `--book-text <仓> --text-apply`）。批量用 `guji feedback swap run --books <册段> -w <工作区> --book-text <仓> --text-id <书ID>`，先 `--dry-run`。
- **核对**：线上接口该章格数等于 open 且未落定的条目数；打开校对页、阅读页看。`guji feedback online-lists -w <工作区> --audit <册段>` 对各册体检（加 `--fix` 会写）。推库没成的补推办法见主文。
- **停下**：计划和预期对不上；新书首次上网站（G2）在 3d `guji text launch prepare` 落完 `book-text`（`char+punct+entity`）之后，经用户点头按首发清单逐项过（见 `guji-step3-text`）；网站只发 book-text main；一天内反复追新包前先查这批稳没稳（发站 3 小时节流）。
- 主文：`wiki/反馈迭代/待审条目上线.md`。

## 4a　收单落票（旧 4b）

主文：`wiki/反馈迭代/收单.md`（收单以它为准）。

1. **前提**：这册文本是 0.x（≥1.0 转 [after-1.0.md](after-1.0.md)，4e）。查有没有别的会话在收同一批（收单归定时收单线，书线一般不手跑 collect）；执行机可能在定时跑收单（主文第二节），先确认这批没被它收过或正在收；查中心库是否已有该批事件。book-text 检出可用，工作区能拉库。
2. **做什么**：先 `guji feedback collect --books <册|auto> -w <工作区> --book-text <仓> --reviewer <投票人> --dry-run`。
   - `--reviewer` 缺省是项目负责人的名字，实际投票人不同就要给对。
   - 缺省还会把 AI 裁定直接写进无人裁的格（`--no-ai` 关）；落票策略看 `--policy`。两项在报结果时一并说清。
3. **核对计划**：看草稿 `report.md`（可写、挂起、跳过各几格，账要对得上票数）和落文本计划。与机器首选不同的选字列给用户看。
4. **停下**：dry-run 和预期对不上就不真跑（真跑会写裁定、推 book-text dev、条目结案、推库、发站一次做完）。推翻旧裁、意见不一致、说无字又给字、格位变了的票留在挂起，不要想办法强落。出现“还有 N 格票没落成裁定”之类的闸，别自行加放行参数。
5. **真跑**：去掉 `--dry-run`。中断后原命令再跑会续做。
6. **核对结果**：book-text dev 上的提交；线上接口里本次定字的格不再待审；挂起清单交给用户。产物暂时和 book-text 不一致是正常的，下次重放时对上。

只落票不改文本：`guji feedback cellvotes draft … --items` → 看草稿 → `cellvotes write` → `guji db sync`（缺省还会把裁定落进字形库，见 [running.md](running.md)）。库里已有裁定而条目还开着：`guji pending-settle`（先不加 `--apply`）。推库前查同格多批人裁冲突：`guji feedback human-conflicts --books …`（有冲突退出码 3，停下问）。

## 4a　改个别格、落一批修复（出过 v0.1 的册）

- **0.x 册收到读者报错**：不走 1.x 的修订管线。先看原图和该格现有裁定；定得了就按下面做，定不了开复审条目让读者再认（`guji feedback pending`，参数看 `-h`）。网站的自由文字意见另有 `guji feedback opinions` 入口，先查是否已在意见池，见 `wiki/线上待审单与投票.md`。
- **规矩**：默认不整册重跑，见 `doc/2-自动化流程/冻结基线与重跑分级.md` 第零节。较旧页面里“落票后全册重放”的说法以这一节为准。要改一格，直接改待审条目、写裁定事件；以后即使再跑管线，读钉，优先级 人裁 > AI > pipeline，同级新覆盖旧，低级盖高级要高置信。重跑只在框架改动后做页级回放，从 5a 或 `char_decide` 起。
- **批量压待审的顺序**（细节见 [../../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md](../../../knowledge/4-反馈迭代/v0.1后压待审通用做法.md)）：开工清单（旧人裁带不带 `u`、刻形字对表、异体归一表、`symbol_ref_blank_from`）→ pending-stats 分层 → 每类抽样看图 → 批量落定（先只读校验清单，再写事件）→ 推库、核 `unpushed=0` → 再数记基线。每格身份是 `(册, u)`，撞号的 `u` 要带册。
- **放行闸**（AI 判的格写进库的最低条件；用户 12-13 定：高置信即放，中、低置信要其他证据，硬拦项不放；细则见 [3a 放行规则](../../../knowledge/3-文意与知识/3a放行规则-各档定义.md) 与 manager `doc/3-文意与知识/AI放行规则.md`）：非半格、非切分变更格、放行事件先于摘要；按刻形记的字不凭文意放，AI 看图也不算放行依据（用户 12-24），留人审；放行后切分又变的格，旧放行事件作废要重核；写错的人裁先查网站已有人裁再补，否则可能被判重复跳过。AI 判字、真人点按钮确认的算 human，`by` 记点按钮的人；AI 自己写入的算 ai，`level=human` 而 `by` 是 AI 名会被拒写。放宽闸要先问用户。
- **做什么**：改待审条目（`guji feedback pending`）→ 出裁定事件，写清是谁判的（人、AI、规则；AI 裁定要过放行闸才能进文本）→ `collect` 落到 book-text → `guji db sync`。确实要换包时用 `guji pipeline <管线> <册> -w <工作区> --text-id <书ID> --land-apply`（注意：给了 `--text-id` 缺省就会写，只看计划用 `--land`）。
- **核对**：改的那几格在 book-text、条目、线上三处一致；别的格没动。
- **停下**：要整册或整批重跑时先列影响范围和耗时（见 `wiki/任务库与重跑.md`，出过 v0.1 的册默认不重跑）；改字会推翻人裁时要有依据、每格留痕、做完报（12-10 起不再问）。
- **撤回写错的裁定**：事件只追加，不删；删钉用 `pin_state` 事件标 removed／expired／reactivated（`guji feedback pinstate -h`），批量撤回要 `--allow-delete`；撤内容是流程内的事，直接做、做完报一行（总则第三节），只有不可恢复的批量永久删除才问。怎么撤见 `wiki/自动化流程/第二步实战经验.md` 第 3 节和 `guji feedback pinstate -h`；机器放行不受撤回文件影响。撤回前后各查一次。

## 4a　格号变了：换包落 book-text

- **前提**：新包的格号集合或次序和现行文本不同。该投的票**先**收完（4a）。有字格身份账的册，裁定和票按 `u` 跟格。
- **做什么**：只走格级对照表一条路：`guji feedback swap run`（自动走）或 `guji feedback swap book-text --books … -w … --book-text … --text-id <书ID> --cv <cv 仓>`（不加 `--push` 先看结果），落完 `guji land <册> --apply` 让条目跟上；合并后 `guji feedback swap finish-merged`（同样给 `--books`、`-w`、`--book-text`、`--text-id`）。不要单独跑不带对照表的标点专名重挂工具。
- **出处（manager ≥ v0.8.21，12-16 起必带）**：book-text 每日合并会跑 `check_cell_provenance`，换包提交信息的「版本记录: <书id>/<章号> | …」行必须带出处标记（Jira 卡号 `GUJI-n`、事件 `evt_…`、意见 `op_…` 或精校 r 号），缺了整册卡住合并（12-16 全唐文 38 章因此卡 2 天）。换包命令加 `--provenance GUJI-n`（`guji land --text-apply` 也认；或设环境变量 `GUJI_PROVENANCE`，`swap run` 走环境变量），manager 会给每行版本记录补 `| <出处>`；没有出处就拒落库（blocked，「提交信息缺出处」），不要靠随手写个标题绕过。卡号由调用方传，一般是本轮的 Jira 卡；没有卡就先开卡。collect／land-web 路径缺出处只告警。
- **核对**：守卫和本地检查通过；人裁账平；对照表随提交入库；字的取舍和复核清单看过；提交信息版本记录行带出处（`git log -1 --format=%B` 看）。
- **停下**：报 guard-stop、r1-stop、local-check-fail（book-text 保持不动，把原因交给用户，切分类退回 2b 切分、锚点类退回 3b／3c 标点专名）。
- 主文：`wiki/反馈迭代/换包落book-text-增删格.md`、`wiki/字格永久编号u与身份账.md`。

## 4a　标 main 后收尾、改字撞标点

对不上的标点和专名锚点会变成待审格，不进人审字卡，留给第三步（3b 标点、3c 专名）统一重挂。命令 `guji feedback closeout`（写回类子命令缺省只出计划，`--apply` 才写）；超红线整册不写，停下报告。主文 `wiki/反馈迭代/标main后收尾.md`。已加标点的册改了字，按反馈迭代-步骤里对应一条处理。

## 4d　参校本对比查漏

- **前提**：这册人审收尾。
- **做什么**：底本和参校本逐字比，排掉异体等不用看的，剩下的出审阅页给用户点，读回后改字并写成人裁。AI 看图的建议不能代替用户判。
- **停下**：和现有人裁不同的格挂起复审，不覆盖人裁。
- 主文 `wiki/反馈迭代/参校本对比查漏.md`（脚本一部分在项目内部仓；其中单册规则是实例，别直接套）。

## 退出 4a–4b／4d

票账清、待审基本清零、用户要出 1.0 → [release.md](release.md)（4f）。大部分册停在 0.x 等读者投票是正常状态，不要催着升版。
