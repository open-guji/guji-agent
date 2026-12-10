---
step: 4e
applies_to: 0.7.104
updated: 2026-12-06
source: GM4 待审对账
---

# 待审对账（pending-settle）怎么定时跑（GM4 12-06）

**问题**：裁定事件进库后，中心库里条目（pending_items）仍 open，网站读时现算藏掉了，pending-stats 与网站数就对不上。要把 `guji pending-settle` 定时化，只关「格已有人裁/已放行落定事件」的条目。

**现有两处入口（都复用 `scripts/settle_step.py`：演练 → `--apply --sync` → 明细须等演练、写后重算为 0，不符报错不重试）**
- collect-all.yml 收单后「待审对账」步（manager #2009）：覆盖收单那五本（史記、朱楓林集、脉经、全唐文、殿本）。
- land-web 每轮落了新人裁事件的书当场对账（manager #2025）：只走 land-web 的册（殿本 1.x 等）不用等下一轮收单；没写新事件不对账（省中心库读量）；`LAND_WEB_SETTLE=0` 关。

**规矩**：写库窗口闸在命令里（殿本 :16–:21/:46–:51、全唐文 :45–:05，窗口内拒绝＝跳过下轮补）；逐书串行；撞车/500 不重试，下轮再来；复审格要裁定晚于复审开出才关。

**踩坑**：`pending-settle --json --pull` 的输出前面先有一个 db pull 的 JSON 对象，解析对账结果要取最后一个行首 `[` 的数组，不能 `find("[")`。
**没做**：对不在收单五本、也不走 land-web 的书，没有定时对账（有需要手动 `guji pending-settle -w <ws> --pull --apply --sync`）。
