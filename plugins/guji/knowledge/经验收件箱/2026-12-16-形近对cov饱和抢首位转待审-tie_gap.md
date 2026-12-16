---
step: 4c
applies_to: 0.11.17
updated: 2026-12-16
source: 三国志文渊阁 06 册（CV3 线程）；cv dev 1a341ee／v0.11.17
---

# 回库后形近对 cov 饱和抢首位，放行通道全转待审

## 现象

整册重放后 06 册净增十几格 near_form_guard 待审：王→主、大→太、日→曰。旧包库首位是整理本字，新包首位被另一形以 0.0002–0.001 反超，护栏判 conflict。

## 原因

回库人裁刻例里有长得像王的「主」（上下文「人主之所最病」，刻本形近王），两形对同一格都像到饱和，3a 判两字 same，首位是噪声。下游两处把库首位当事实：align_ref.lib_gate（库高信度≠整理本字就丢参照字）和 seed_admit 各通道（要「库首位＝整理本字」）。

## 做法

已验证（06 沙箱 8 格救回 7；decide-bench small 每书形近组最密 10 页 A/B 翻转 2 格皆好转、退步 0、新放错 0）：
- 书层开 `params.seed_admit.match_ref_tie_gap: 0.003`：整理本字落在库首位 gap 内且同属形近字组登记表一个组，则提到候选首位并摘 conflict；
- 书层开 `params.align_ref.lib_gate_near: true`：lib_gate 对同组字对（含 p: 单立字对）不丢参照字。
- 都缺省关、指纹不变；只在 3a 平分的场景起作用。日／曰、己／已巳 属文意字组，仍走文意裁定。
- 识字 benchmark（@read）：本改动不碰 glyph_match／glyph_near／rare／glyph_candidate 代码（check_fp_change 只报 char_decide、align_ref 变），3a/3b 输出逐字节不变，@read 不受影响，未另跑。
- 排查坑：后汉书 v0.11.16 同期升待审主因不是平分，而是 level=ai 无 anchor 的 ctx_ruling 掉绑（CV0 #2815）和切分改格位；看到「放行→待审」先按旧通道分类（human／match_ref），别一概当形近问题。
