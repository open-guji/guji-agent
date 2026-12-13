---
name: guji-step4e-after-1
description: 第四步 4e 1.0 之后的反馈：已发 1.x 的册不手改，意见入池→裁决→修订草稿 PR→用户点头合并→记 applied、回显。用户说"4e""1.x""读者报错""意见池""opinions""revise""修订 PR""冻结册改一格""1.0 之后改字"时用。0.x 册的反馈走 guji-step4a-compress。
---

# 4e 1.0 之后的反馈

**已发 1.x 的文件不手改。** 改动先成为意见池里的意见，再有裁决事件，最后经修订工具生成新版本，一批一个 PR，用户点头才合并，历史只追加。1.x 册同样不重跑；4a 的「直接写裁定事件」只对 0.x 册成立。

## 顺序

1. **先核册的版本**：看 book-text `index.json` 的 `text_version`，0.x 走 4a，不走这里。
2. **入池**：`guji feedback opinions ingest`（先 `--dry-run`）；先 `opinions list` 看是否已在池里。
3. **裁决**：`opinions triage／auto decide`，驳回写公开理由；留人定的类别（用户亲裁、版本漂移、切分类、看不清）逐条给用户。
4. **聚批改文本**：`opinions auto prepare`，每处改动能对上意见 id、图片格不动、被保护格冲突为 0。
5. **开草稿 PR**：推分支、开草稿 PR，开好后 `auto finish-pr`。
6. **合并**：用户点头后合并，**每个 PR 单独问**；自动合并默认关，不要打开。
7. **收尾**：`auto finish-merged` 记 applied，`opinions publish-status` 回显。

## 坑

- 绕过意见池直接调 `revise` 或照 Jira 手写修订：内容对但缺「由工具从已采纳意见读取」一环。
- 插格后旧意见失效：用格键＋锚，不抄裸格号；版本漂移的意见退回重议，不强套。
- 重跑冲掉人裁：切分或字块变，人裁靠绑定表跟到新格，重跑后看「人裁没带过来」。
- 「暂归一」只限意思相同的异体字；意思不同的形近字（个／今）按文意字形分。
- 冻结册改一格要钉旧版 cv、拿导出与 book-text 逐格比；重新冻结要用户点头。

## 脚本与页入口

`guji feedback opinions …`、`guji feedback swap book-text`（1.x 册格号变了的唯一路径，只换格号变了的页）、`guji feedback cellvotes draft --pack`（冻结册人裁）。命令表在 `guji-iterate` 的 [after-1.0](../guji-iterate/references/after-1.0.md)。

## 经验页

[1.0后-常见坑](../../knowledge/4-反馈迭代/特殊情况/1.0后-常见坑.md)。

## 要问用户

每个修订 PR 合并前问；解冻、重新冻结要用户明说；其余按总则流程内直接做。
