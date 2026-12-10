---
step: 4a
applies_to: all
updated: 2026-12-10
source: 全唐文 12-10 随机看图（QTW 线），seg_defect 159 格逐格看图；cv dev 118db53
---

# 待审原因标签不可信：seg_defect 一大半是「字没错」，两道晚序闸只认人裁、不认「机器＝参校」

## 现象

全唐文 001–120 册待审单上 seg_defect 159 格，按标签应交切分线。逐格看图（红框＋上下邻格，12 格一屏）：

- 机器字＝参校字（cause H、cov 0.96–0.995）的 **90 格，90/90 字对、框对**，不是切分问题。拆开是 58 格 `bleed`（字框外来墨闸）＋32 格 `evict_review`（撤库重审闸）。
- 其余 69 格（A6／A5／D 等，无参校字或参校不一致）才是真有毛病的多（空白、印章、窄条、并格、字被切一截约占六成），`evict_review` 那 11 格也是字对的。
- 连带：lib_missing 104 格里 43 格实为宽高比＞1.6 的并格（夹注「字闕」「二其」），标签说「库缺字」，字形线永远补不了；ref_gap 38、ref_ocr_diff 12、ref_final_diff 9 里也各有并格。清单见 /mnt/project-files/QTW/label-fix-1210/。

## 根因（两条，都在 seed_admit 收尾）

1. **字框外来墨闸 `_foreign_hold_pass`**（CV0 11-30，书层 `foreign_hold_nb: 0.3`）：当时标定样本全唐文只有 3 个。真实分布里 58 格 nb 落在 0.29–0.53，中位 0.33——阈值正好压在**长竖笔字**（章 8、言 8、寧 5、書 5、黃 3、豈 2…）的密度峰上：竖笔穿过格界、邻格的墨就算「带进来」。闸在放行**之后**降级，且只豁免 `provenance/channel == human`。
2. **撤库重审闸 `_evict_review_pass`**（Sheldon 11-09）：人在库内刻例审阅卡上「撤库」就把这格文本也撤下重审。其中 11-16 一批 134 条（H-Sheldon-qtw-mislabel-evict）是「库里这条例子标错了」，格本身没错；放行字＝参校字也照降。同样只认人裁，所以哪怕之后有 AI 看图判裁定（`vis_ruling` 走在前面）也放不出来。

两条都「放行了又降回去」，所以原因标签 seg_defect 是闸留的残留，不是对格的诊断。

## 修法

- cv dev 118db53：`seed_admit.hold_keep_ref_agree`（缺省 0＝关、关时不进参数 dump、各书产物不变）。设 0.95：已放行、放行字＝整理本字、glyph_match cov≥0.95 的格，两道闸不降（evidence 记 `hold_kept`）。变体对（宮/宫）不豁免。理由：机器＝参校＋库首位高分已是 12-03 口径要的两路独立证据；闸要防的是「字被邻字墨读错」，两路一致时这个风险已被排除。单测 tests/gates/test_cell_foreign.py。
- 书层写 `seed_admit.hold_keep_ref_agree: 0.95` 开；补跑受影响页（QTW 90 格 89 页，页表见上目录）。
- 管线检查口诀：**看到某原因标签占比反常，先查是不是「后序降级闸」造成的，再看是不是诊断本身对**。新增只降级的闸时，同时问：有没有已放行的、证据比闸更强的格被它降掉？闸的阈值标定要用够样本（3 个不够），并且用「看图后的假阳率」而不是人审点击数。

## 取数与看图法

待审单 `pending_items`（中心库）每格 `doc.pending_reason_detail` 能直接分出 bleed／evict_review／clipped；`cut_gate/pNNNN.json` 的 `cells_foreign[].hold/nb/own_h` 是闸当时的值；看图用 `python -m guji_manager.text_crops 清单.tsv -o 目录 --ws 995ejelvk0 --pad 48`，再自己拼成每屏 16 格（1 屏看 16 格，90 格 6 屏就看完）。
