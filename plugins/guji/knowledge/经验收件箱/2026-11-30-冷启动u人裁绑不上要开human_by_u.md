---
step: 4c
applies_to: 0.7.37
updated: 2026-11-30
source: 朱楓林集（98y6h42f41）书仓 实验记录/2026-11-30-换钉v0.10.1-列首尾-贴墨-人裁按u.md；cv #2205
---

# 冷启动、标注页的 u-only 人裁在现行包里绑不上，要在册配置开 human_by_u

## 现象

`guji-cv status` 收尾闸报「已定字却没出字」若干格；`feedback/bindings/<册>/pNNNN.json` 里这些格的 `~u` 事件全是 `status: unanchored`、`bound: null`。人裁的字在 char_decide 里被机器放成别的写法（宻→密、囘→回 之类）。

## 原因

冷启动标注页（char_card Artifact）写的人裁事件没有原图框，补 u 后的 `~u` 抄件只带 `anchor.u`；cv 0.10.0 及以前的绑定器不认 `anchor.u`，换包重切后就绑不上。

## 做法

已验证：cv ≥ 0.10.1，册配置写 `seed_admit.human_by_u: true`（char_decide 用旧名也认），从 char_decide 起重放。朱楓林集 1 册：人裁绑上 68→152 格，收尾闸 16→0，待审 502→488。

另：标注页的人裁要当天收进 open-guji-dataset（锚 u＋原图 bbox＋页图 sha），别只留在 Artifact 里。

## 涉及

- 小步号：4c（也影响 1f 冷启动）
- 哪本书：朱楓林集 98y6h42f41；史記同类 436 条
- 命令／版本：cv 0.10.1（#2205），guji-manager 0.7.37
