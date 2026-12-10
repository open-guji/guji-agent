---
step: 4a
applies_to: all
updated: 2026-12-10
source: 全唐文 12-10 待审原因标签深挖（cv b0059fe、manager f2e25cb）
---

# 待审原因标签三处错标：cv 的标签是 manager 的旧副本，并格判据被盖掉；刻例数读不到时一律标「库缺字」

## 现象
全唐文现网待审 lib_missing 100 格，看图和查库一对：99 格整理本字在本书库有 ≥3 例；另有约 115 格并格（宽高比>1.6）被标成 lib_missing／ref_gap／ref_ocr_diff，该是 seg_defect。

## 根因
1. **标签是「第一个命中的规则」，不是真因**；规则不看图。lib_miss 码＝5a 判 diff（图不像任何刻例），不是库缺字；刻例数读不到（没接字形库）时代码一律落 lib_missing，所以任何一本书只要标签阶段没库，lib_missing 就是虚高。看 detail：真接了库的 lib_missing 一定带 own_has/all_zero 等细分，没细分就是没库。
2. **cv `char_decide_reasons.py` 是 manager `review/reasons.py` 的逐句副本**，manager 加了并格/符号格/列级无参照（T27）而 cv 没同步；cv 先写 CV4 名下的标签，manager 的 seg_defect 判不上。改标签规则要两边一起改，测试里有对账。
3. `ref_by_design and not has_ref` 兜进 lib_unrecognized（细分 no_ref）：整页没对位的单证据格被叫成「库认不出」，名不副实，要在 enum 层处理。

## 修复（对所有书生效，不限全唐文）
- manager dev f2e25cb／287a0fa、cv dev b0059fe9／b665c30d：并格(宽高比>1.6)先判 seg_defect、符号格先于碎片、列级无参照、刻例数读不到不标 lib_missing（落 lib_unrecognized 细分 lib_diff）、新增 R04 `ref_none_solo`「无参校本·单证据」（Sheldon 12-10 同意；原 lib_unrecognized 细分 no_ref）。
- 升版注意：`char_decide_reasons` 是 seed_admit 的 code_deps，各书 char_decide 会判过期；重算只改标签不改放行，可从 char_decide 起跑。各书现网待审单要重标才见效。

## 做法
- 查标签先拿 detail 细分、看有没有细分字段，再拿几何（宽高比、框高）和字形库刻例数对一遍，别信标签名。
- 改规则：manager 与 cv 副本同改、同提交说明；n 读不到不标 lib_missing。
- 补跑前后用 pending_current 的 state 对 key 清单核放行数，别用 pending_reason 变没变当放行。
