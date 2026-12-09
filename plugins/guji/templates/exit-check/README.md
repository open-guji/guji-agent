# 出口自判
`exit_check.py`：读 12 册整册包，出放行率/正文率/原因码分桶/col_exact，对照出口线，指出下一步修哪一桶；`--out exit.json` 直接喂 `templates/g1-health`。
col_exact 来自 T8（分层盲样 → AI 盲标 → blind_compare，容差 0.4 pitch，取 Wilson 下界），见 `templates/blind-cut`。
