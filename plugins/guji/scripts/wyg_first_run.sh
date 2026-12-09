#!/usr/bin/env bash
# 文渊阁册首跑一键脚本（WYG，2026-12-09；合并后汉书 12-06～12-09 与后二十史 12-07～12-09 的零散经验）
# 在书仓根执行：
#   bash wyg_first_run.sh <册号> prep        配置准备：组 wenyuange@N、册 cv_version、corpus 钉 b38（幂等）、db push；不交单
#   bash wyg_first_run.sh <册号> [check]     只检查并打印要交的命令（缺省）
#   bash wyg_first_run.sh <册号> submit      检查通过后交整册首跑单（任务库）
#   bash wyg_first_run.sh <册号> promote <job号>   单成功后：取包标签、标 main、db push、书仓经验记一行并推 main
# 环境：. /etc/guji_secrets.sh（令牌不写进仓）；GUJI_ACTOR、GUJI_JOBS_WHO 设自己的名字；guji 在 PATH 上。
# 可调：CV_TAG（缺省 v0.10.40）、MGR_MIN（缺省 0.7.114）、GROUP_VER（缺省 11）、BASE_VER（缺省 38）、PRIO（缺省 150；汉书类优先的单给 10）。
set -u
VOL="${1:?册号，如 01}"; MODE="${2:-check}"; JOB="${3:-}"
WS="$(pwd)"; BOOK_ID="$(basename "$WS" | cut -d- -f1)"; REPO="${GUJI_WS_REPO:-guji-workspace/$(basename "$WS")}"
CV="${CV_TAG:-v0.10.40}"; MGR="${MGR_MIN:-0.7.114}"; GV="${GROUP_VER:-11}"; BV="${BASE_VER:-38}"; PRIO="${PRIO:-150}"
DATA="/root/.guji-data/main/$BOOK_ID"; Y="$DATA/books/$VOL.yaml"
export GUJI_WORKSPACE="$WS" GUJI_ACTOR="${GUJI_ACTOR:-WYG}" GUJI_JOBS_WHO="${GUJI_JOBS_WHO:-${GUJI_ACTOR:-WYG}}"
ok(){ echo "✓ $*"; }; bad(){ echo "✗ $*"; FAIL=1; }; FAIL=0

pull(){  # db pull 会用中心库副本覆盖仓里 workspace.yaml（auto_backfill:false 会丢），拉完还原
  git checkout -q workspace.yaml 2>/dev/null; git pull -q --rebase origin main 2>/dev/null
  guji db pull -w "$WS" 2>&1 | tail -1; git checkout -q workspace.yaml 2>/dev/null; }

prep(){
  pull
  [ -f "$Y" ] || { echo "✗ 没有册 yaml：$Y（先 guji db pull；新册先登记）"; exit 1; }
  sed -i -E "s/wenyuange@[0-9]+/wenyuange@$GV/" "$DATA/config/book_defaults.yaml"      # 配置在中心库数据目录，不在 git 仓
  sed -i "s/^cv_version: .*/cv_version: \"${CV#v}\"/" "$Y"
  grep -q '^corpus:' "$Y" || sed -i "s/^cv_version: .*/&\ncorpus: 1/" "$Y"
  # 坑：corpus 号取不到时绝不能把 yaml 写成空 "corpus: "（12-09 明史/宋史六册因此跑出没有参校语料的包，白跑）
  if ! guji corpus verify --vol "$VOL" -w "$WS" 2>&1 | grep -q "\"base\": $BV"; then
    if [ -z "$(guji corpus list -w "$WS" 2>/dev/null | python3 -c 'import sys,json;print(len(json.load(sys.stdin)))' | grep -v '^0$')" ]; then
      echo "· 本书还没有书库语料：先建 v1（只含参校本），再钉"
      guji corpus build --note "文渊阁首跑：参校本" --base "$BV" -w "$WS" | tail -1; BVER=1
    else
      BVER=$(guji corpus list -w "$WS" | python3 -c 'import sys,json;print(max(x["version"] for x in json.load(sys.stdin)))')
    fi
    FN=$(grep -oE '^corpus: [0-9]+' "$Y" | grep -oE '[0-9]+' | head -1)
    OUT=$(guji corpus pin --vol "$VOL" --from-n "${FN:-1}" --global-ver "$BV" --book-ver "$BVER" -w "$WS" 2>&1); echo "$OUT" | tail -1
    N=$(echo "$OUT" | grep -oE 'corpus: [0-9]+' | grep -oE '[0-9]+' | tail -1)
    [ -n "$N" ] && sed -i -E "s/^corpus: .*/corpus: $N/" "$Y"      # 「三层版本与最新总号相同，不空升」时 N 为空：保持原号
  fi
  grep -qE '^corpus: [0-9]+' "$Y" || { echo "✗ 册 yaml corpus 号不是数字，停"; exit 1; }
  guji corpus verify --vol "$VOL" -w "$WS" 2>&1 | grep -E '"clean"|"base"' | tr -d '\n'; echo
  guji db push -w "$WS" 2>&1 | grep -E '"delete"|rror' | sort | uniq -c       # delete 必须 0
  git checkout -q workspace.yaml 2>/dev/null
}

