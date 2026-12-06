---
step: 2b
applies_to: 0.7.104
updated: 2026-12-06
source: GM4；guji-manager #2023
---
# 升 cv／升钉后重切局部页之前先跑 `guji recut-precheck -w <工作区>`

**三个反复踩的坑**（史記 p2、SJ 12-05 至 06）：
1. 整列钉缺 `input.column_basis.geom`：cv #2696 起拒切本页。清单与补法见 cv `scripts/pins_geom_backfill.py`（只列，补要 `--products` 指钉子当时那版产物）。
2. 大印页 `seal_detect.stain_fit`：缺省开（贴污迹）；殿本约定是版框正方形，书层必须显式写 `stain_fit: false`。其他书没显式写只提示，重切后对一遍卷首大印页。
3. 产物目录 `seed_admit/` 与 `char_decide/` 并存（`char_decide` 是新名）：旧目录比新目录新说明还有人往旧名写，别按旧目录读。

命令只读；有 ✗ 退出码 1，先处理再重切。首次真数据跑未做，发现误报请改 `guji_manager/recut_precheck.py`。
