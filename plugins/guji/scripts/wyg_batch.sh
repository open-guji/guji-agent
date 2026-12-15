#!/usr/bin/env bash
# 文渊阁整书批量包装（WYG，2026-12-10，第 0 波）：对一本书的多册循环调用 wyg_first_run.sh，一条命令交整书。
# 在书仓根执行：
#   bash wyg_batch.sh <模式> <册清单> [--max N]
#     模式：check | prep | submit | watch | roundcheck | promote
#     册清单：逗号分隔（01,02,05）或文件（每行一册号）；all＝读 册/ 对应的册 yaml 目录（$DATA/books/*.yaml）
#     --max N：同时在手的未完成单上限（仅 submit，缺省 16，GM2 12-10 建议 16–20、不要更大；靠 guji job ls 数；数不出就只按本次批量上限）
# 单号账本：经验/批量单号.tsv（册\t种类\t单号\t时间）；roundcheck/promote 从账本读各册最新整册单号，不用逐个抄。
#   submit --go 的预检（12-15 @19 事故后加，见 knowledge/2-自动化流程/批量交单前预检-语料与组配置对版.md）：
#     ①整批预检：先跑 manager 自带 guji job precheck --book-id（≥0.8.10，核语料钉／models 登记／用目标 cv 构造参数；job submit 本身也会再核），老版本退回 GROUP_MIN_CV 粗比；再每册跑 wyg_first_run check（册 yaml cv_version、corpus 钉到 b$BASE_VER 且 verify 干净、中心库无未推）＋组配置最低 cv 比对（GROUP_MIN_CV，见下）；任一册 ✗ 整批不交。--skip-preflight 可绕（要在回报里写明原因）。
#     ②先交 1 册（试跑册）等它过 prep 再交余下：每 60s 看一次 guji job show，最多 PILOT_WAIT 秒（缺省 600）；失败就停整批；超时没过 prep（排队未领）也停，默认不盲交，--no-pilot 才跳过。
#     ③交完后 WATCH_WAIT 秒（缺省 600）内每 60s 查本批各单，prep/glyph_match 同因失败 ≥2 册就大声告警，请按 job 撤整批（撤单命令用 guji job 现行写法）。单独看：bash wyg_batch.sh watch all。
#   环境：GROUP_MIN_CV="19:v0.11.5"（组配置版本:该版本要求的最低 cv tag；组升级时发起方写进组版本说明，没写先问 CV3）。设了才比：册配置的组版本 ≥ 该组号而 CV_TAG 低于最低 cv（按 vX.Y.Z 数字比）就拒交。
# 缺省是干跑：只有 submit/roundcheck/promote 加 --go 才真动手（check/prep 本来就不交单）。
# 单册失败不停整批：汇总在末尾，失败册号列出来，由会话看原因。不绕权限拦截。
set -u
MODE="${1:?模式 check|prep|submit|roundcheck|promote}"; LIST="${2:?册清单}"; shift 2
MAX=16; GO=0; PREFLIGHT=1; PILOT=1; PILOT_WAIT="${PILOT_WAIT:-600}"; WATCH_WAIT="${WATCH_WAIT:-600}"
while [ $# -gt 0 ]; do case "$1" in --max) MAX="$2"; shift 2;; --go) GO=1; shift;; --skip-preflight) PREFLIGHT=0; shift;; --no-pilot) PILOT=0; shift;; *) echo "未知参数 $1"; exit 1;; esac; done
HERE="$(cd "$(dirname "$0")" && pwd)"; ONE="$HERE/wyg_first_run.sh"; WS="$(pwd)"
BOOK_ID="$(basename "$WS" | cut -d- -f1)"; LEDGER="经验/批量单号.tsv"; mkdir -p 经验; touch "$LEDGER"
if [ -f "$LIST" ]; then VOLS=$(grep -v '^\s*#' "$LIST" | awk 'NF{print $1}'); 
elif [ "$LIST" = all ]; then VOLS=$(ls /root/.guji-data/main/$BOOK_ID/books/*.yaml 2>/dev/null | xargs -n1 basename | sed 's/\.yaml$//')
else VOLS=$(echo "$LIST" | tr ',' ' ' | tr -s ' ' '\n'); fi
[ -n "$VOLS" ] || { echo "册清单为空"; exit 1; }
# ---- 预检/试跑/观察 helpers（12-15）----
verkey(){ echo "$1" | sed 's/^v//' | awk -F. '{printf "%05d%05d%05d",$1,$2,$3}'; }
job_state(){  # 打印 ok|fail|wait|unknown + 原因片段；guji job show 输出格式随版本变，认不出就 unknown（不当作通过）
  local T; T=$(guji job show "$1" 2>&1 | head -60)
  if echo "$T" | grep -qiE "failed|失败"; then echo "fail $(echo "$T" | grep -iE 'prep|glyph_match|CorpusDrift|找不到|error|rror' | head -1 | tr -s ' ' | cut -c1-120)"
  elif echo "$T" | grep -qiE "succeeded|成功|已存包|glyph_match.*(完成|done)"; then echo "ok"
  elif echo "$T" | grep -qiE "running|运行|执行中|glyph_match"; then echo "ok-past-prep"
  elif echo "$T" | grep -qiE "queued|pending|排队|待领"; then echo "wait"
  else echo "unknown"; fi; }
group_min_cv_check(){  # GROUP_MIN_CV="19:v0.11.5"
  [ -n "${GROUP_MIN_CV:-}" ] || { echo "！ 没设 GROUP_MIN_CV，组配置最低 cv 未比对（组升级说明里有最低 cv 就设上；没有先问 CV3）"; return 0; }
  local G="${GROUP_MIN_CV%%:*}" M="${GROUP_MIN_CV#*:}" CURG="${GROUP_VER:-15}"
  if [ "$CURG" -ge "$G" ] && [ "$(verkey "${CV_TAG:-v0.10.50}")" \< "$(verkey "$M")" ]; then
    echo "✗ 组配置 wenyuange@$CURG ≥ @$G，要求 cv ≥ $M，而 CV_TAG=${CV_TAG:-v0.10.50}：先把 CV_TAG 提到 $M（册 yaml cv_version 一并改，prep 会改）"; return 1; fi
  echo "✓ 组配置 @$CURG 与 cv ${CV_TAG:-v0.10.50} 对版（要求 @$G→≥$M）"; }
watch_jobs(){  # 参数：单号...；看 prep/glyph_match 同因失败
  local end=$(( $(date +%s) + WATCH_WAIT )) FAILN=0 REASON=""
  while :; do
    FAILN=0; REASON=""; PEND=0
    for J in "$@"; do R=$(job_state "$J"); case "$R" in fail*) FAILN=$((FAILN+1)); REASON="${R#fail }";; wait|unknown) PEND=$((PEND+1));; esac; done
    if [ "$FAILN" -ge 2 ]; then echo "🚨 本批已有 $FAILN 单失败，原因：${REASON:-（见 guji job show）}。不要等排队：按单号撤整批并回头对版。"; return 1; fi
    [ "$PEND" -eq 0 ] && { echo "· 本批单都已越过排队（失败 $FAILN）"; return 0; }
    [ "$(date +%s)" -ge "$end" ] && { echo "· 观察 ${WATCH_WAIT}s 到：失败 $FAILN，仍排队/未识别状态 $PEND 单；稍后 bash wyg_batch.sh watch all 再看"; return 0; }
    sleep 60
  done; }
last_job(){ awk -F'\t' -v v="$1" -v k="$2" '$1==v && $2==k {j=$3} END{print j}' "$LEDGER"; }
FAILED=(); DONE=0; N=0; SUBMITTED=()
if [ "$MODE" = watch ]; then
  for V in $VOLS; do J=$(last_job "$V" submit); [ -n "$J" ] && SUBMITTED+=("$J"); done
  [ ${#SUBMITTED[@]} -gt 0 ] || { echo "账本里没有可看的单"; exit 0; }
  watch_jobs "${SUBMITTED[@]}"; exit 0
fi
if [ "$MODE" = submit ] && [ "$GO" = 1 ] && [ "$PREFLIGHT" = 1 ]; then
  echo "== 整批预检（任一册 ✗ 整批不交；--skip-preflight 可绕）"
  PF=0
  if guji job precheck --help 2>&1 | grep -q -- --book-id; then     # manager ≥0.8.10 自带对版预检（语料钉、models 登记、用目标 cv 构造参数）
    CSV=$(echo $VOLS | tr ' ' ','); PO=$(guji job precheck --books "$CSV" --book-id "$BOOK_ID" --cv "${CV_TAG:-v0.10.50}" 2>&1) || { PF=1; echo "✗ manager 对版预检未过："; echo "$PO" | tail -15; }
  else group_min_cv_check || PF=1; echo "！ manager < 0.8.10 没有自带对版预检，只用了 GROUP_MIN_CV 粗比"; fi
  for V in $VOLS; do bash "$ONE" "$V" check >/tmp/wyg_pf_$V.log 2>&1 || { PF=1; echo "✗ 册 $V 预检未过："; grep -E '^✗' /tmp/wyg_pf_$V.log | head -4; }; done
  [ "$PF" = 0 ] || { echo "预检未过，整批未交。先改（prep／提 CV_TAG／对版），再重跑 submit --go。"; exit 1; }
  echo "✓ 预检全过"
fi
PILOT_DONE=0
for V in $VOLS; do
  N=$((N+1))
  case "$MODE" in
    check|prep) bash "$ONE" "$V" "$MODE" || FAILED+=("$V");;
    submit)
      [ "$GO" = 1 ] || { bash "$ONE" "$V" check | tail -4 || true; echo "(干跑：加 --go 才交 $V)"; continue; }
      [ "$DONE" -ge "$MAX" ] && { echo "· 本批已交 $DONE 单达上限 --max $MAX，余下册下一批：$V …"; break; }
      bash "$ONE" "$V" prep >/dev/null 2>&1 || true
      OUT=$(bash "$ONE" "$V" submit 2>&1); echo "$OUT" | tail -3
      JOB=$(echo "$OUT" | grep -oE '(job|单|#)[ #]*[0-9]{4,6}' | grep -oE '[0-9]{4,6}' | tail -1)
      if [ -n "$JOB" ]; then printf '%s\tsubmit\t%s\t%s\n' "$V" "$JOB" "$(date -u +%FT%TZ)" >> "$LEDGER"; DONE=$((DONE+1)); SUBMITTED+=("$JOB")
        if [ "$PILOT" = 1 ] && [ "$PILOT_DONE" = 0 ]; then PILOT_DONE=1
          echo "== 试跑册 $V（#$JOB）：等它过 prep 再交余下（最多 ${PILOT_WAIT}s；--no-pilot 跳过）"
          T0=$(date +%s); PR=wait
          while [ $(( $(date +%s) - T0 )) -lt "$PILOT_WAIT" ]; do PR=$(job_state "$JOB"); case "$PR" in fail*|ok*) break;; esac; sleep 60; done
          case "$PR" in ok*) echo "✓ 试跑册已越过 prep，继续交余下";; fail*) echo "🚨 试跑册失败：${PR#fail }。整批停；撤 #$JOB 并对版后再交。"; break;; *) echo "· ${PILOT_WAIT}s 内试跑册仍未过 prep（排队/状态认不出：$PR）。为免整批白排队，余下册不交；等它过了再 submit --go（账本已记，已交册会被跳过前请自行从清单去掉）。"; break;; esac
        fi
      else FAILED+=("$V"); fi;;
    roundcheck|promote)
      J=$(last_job "$V" submit); [ -n "$J" ] || { echo "· 册 $V 账本里没有整册单，跳过"; FAILED+=("$V"); continue; }
      [ "$GO" = 1 ] || { echo "(干跑：$V 将对 #$J 做 $MODE)"; continue; }
      if [ "$MODE" = roundcheck ]; then
        OUT=$(bash "$ONE" "$V" roundcheck "$J" 2>&1); echo "$OUT" | tail -2
        RC=$(echo "$OUT" | grep -oE '[0-9]{4,6}' | tail -1); [ -n "$RC" ] && printf '%s\troundcheck\t%s\t%s\n' "$V" "$RC" "$(date -u +%FT%TZ)" >> "$LEDGER" || FAILED+=("$V")
      else
        bash "$ONE" "$V" promote "$J" "$(last_job "$V" roundcheck)" || FAILED+=("$V")
      fi;;
    *) echo "模式：check | prep | submit | watch | roundcheck | promote"; exit 1;;
  esac
done
[ "$MODE" = submit ] && [ "$GO" = 1 ] && [ ${#SUBMITTED[@]} -gt 0 ] && { echo "== 交后观察（${WATCH_WAIT}s 内看 prep／glyph_match 状态）"; watch_jobs "${SUBMITTED[@]}" || true; }
echo "== 批量 $MODE：共 $N 册，失败/跳过 ${#FAILED[@]}：${FAILED[*]:-无}"
[ "$MODE" = submit ] && [ "$GO" = 1 ] && { git add "$LEDGER" 2>/dev/null; git commit -qm "批量单号账本" 2>/dev/null; git pull -q --rebase origin main 2>/dev/null; git push -q origin HEAD:main 2>/dev/null; }
exit 0