check(){
echo "== 1 检查（经验：升钉后配置在中心库数据目录，不在 git 仓）"
grep -q "wenyuange@" "$DATA/config/book_defaults.yaml" && ok "组配置 $(grep -o 'wenyuange@[0-9]*' "$DATA/config/book_defaults.yaml" | head -1)" || bad "book_defaults 没有 groups: wenyuange@N（跑 prep）"
grep -q "cv_version: \"${CV#v}\"" "$Y" && ok "册 yaml cv_version=${CV#v}" || bad "册 yaml cv_version 不是 ${CV#v}（跑 prep）"
grep -qE "^corpus: [0-9]+" "$Y" && ok "corpus 已钉 $(grep '^corpus:' "$Y" | head -1)" || bad "corpus 号缺或为空（空号会让包没有参校语料）：跑 prep"
guji corpus verify --vol "$VOL" -w "$WS" 2>&1 | grep -q "\"base\": $BV" && ok "语料校验 base=b$BV" || bad "语料底库不是 b$BV（cv ≥0.10.36 需 b38，否则 glyph_match CorpusDrift）：跑 prep"
[ -f "$DATA/config/codepoints.yaml" ] && ok "有 codepoints.yaml" || echo "！ 缺 config/codepoints.yaml（异体码位 别→別 晩→晚 屛→屏 等按本书补；非阻塞）"
grep -q "page_kinds" "$Y" && ok "有 page_kinds" || echo "！ 没声明 page_kinds：卷首目录/职名短列页要 roster，表册要 table＋table_cols，书衣/校官职名整页跳过用 cover（册 01 必做；不声明则这些页全进待审）"
guji db status -w "$WS" 2>/dev/null | grep -q '"unpushed": \[\]' && ok "中心库无未推" || bad "有未推文件：guji db push -w ."
SP="$(dirname "$0")/submit_preflight.py"; [ -f "$SP" ] && python3 "$SP" --books "$VOL" --ws "$BOOK_ID" ${DATASET_REF:+--dataset-ref "$DATASET_REF"} 2>&1 | tail -6
}

CMD="guji job submit --kind rerun --book $VOL --book-id $BOOK_ID --cv $CV --manager-min $MGR --ws-repo $REPO --pipeline guji_default --pages all --override '{\"cv_version\":\"${CV#v}\"}' --env GUJI_ALLOW_NO_EVENTS=1 --priority $PRIO --why \"册$VOL 首跑 整册 cv${CV#v}\""

case "$MODE" in
  prep) prep; check;;
  check|submit)
    check
    echo "== 2 整册首跑（长跑走任务库，不要本机后台跑：会话重启会杀；不要 --from/--base；--pages all；manager≥$MGR 才领，避开旧 manager 的 glyph_near TypeError 钩子 bug）"
    echo "$CMD"
    [ "$FAIL" = 1 ] && { echo "有 ✗，先改再交单"; exit 1; }
    [ "$MODE" = submit ] && eval "$CMD" || echo "(干跑：用 submit 才提交)";;
  promote)
    [ -n "$JOB" ] || { echo "用法：promote <job号>"; exit 1; }
    pull
    LABEL=$(guji job show "$JOB" 2>&1 | grep -E "^  结果 pack" | awk '{print $3}')
    [ -n "$LABEL" ] || { echo "✗ 单 #$JOB 没有存包（未成功？）"; exit 1; }
    case "$LABEL" in *-c--*) echo "✗ 包标签含 c--（corpus 号为空），包没有参校语料，不标 main"; exit 1;; esac
    OUT=$(guji pipeline products pack promote "$VOL" --label "$LABEL" --why "$(basename "$WS") 册$VOL 任务库首跑 job$JOB cv$CV，按新书自动推进契约标main" -w "$WS" 2>&1); echo "$OUT" | tail -3
    RATE=$(echo "$OUT" | grep -oE "待审 [0-9]+ / [0-9]+ 格" | tail -1)
    guji db push -w "$WS" 2>&1 | grep -E '"delete"|rror' | sort | uniq -c; git checkout -q workspace.yaml 2>/dev/null
    mkdir -p 经验; echo "- $(date -u +%F) 册$VOL 任务库 #$JOB cv$CV 整册首跑 $RATE，已标 main、推库。" >> 经验/开书经验.md
    git add 经验/开书经验.md; git commit -qm "册$VOL 任务库首跑记录"; git pull -q --rebase origin main; git push -q origin HEAD:main && echo "PUSHED $LABEL $RATE";;
  *) echo "模式：prep | check | submit | promote <job号>"; exit 1;;
esac
