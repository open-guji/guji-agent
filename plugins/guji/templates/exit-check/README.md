# 出口自判
`exit_check.py`：读 12 册整册包，出放行率/正文率/原因码分桶/col_exact，对照出口线，指出下一步修哪一桶；`--out exit.json` 直接喂 `templates/g1-health`。
col_exact 来自 T8（分层盲样 → AI 盲标 → blind_compare，容差 0.4 pitch，取 Wilson 下界），见 `templates/blind-cut`。

## 特殊页型（12-10）
`--special '铭文=003:29,30;图版=005:7'`：这些页单列放行率，不并入正文率（如金石铭文页：无常规版框、满页夹注、库无字形，走无参照/AI 级看图）。筛法：放行<50% 且 >100 格的页，看图定型。SGW 003 例：正文 84.4%→87.4%，铭文 9 页 1978 格放行 31.0%。
