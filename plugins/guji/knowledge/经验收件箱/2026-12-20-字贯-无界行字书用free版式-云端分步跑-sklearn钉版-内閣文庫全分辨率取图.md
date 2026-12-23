---
step: 1b, 2b
applies_to: 0.8.x
updated: 2026-12-20
source: 字贯（内閣文庫経048-0003）开书
date: 2026-12-20
from: 字贯（993dm79nup，内閣文庫経048-0003）开书
status: 待提炼
---

# 字贯开书带出的四条跨书经验

1. **无界行的字书（大字头夹双行小注）用 `layout: free`，不要走格网**。册 yaml：`layout: free`＋`layout_hints: {1-N: {blocks: [{cols: 8, pitch: 242, fmt: mixed}, {kind: skip}]}}`＋`params.block_detect: {banxin: odd_right, banxin_max: 320}`＋`cell_shrink.inner_frame_cut: false`（四周单边框）。pitch 给大列距（一大列＝两行小注），不给会自估成单行。缺 `layout: free` 时缺省走格网，整页只切出一列。整册跑完先统计每页列数，非预期列数的页逐类处理：正文页多认出框下纸边第 3 块的，页级 hints 加第三块 skip，重跑即恢复；封面、色卡、封底 skip。康熙字典的 `column_grid/col_pitch/row_segment.big_head` 是格网专用，无界行书不能照搬。
2. **云端无 paddleocr**：`guji pipeline guji_default@free … --allow-missing-deps`，且整链会在 line_ocr 停，要分步：`--from block_detect --to column_trace`、`--from cell_cut --to cell_cut`、`--from free_to_cells --to cell_shrink`。每批前台跑并带续跑标记（单次 ≤9.5 分钟）。
3. **云端 `char_decide` 报 ShadowModelError（模型 sklearn 1.9.1，当前 1.10.0）**：`uv pip install --python /opt/guji-venv/bin/python scikit-learn==1.9.1`。
4. **公文書館全分辨率取图**：IIIF `full/max` 只给半分辨率（3000×2100）；全分辨率 JPEG2000 走 `POST /contentDownload/<item>?type=imageJp2`（表单 `cid=da12/C…` 取自 IIIF 清单图片路径，匿名可用，每次 ≤100 页，返回 zip）。img2pdf 嵌 6000×4200 JP2 极慢，自写 PDF 写入器（`/JPXDecode` 直接嵌入）几秒一册且逐字节确定。云端出口被 Wikimedia 全局封禁（读偶尔通、写不了），Commons 上传必须在用户机用 pywikibot；云端登记 Commons 册用 `source commons --djvu <本地PDF> --commons-json <手拼 imageinfo>`，`--src-sizes` 与 `--ws --book` 缺一不可。
5. **任务库执行机没装 Paddle**：自由版式整链交单（`--pipeline guji_default@free`）在执行机报「本机缺依赖，拒跑：没装 paddleocr」（字贯 12-20 两单）。目前只能在云端沙箱分步跑。
6. **无参校本、本书字形库空时，`context` 和 `group_flow` 通道成批错放**：字贯两册抽 context 放行 80 格错约 22 格（叶→卟、月→丌、民→氐、二→三、框线→丁/一），group_flow 抽 80 格错十来格（于↔子、入→八、横线→一）。`decide_gate` 每页报 `unanchored_ref_admit` 就是这个信号，别当噪音。做法：册配置 `page_kinds.no_ref` 覆盖全册，`seed_admit.no_ref_params` 加 `use_context: false, group_flow: []`，放行降到只剩 ○，靠 AI 预判＋快审冷启动字形库。
7. **AI 预判按库首选字归组时，首选是生僻字会被顺着认**：字贯「于」在康熙库里首选「亍」，AI 两轮都说 ok，28 格「于」以「亍」入库，接着 match_solo 把更多「于」放成「亍」。归组键是生僻字（不在常用 3500 字里）的组，要么不给首选直接问「这是什么字」，要么与形近常用字并列让 AI 二选一。补救：对这些格写一条 AI 级 confirm 新字，`glyphdb_admit` 会改标（报 `updated`）。
8. **单横类字（一、二、丁）机器放行要带上下文复核**：字贯两册 match_solo/iron 放行的 一/丁 505 格，AI 看整列（同列前后各 4 格、1 倍原图、红框）判 18% 不是字：三/二/其他字的上一横被切成单格、书名线、框线。单格紧框图看不出来，必须看列。
9. **无金标需要时不出人审页**：AI 拿不准的单字格不新出 artifact，先 AI 带上下文再判一轮（level=ai），剩下的留网站待审；只有针对特定问题做金标才出页（用户 12-15 规矩）。字贯第三轮 726 格 AI 有把握 630（抽 40 错 1–2），只剩约 100 格留待审。
10. **`review-pages char ingest --level ai` 入的刻例，库里来路记成 human**：之后 `glyph-db ai-audit` 把它当人裁来路，AI 级只能「撤库保留字」且要求最后一条人裁是这个字，常常撤不了。AI 入库前要更严（抽查、排除生僻首选、看上下文）。
11. **书名框顶边线被切成「一」（CV2 判据）**：横条高 <0.3 字身、紧贴下一格字顶（间距 <0.15 字身）＝书名框／分段线顶边；真「一」离下一字 ≥0.3 字身。AI 看整列也会把它认成「一」（字贯 349 格 sure 里 26 格），要配这条几何判据。cv dev 942ef031 起 `cell_cut.flat_fix`（缺省关）在切分时丢线、并回被拆的「三」。
