# 字形库冷启动一条龙（SGW 全上古文 g2：自有库 689 例 → 17,482 例，整册放行 +5 点）
库里没有这本书的刻例是放行率的主瓶颈（切分稳了以后）。做法：用整册跑出的「对位一致」格自动扩库，闸住质量，再 snapshot 发布。
1. **跑整册**（云端，`job submit`，不用 `--from glyph_match` 接旧包，那会带旧切分，要头尾整跑做干净对照）。
2. **选格** `select_cells.py`：对位一致 + 不在排除表 + cov≥0.9 + 本库刻例少。排除表来自 guji-step2d-near-groups / GM4：A 同词异体、N 形近异字，一律剔。
3. **盲读闸** `gate.py` → 读图 → `compare.py`：≥100 格、确认错 ≤1%（SGW g2：150 格 0 确认错，入库）。**库里缺的字（刻例 0–3）风险最高**：SGW g3 首张 30 格 7 个不符，全是形近对（綬/綴、戍/成、諭/論…），cov 0.99 的也错——cov 不能当裁决依据。缺字的批要先做形近对聚类页（`templates/near-groups`）再按页裁入，闸没过不入。
4. **入库** `admit.py`（云端命令单；先 `--dry` 看过滤统计，过滤：格底/格顶被截、墨量不足、异体对）。写 confirm 事件(actor=model, source auto)并 admit，批名 `H-<g>-<日期>`，可按批撤销。
5. **发布**：`guji db push --with-glyph` → `guji glyph-db snapshot --pin N` → `guji glyph-db snapshot-upload --pin N --execute` → `guji glyph-db pin-verify --pin N`。
   - ⚠️ **upload 之前不要对 blob.open-guji.com 做任何 GET**（含 pin-verify、curl 探路）：404 会被边缘缓存 4 小时（max-age=14400），之后即使传完 verify 也报缺。HEAD 绕缓存会误导。已踩：需要 Cloudflare 按 URL 清缓存（找 GM2）。先 upload（dry-run 看清单，再 --execute），再 verify。
   - snapshot 前本地库必须与某个中心 rev 对得上（先 db push）。
6. **重跑**：册配置 `glyph_pin` 升到 N，12 册头尾整跑，对比放行率与原因码（用 `templates/exit-check`）。
7. **聚类抽查**（GM4 动态规则）：每个标签字的样本聚类，≥5 格不同形的小簇挂起；入库批可按批撤销。

## 与 12-12/13 新口径的关系

盲读闸只核「入库标签字是否与格图一致」，用于字形库准入；不是 AI 二选一放行，也不用于判混用字组（己已巳、日曰、戍戌、千干等按文意，归 3a）。混用字组格不进快审页。码位要真归一或暂归一时不自判，攒成一张卡问用户。
