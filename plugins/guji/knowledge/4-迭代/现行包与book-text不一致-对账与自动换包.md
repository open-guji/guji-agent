---
step: 4a
applies_to: all
updated: 2026-12-31
source: 原页未写出处，2026-12-31 补文首字段
name: 现行包与book-text不一致-对账与自动换包
description: ★main 包没落进 book-text（框停在旧包）的成因、swap main-audit 用法、标 main 后自动换包、land-web 旧包单票不落
---
# 现行 main 包没落进 book-text（12-20 史記 30 册，12-21 根治）

- **事故**：史記 30 册 11-30 标了新 main 包（重切第 2 页，2:7:9/10/11 切成 第/十/六），但 book-text 的 30.cord.json 一直是旧包的框（producers.cv.rev 42989a9b 那版）。12-05 旧单（截断图）上的 seg_defect=第 票 12-20 被 land-web 落成「第」，篇题成了「第第六」。
- **成因**：`promote`（标 main）后钩子 `online_lists.follow_main` 只做 `guji land --apply`（对账网站条目、推库、发站），**不碰 book-text 的 cord**；写 book-text 要 `GUJI_AUTO_LAND_TEXT=1`，且那条只改字、不换框；册挂标点／实体层时换框要走 `guji swap book-text`（按格级对照表挪标点专名），从来没人自动跑。史記各册都挂层，11-30 后没人手动 swap；12-20 别的会话只换了 01/04/18/34/37/42。
- **查法（只读）**：`guji swap main-audit -w <工作区> --book-text <检出> --text-id <书ID> --books 01-42`。逐页比 book-text cord 每页 `producers.cv.products_sha`（border_detect／row_segment／cell_shrink）与 ★main 包同页文件的 sha256；列不一致册、页、页上格数，写 `<工作区>/reports/_main_audit.tsv`。退出码 1＝有不一致。sha 不同＝这页的框与包不是同一份（不一定格号变）；格号变了的格数看 `guji land <册> --text` 报的「格号与 book-text 不同 N 格」。
- **修法**：`guji land <册> -w . --text-id <书ID> --book-text <检出> --text --no-pull`（只读，出 `reports/<册>/_land/export`）→ `guji swap book-text --books <册> -w . --book-text <检出> --text-id <书ID> --export reports/<册>/_land/export --provenance GUJI-xxx --push`。一条命令版：`guji swap main-audit … --fix-text`（0.x 册自动做，1.x 只报）。
- **自动化（manager dev 4df93b0）**：标 main 后钩子 land 对账完，自动核 book-text 与 main 包是否同一切分，不同就换包推 dev（`GUJI_AUTO_SWAP_TEXT=0` 关；1.x 不自动）；条目已对到 main 的册也照核。换不了的（守卫停、1.x）写 `reports/<册>/_land/text_gap.json`、打 ⚠、follow_main 退出码 5。
- **land-web 守卫（同版）**：①票的 u 已在身份账退役（into／gone，不在现行 map）→ 不落、转人审；②切分档（cut／jiazhu／main）票所见格号≠book-text 现行该 u 的格号 → 不落。字档（char）按 u 认格，同框改号不拦。理由进 `留给collect.tsv`。
- **换包守卫两处放宽（booktext.py）**：①受保护的人裁格被判「删」，但相邻旧格（同页同列行号±1）改号成的新格正是这个人裁字（重切把字的框挪到邻格位置，史記 30:2:7:10「十」）→ 人裁跟字走，不报账不平；②after 标点的校验字仍在旧格号上（整列框平移一格，如 30:2:7:11 六、42:43:4:10 及）→ 标点锚不变、u 刷成旧格号上现行格（30:2:7:11 六后的断段）。
- **仍会拦、要人看**：人裁字与新包字冲突（如殿本以外 史記 04：10:2:18a/19a 人裁「垣」、新包 unk「无法识别」）——保人裁还是跟新包是书线的判断，swap 停在 guard-stop，不替人定。
- **注意**：重切后身份账里旧 u 退役（30 册 u70 into u69），按旧 u 写的人裁事件不再绑活格；活格要保护就对新 u 补人裁。手改 book-text 的格必须同时写覆盖人裁（见 手改格与旧网站票回落-land-web守卫）。
- 建议：每日全量档后跑一次 main-audit（只读，几分钟一书，取包 steps 只取三步），有不一致就 `--fix-text`。
- **码位归一与换包：比日期定去留（2026-12-22，QTW 与总管定）**：换包／收单写字时按书的 `config/codepoints.yaml` 归一（`guji_manager/codepoint_canon.canon_release`），但人裁字与口径比日期——人裁**晚于**该口径的码位页确认的，不动；**早于**口径的，随口径走。例：全唐文「陰→隂」第五张码位页 11-05 点「统一」，11-13 之后逐格点的人裁「陰」保留。拆判字组（cv `groups.registry.SHAPE_GROUPS`，如 侯候𠉀𠋫俟）和「暂不归一」清单（`tools/dianjiao/canon_hold/暂不归一.tsv`）里的对一律原样。cv 读不到时必须报错、不归一，不得静默当不豁免（12-22 候→𠋫 事故）。
- **book-text 的 u 比账多（手改/退回后补账，2026-12-22）**：退回换包或手补格新编的 u 若不在中心库 `feedback/uid/<册>.jsonl`，`uid advance` 不会登（产物 cells_sha 没变＝skipped；`--force` 会另发新号、不按 book-text 认领，还会拆页内别的格）。用 `guji uid adopt-book-text`（manager dev 5ab34c4）把 book-text 已发的号认领进账，写后核：账 u 最大值 ≥ book-text 的 u_max、u_retired 都有 lineage、lost=0。后汉书 01 退回（a951b261a5）即这样补的。
- **恢复换包的条件（2026-12-22，GM2 定，取代上一版写法）**：全书换包暂缓（`GUJI_SWAP_HOLD` 缺省 `*`）。解除须齐：①下一版 manager（v0.8.77 前后）发出，含「整理本对得上字就一律拦」、canon、page_leak；②后汉书 01:168:7、01:182:6 两例在真包上被拦住；③汉书那 133 格单画字看完；④由 GM2 宣布，按书逐个放开，康熙在第一批，汉书、后汉书、三国志排最后。放开前先干跑、CV0 点头照旧。急用可对单册手动加 `--waive-hold`，但要先告诉 GM2。
- **身份账未补的册（2026-12-22，CV0 提）**：全唐文 036、朱楓林集 1 册的字格身份账还没补（GM2 推账在等用户批准）。补上之前这两册不换包、不派重放单，码位归一也先跳过 036。放开换包时别漏。
- **换包放开的条件（CV0 定，2026-12-22）**：
  1. **三史**（汉书、后汉书、三国志）：cv v0.12.13 已发但还没派单；要等三档待审量估算、由用户定用哪一档，之前不换包；届时只换可直接升的 73 册，漏列的册（见 ai-team domain/CV/CV0/三史包版本-v0.12.13升钉前-1222.md 末节）漏列页修好前不换。
  2. **字变清单判定标准**：新旧包按位置或 u 对，不按格号。一册同时满足才换：a. 已放行的字没有被删，单画字（一、丨、丶等）逐个核；b. 没有登记过的异体对互换，也没有把刻形换成整理本字；c. 人裁和人钉的字 0 改动、0 掉绑；d. 其余字变逐个看列图，新字对才算过，看不准的退待审、不放行。有一条不满足，这册就不换。
  3. **非三史**可以先走，不用逐册等 CV0 点头：干跑清单满足上面四条，就按册手动换，清单和列图留档。例外：全唐文 036、朱楓林集要等 GM2 的身份账经用户批准、推上中心库之后；殿本由 ZM 定；康熙先确认干跑用的 cv 版本就是现钉的版本，不为换包升版。
  4. 自动换包仍全书暂停，等手动换过的头几册核对无误再谈。
  5. 18:00–06:00 PST 只干跑，06:00 以后再写；出过 v0.1 的册不为换包重跑；用 manager v0.8.80 起的版本。
- **2026-12-24 起（CV4 通知）：换包和落字（land-web 等）一律用 manager ≥0.8.132（main db9c7bfd，含「保现字」门）**，取代上面各处更低的版本要求；没升到的不换包、不落字。
