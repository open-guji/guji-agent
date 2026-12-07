---
step: 1c
applies_to: 0.7.x
updated: 2026-12-07
source: GM1 查全上古三代秦漢三國六朝文冷启动「稀有字模板首建 33 分钟」
---

# 稀有字模板（Step5-b embedding 索引）不用现建：`guji cache pull-rare-index` 几秒取回

## 现象
新书冷启动，`rare_candidates`／`align_ref` 第一次跑，本机没有 `emb_<key>.npz`，现建 4 万字约 33 分钟。

## 做法
1. `guji font fetch`、`guji model fetch`（要 `GUJI_DATA_TOKEN`，读令牌即可）。
2. `guji cache pull-rare-index --book <书>`（按这本书的字表；只拉向量包不落盘就不带 `--book`）。向量包 `emb-<版本>`（约 26 MB，R2 公开域名取）一次发布、各机按需拉，落成产线要的同一个 key，`_emb_index` 直接命中。12-07 实测 `--charset unicode-cjk-ab`（70,304 字）4 秒落盘。
3. 只认与本机**同规格**的包：模型、字体集、渲染代码（code_fp）、额外图源四样指纹全对上。对不上命令会明说「没有与本机同规格的向量包」并列出已发布版本；这时才用 `guji cache build-rare-index --book <书> --jobs 4` 现建（比单核快），或把 cv 升到与发布版同规格的版本。12-07 的 cv dev（0.10.36）与已发布的 `emb-807344bd145b` 同规格。
4. 精度缺省 int8；同一册在不同机器上候选逐位一致靠的是全队统一版本和精度。

## 提示
别等 `align_ref` 报错才发现没模板；开书脚本里把第 1、2 步放在 1c 之前。
