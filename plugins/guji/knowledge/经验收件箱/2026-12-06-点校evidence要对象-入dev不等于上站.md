---
step: 2d, 4a
applies_to: all
updated: 2026-12-06
source: 脉经第2册 v0.1 前后（MJ）
---

# 两个跨书的坑：点校 evidence 要对象；入了 dev 不等于上站

## 1. `guji land` 点校 notes 的 evidence 必须是 {url, quote, source_kind}
- 现象：notes trace 里 evidence 写成裸字符串，`guji land` 在 `dian_trace._refs` 崩（AttributeError）。manager #1937（0.7.99）已让它不崩，但格式仍应是对象。
- 做法：写 notes 时每条 evidence 一个对象：url、quote、source_kind；没有出处就不写 evidence，别塞字符串。

## 2. 书的文本入了 book-text dev，不等于网站有书影
- 现象：站上待审卡全是「没有页图」，页面取 iiif/<书>/<册>/manifest.json 404。
- 根因：新册的 char/cord/index 只在 dev，未合 main，Data publish 读不到 cord（cord 带 canvas 和每格 box）。
- 做法：出 v0.1 后，读回 book-text main 含该册 char/cord/index，再让 Web 发 Data publish，并用无头浏览器在站上抽一格确认有书影和红框，才报「已上站」。
