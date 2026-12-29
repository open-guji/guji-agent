---
name: guji-step4e-after-1
description: 第四步 4e 1.0 之后的反馈：已发 1.x 的册不手改，意见入池→裁决→修订草稿 PR→用户点头合并→记 applied、回显。用户说"4e""1.x""读者报错""意见池""opinions""revise""修订 PR""冻结册改一格""1.0 之后改字"时用。0.x 册的反馈走 guji-step4a-compress。
---

# GM6 归档后反馈与持续迭代（原 4e 1.0 之后的反馈）

> **编号重组提示（2026-12-28）**：原 `4e 1.0 之后` 已独立为 **GM6（归档后反馈与持续迭代）**，总览见 [`6-归档后反馈/主流程.md`](../../knowledge/6-归档后反馈/主流程.md)。新流程中 **`4e` 为质量控制（QC）**（见 [`4e-质量控制.md`](../../knowledge/4-反馈迭代/4e-质量控制.md)），**`4f` 为归档规范**（见 [`4f-归档规范.md`](../../knowledge/4-反馈迭代/4f-归档规范.md)）。本 skill 保留作为 GM6 详细操作手册。

**这页是可直接照做的手册**：顺序、命令、判断表、停下来问的点都在本页；完整命令表在 `guji-iterate` 的 [after-1.0](../guji-iterate/references/after-1.0.md)，坑与案例在 [1.0 后常见坑](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)，总图见[第四步主流程](../../knowledge/4-反馈迭代/主流程.md)。命令参数现查 `guji feedback opinions <子命令> -h`。manager 文档：`doc/4-反馈迭代/1.0后-入口条件.md`、`1.0后-验收标准.md`，`wiki/反馈迭代/1.0后-步骤.md`（标「待定」「待建」的不当现有功能）。

**铁律：已发 1.x 的文件不手改。** 改动先成为意见池里的意见，再有裁决事件，最后经修订工具生成新版本，一批一个 PR，**用户点头才合并**，历史只追加。1.x 册同样不重跑；4a 的「直接写裁定事件」只对 0.x 册成立。用户说「直接改一下」也走这套：告诉用户原因，需要例外由用户明说。book-text 已无 `CHANGES.md`，版本记录写在提交信息的 `版本记录:` 行。

## 入口检查

1. 读 book-text `index.json` 的 `text_version`：**0.x 走 [4a](../guji-step4a-compress/SKILL.md)，不走这里**；≥1.0 才继续。
2. 中心库有工作区和书 ID，有读写令牌（只看变量名在不在）。`opinions` 子命令（`schema` 除外）都要 `--book <书ID>`，读中心库还要 `--ws <中心库工作区 id>`；`triage` 另要 `--judge`。
3. 先查有没有定时会话已在处理：`guji feedback opinions auto digest`、book-text 现有草稿 PR。同一批已有人在做就停。

## 一轮的顺序（意见到新版本）

```
入池 → 裁决 → 聚批改文本 → 开草稿 PR → 用户点头合并 → 收尾回显
```

1. **入池**：网站每日自动入池，先 `guji feedback opinions list --book <书ID> …` 看这条是否已在；没有再 `opinions ingest --book <书ID> …`，**先 `--dry-run`**。核新增条数合理、无刷票迹象。
2. **裁决**：`opinions triage` 写判定；`opinions auto decide` 按策略自动结案，先 `--dry-run`；其余用 `decide`。**驳回要写公开理由**。留人定的类别（用户亲裁、版本漂移、切分类、看不清、置信不足等，以规则表为准）逐条给用户。
3. **聚批改文本**：`opinions auto prepare --book-text <仓> …`（会在 book-text 建分支和提交，`--dry-run` 也建）。核：每处改动能对上意见 id、本地检查通过、**图片格没动**、被保护格（有裁定或手改）冲突数为 0；有冲突逐格报，默认保留现值。
4. **开草稿 PR**：推分支、开草稿 PR，描述列差异和检查结果；开好后 `opinions auto finish-pr`。核 PR 里格数、版本档对得上；major 或超策略批量上限先问。
5. **合并**：用户点头后合并，**每个 PR 单独问**；自动合并默认关，不要打开 `auto.merge.enabled`。草稿 PR 要先转 ready 才能合；建 PR、转 ready、合并用 `gh api` REST（`gh` 的 GraphQL 被代理拦）。
6. **收尾**：`opinions auto finish-merged --release <批> --pr <号> --commit <sha>` 记 applied，再 `opinions publish-status` 回显；核意见状态 applied、网站对应页已回显。

## 判断表（先认来源，再选路）

