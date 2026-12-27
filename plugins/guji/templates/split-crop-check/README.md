# split-crop-check：文渊阁拆页裁字（版框上/下边被裁进字行）检测与重算（宋书线 12-27）

## 问题
文渊阁影印页是一页上下两开、每开左右两半叶（djvu 页 → 页序 a、b＝上开，c、d＝下开）。`tools/detect.py`（开书包）找版框时，个别开的版框横粗线没找准，拆页表 crop 把上开下边或下开上边裁进字行：末行（或首行）字被切在图边。宋书 25 册 5786 页里有 83 个半叶对（162 页，2.8%）；汉书未出版 20 册（3025 页）没有（页高都 ≥ 中位 95%）。切分算法修不了——字根本不在图里。**书未出版前换图没有副作用；出版后要走「换图页」流程（页表、书文、待审卡一起换）。**

## 什么时候做
新书开跑（1c 拆页登记后、第一轮整册跑之前）一步：先量页高、再扫粗线、修了再跑。已跑过的册：用 `seg audit` 的 tail_overrun／head 命中页对照。

## 先看一眼页高（秒出，不要 djvu）
`guji source show <书id> <册> --json` 存成 src<册>.json，页表里每页 `h`；同一册内 `h < 0.95×中位数`（且不是封面、双叶拼页）基本就是被裁短，宋书被裁短页高只有中位的 75–95%。汉书 20 册全部不触发。

## 完整检测（要 djvu 源件）
1. 取源件缓存：`guji source restore <书id> <册> -w <工作区> --dry-run`，djvu 会落在 `~/.cache/guji-source/rebuild/<sha>/<NNNN>.djvu`，同目录 `leaves.zip` 是各 djvu 页的 tif。要 `ddjvu`：`apt-get update && apt-get install -y djvulibre-bin`。**不要直连 Commons（429）。**
2. 每册页表：`guji source show <书id> <册> -w . --json > src<册>.json`。
3. 量粗线偏移（每个 djvu 文件一次，可多册）：
   `python3 resplit_check.py <NNNN.djvu> src01.json,src02.json,... out.tsv`
   四个量：top_bottom（上开下边相对中缝第一簇粗线起点，正常 20–100）、bot_top（下开上边相对第二簇起点，正常 −130–20）、top_top、bot_bottom（后两个只作参考）。
4. 出名单：`python3 resplit_report.py out.tsv`（按册中位数判，偏差 ≥100px；每册首页是封面不判）。汉书各册中位数与宋书同（60–72、−48）；个别册（汉书 06）版式不同、全册偏，按册中位数处理或不判。
5. 重算并出新图（只算被裁的边，不上传、不改页表）：
   `python3 resplit_fix.py <NNNN.djvu> <同目录 leaves.zip> all src01.json,... <outdir>`
   规则：上开下边 y1_new＝中缝第一簇起点×4＋70；下开上边 y0_new＝第二簇起点×4−48；crop 后转 RGB、PNG level 6，与页表原有页图字节一致（未改页的 sha 相同，已核）。看 outdir/fix.tsv（旧 crop→新 crop），抽 5–10 个叠旧图对比再换（宋书抽看全对）。
6. 换图：`do_replace.sh`（逐页 `guji source replace <书id> <册> <页序> <png> --why …`，每页发一版页表，约 13 秒/页；要正式令牌）。换完 `guji source pull`，**受影响页按页重跑**（`--pages` 页号，border_detect 起），传国内书影 `source cos-tier --upload`、补页面范围旁车 `source pagemeta`。

## 判据与坑
- 判裁短只看「页高偏小＋缺中缝粗线」两件，不凭单一偏移；偏移在 60–130px 的轻度命中多是影印页自然偏差，不用处理（汉书 26 册 8 个半叶对就是）。
- 上开上边、下开下边（页外沿）量不准，没当判据。
- 页 1（封面）、双叶拼页（宽 >2200）、unsplit 页不按框判。
- 宋书首页 115 类「双叶封面＋职名拼页」另按页型处理。
