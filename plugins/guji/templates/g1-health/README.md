# G1 体检页模板
`exit-check/exit_check.py` → `exit.json` → `make_g1.py` → 自包含 HTML（无外链、浅深色自适应）→ 作为 Artifact 发给用户（发布前读 artifacts 的 guide）。
内容：三项出口线磁贴（整册放行/正文放行/col_exact）、各册表、未放行原因码与下一步、人审页清单（可带图）、给用户的话、待决问题。
触发：正文到 95% 且 col_exact≥0.95 时出；未到不出，先按 exit_check 的「下一步」修。