| 来源／情形 | 做法 |
|---|---|
| 读者意见、机器意见 | 上面一轮 |
| 网站票投在 1.x 册上 | 所装版本有两条路（甲：`cellvotes draft`→看分类→同意后 `cellvotes write --no-consume`、`db sync` 只推裁定→字确定的格建内部意见走第 3 步起；乙：`guji feedback collect` 遇 1.x 册会写裁定并在 `swap/<册>-1x` 开草稿 PR，缺省还带 AI 裁定、推库、发站）。**动手前告诉用户并让用户选**，都先 `--dry-run` 或只出草稿 |
| 算法重跑结果落到 1.x | 前提是用户已同意解冻、结果已按规矩跑出；新产物与现行 1.x 逐格比，分无变化／新增放行／变化／被保护格；非保护格差异生成机器意见；保护格冲突逐格问，默认保留现值；记 bench 结论与各类格数 |
| 重跑后格号变了 | **不整册替换**：取新 ★main 包，`guji output export format <册> --format char-cord` 导出，只换格号变了的页，落 book-text 一律走 `guji feedback swap book-text`（IoU 对照表，不要单跑不带 `--cell-map` 的 `auto_remap`），1.x 推单独分支开 PR |
| 内部发现、缺格补字 | 看出错字也要先建意见；`opinions` 没有「新建意见」子命令：整理出书、册、格、现字、应改字、证据图，告诉用户缺建档命令并问怎么建，**不手写中心库文件**。缺格（不是 □）`revise` 管不到，同样停下问 |
| 撤销已发布的批 | 不 `git revert`、不手改：`opinions auto revert --release <批> --reason …`，合并后 `finish-revert`；现文已被后续修订改过会拒绝，交用户；动手前和合并前都要同意 |
| 存量手改格（无事件） | 用户逐格确认后补成事件，或登记保护；不自动处理 |
| 冻结册上改一格 | 人裁走 `guji feedback cellvotes draft --from <票文件> --pack <冻结包>` 再 `write`，不手写事件；旧版 cv 冻结的册要钉旧版跑检查；重新冻结要用户点头 |
| 意见对现行文本干跑失败（版本漂移、格号变了） | 退回 `discussing` 重议，不强套 |

## 要问用户

**每个修订 PR 合并前问**（每个单独问）；解冻、重新冻结要用户明说；推送、开 PR 前，major 或超批量上限；写意见池前（流程内的 `ingest` 先 dry-run 后做，做完报一行）；没有建档命令的内部意见；两条路的选择；覆盖线上文本前。其余按[总则](../../knowledge/总则.md)流程内直接做、做完报一行。

## 坑

- 绕过意见池直接调 `revise` 或照 Jira 手写修订：内容对但缺「由工具从已采纳意见读取」一环，applied 也没记。
- 插格后旧意见失效：用格键＋锚，不抄裸格号；用修订产出的「旧→新格号」对照迁移。
- 重跑冲掉人裁：切分或字块变，人裁靠绑定表跟到新格，重跑后看「人裁没带过来」，不是 0 就逐格查绑定表。人裁刻例按格号存，改格号要改键。
- 「暂归一」只限意思相同的异体字；意思不同的形近字（个／今）按文意字形分，不因反馈量大就合并。
- 一个 PR 合并会让后面的 PR 在 `CHANGES.md` 冲突：逐个合 main、保留两边行再重建索引；两册可合一个 PR（cherry-pick）。
- 读者意见修订（无裁定事件）的格，新包不认识、会退回 □；要它们不再上单需补裁定事件（写库须用户同意）。
- `index/texts/` 不手改、dev 上不提交；稀疏克隆「index/texts 一致」是已知假失败，不提交。
- 切分类问题不靠投票解决，投票只是定位；网站读票偶发 `Connection reset`，重试，`draft` 重跑把一致的格报成跳过是幂等不是错。
- 本地残留 `origin/claude/…` 跟踪引用会让 push 报 stale info；指定分支名可能被别的线程用过，先 `git ls-remote`，不强推。

## 脚本与页入口

`guji feedback opinions …`、`guji feedback swap book-text`（1.x 册格号变了的唯一路径）、`guji feedback cellvotes draft --pack`（冻结册人裁）、`guji feedback freeze`（只读核对用）。命令表见 [after-1.0](../guji-iterate/references/after-1.0.md)。

## 经验页

[1.0后-常见坑](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)、[常见坑](../../knowledge/4-反馈迭代/特殊情况/常见坑.md)、[已定不用再问的模式化操作](../../knowledge/4-反馈迭代/已定不用再问的模式化操作.md)。
