#!/usr/bin/env bash
# 文渊阁整书批量包装（WYG，2026-12-10，第 0 波）：对一本书的多册循环调用 wyg_first_run.sh，一条命令交整书。
# 在书仓根执行：
#   bash wyg_batch.sh <模式> <册清单> [--max N]
#     模式：check | prep | submit | roundcheck | promote
#     册清单：逗号分隔（01,02,05）或文件（每行一册号）；all＝读 册/ 对应的册 yaml 目录（$DATA/books/*.yaml）
#     --max N：同时在手的未完成单上限（仅 submit，缺省 16，GM2 12-10 建议 16–20、不要更大；靠 guji job ls 数；数不出就只按本次批量上限）
# 单号账本：经验/批量单号.tsv（册\t种类\t单号\t时间）；roundcheck/promote 从账本读各册最新整册单号，不用逐个抄。
# 缺省是干跑：只有 submit/roundcheck/promote 加 --go 才真动手（check/prep 本来就不交单）。
# 单册失败不停整批：汇总在末尾，失败册号列出来，由会话看原因。不绕权限拦截。
set -u
MODE="${1:?模式 check|prep|submit|roundcheck|promote}"; LIST="${2:?册清单}"; shift 2
MAX=16; GO=0
while [ $# -gt 0 ]; do case "$1" in --max) MAX="$2"; shift 2;; --go) GO=1; shift;; *) echo "未知参数 $1"; exit 1;; esac; done
HERE="$(cd "$(dirname "$0")" && pwd)"; ONE="$HERE/wyg_first_run.sh"; WS="$(pwd)"
BOOK_ID="$(basename "$WS" | cut -d- -f1)"; LEDGER="经验/批量单号.tsv"; mkdir -p 经验; touch "$LEDGER"
if [ -f "$LIST" ]; then VOLS=$(grep -v '^\s*#' "$LIST" | awk 'NF{print $1}'); 
elif [ "$LIST" = all ]; then VOLS=$(ls /root/.guji-data/main/$BOOK_ID/books/*.yaml 2>/dev/null | xargs -n1 basename | sed 's/\.yaml$//')
else VOLS=$(echo "$LIST" | tr ',' ' ' | tr -s ' ' '\n'); fi
[ -n "$VOLS" ] || { echo "册清单为空"; exit 1; }
last_job(){ awk -F'\t' -v v="$1" -v k="$2" '$1==v && $2==k {j=$3} END{print j}' "$LEDGER"; }
FAILED=(); DONE=0; N=0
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
      if [ -n "$JOB" ]; then printf '%s\tsubmit\t%s\t%s\n' "$V" "$JOB" "$(date -u +%FT%TZ)" >> "$LEDGER"; DONE=$((DONE+1)); else FAILED+=("$V"); fi;;
    roundcheck|promote)
      J=$(last_job "$V" submit); [ -n "$J" ] || { echo "· 册 $V 账本里没有整册单，跳过"; FAILED+=("$V"); continue; }
      [ "$GO" = 1 ] || { echo "(干跑：$V 将对 #$J 做 $MODE)"; continue; }
      if [ "$MODE" = roundcheck ]; then
        OUT=$(bash "$ONE" "$V" roundcheck "$J" 2>&1); echo "$OUT" | tail -2
        RC=$(echo "$OUT" | grep -oE '[0-9]{4,6}' | tail -1); [ -n "$RC" ] && printf '%s\troundcheck\t%s\t%s\n' "$V" "$RC" "$(date -u +%FT%TZ)" >> "$LEDGER" || FAILED+=("$V")
      else
        bash "$ONE" "$V" promote "$J" "$(last_job "$V" roundcheck)" || FAILED+=("$V")
      fi;;
    *) echo "模式：check | prep | submit | roundcheck | promote"; exit 1;;
  esac
done
echo "== 批量 $MODE：共 $N 册，失败/跳过 ${#FAILED[@]}：${FAILED[*]:-无}"
[ "$MODE" = submit ] && [ "$GO" = 1 ] && { git add "$LEDGER" 2>/dev/null; git commit -qm "批量单号账本" 2>/dev/null; git pull -q --rebase origin main 2>/dev/null; git push -q origin HEAD:main 2>/dev/null; }
exit 0
