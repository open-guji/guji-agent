---
step: 4a
applies_to: all
updated: 2026-12-31
source: 原页未写出处，2026-12-31 补文首字段
name: 手改格与旧网站票回落-land-web守卫
description: book-text 手改过的格被旧网站票回落的成因、land-web 守卫、手改后要补的人裁
---
# 手改格被旧网站票回落（12-20，史記 30 册 2:7:10）

- **事故**：网站票（11-30 盱→第，u70，12-05 已写人裁事件）当时没落字；12-20 land-web 才把「第」落进 book-text，盖掉了 SJ 手改对的「十」（书影题署列第十六）。
- **成因**：land-web 的「让位」只看中心库里有没有**更晚的人裁**；book-text 手改若不同步写人裁，库里最新人裁仍是旧票，旧票就会在 book-text 现字≠票字时重新落下。
- **规矩（手改的人）**：book-text 手改一个格，必须同时在 text_decision 给该 u 补一条更晚的人裁（level=human、by、channel、note 写依据），`guji decision submit <ws> <册> --u N --kind confirm --value 字 --cell-key 册:页:列:行 --by 名`（要 level=human 用 `DecisionsClient.submit(level="human", confirmed=True, confirmed_by=…)`）。这样 land-web 看到「票早于已有人裁」就让位。
- **守卫（manager 7fb07c0，dev）**：land-web 落旧票前调 `manual_edit_since`：取票时间之后 book-text dev 的提交，逐提交比这格 u 的字；有非自动提交（标题不含 land-web／收单／换包／重放／merge）把这格改成≠票字的字，这票留给人（理由进 `留给collect.tsv`：「票之后 book-text 手改过…，旧票不回落」）。取不到历史或提交超 40 个时不拦。要让旧票照落，先写一条更晚的人裁。
- 补救（已发生）：给该 u 补人裁（本例 evt_H-SJ-u70-shi-1220_000001），再让手改字落库。
