# cluster-judge：整簇判页

做法、口径、落库见 [整簇判页-形近字与异体字](../../knowledge/4-反馈迭代/整簇判页-形近字与异体字.md)。

| 文件 | 用途 |
|---|---|
| `build.py` | 读格表 → 按书、按字对聚类 → 出 `index.html`＋`页数据.json` |
| `tpl.html` | 页面模板（artifact，需要 `db` 能力，集合 `cluster_judge`，文档 id＝gid） |
| `check_cluster.py` | 读回点选 → 可落清单（只读） |

```bash
python3 build.py 格表.tsv --title "异体整簇判：史記五对" --page-id sj-yiti-1 --out out \
    --model <cv>/models/glyph_sim_wyg/model.pt --samples 样图/
# 把 out/index.html 发成 artifact（capabilities {db:{}}）；页数据.json 留着读回用，别发进页面（含对照格答案）
python3 check_cluster.py 点选导出.json out/页数据.json <决定表目录…> --none-out 都不是看不清.tsv > 可落清单.tsv   # --none-out 必带：写人裁时交 from-artifact --none-tsv（见整簇判页文档末节）
```

`--exclude 人裁名单.tsv`：已有逐格人裁的格先剔掉再出页（对照格／复点已取消（用户 12-24），ctrl 列不再起作用）。整簇「看不清」按钮：点后整簇不按任何字算。

格表列见 `python3 build.py -h`。`pair` 一行只放两个候选字；三个以上的字族走 [shape-family](../shape-family/README.md)。
每个 `page-id` 对应一个页面；换了格或重新聚类就换 `page-id`、发新页，别覆盖用户点过的页。
