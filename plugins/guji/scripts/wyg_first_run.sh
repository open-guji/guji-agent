#!/usr/bin/env bash
# 文渊阁册首跑一键脚本（WYG，2026-12-09；合并后汉书 12-06～12-09 与后二十史 12-07～12-09 的零散经验）
# 在书仓根执行：
#   bash wyg_first_run.sh <册号> prep        配置准备：组 wenyuange@N、册 cv_version、corpus 钉 b38（幂等）、db push；不交单
#   bash wyg_first_run.sh <册号> [check]     只检查并打印要交的命令（缺省）
#   bash wyg_first_run.sh <册号> submit      检查通过后交整册首跑单（任务库）
#   bash wyg_first_run.sh <册号> pagekinds [--write-all [--exclude 页…]]   页型探测（首跑前）：本机只算 border_detect，pagekinds-detect 出建议＋联系表；缺省只自动写高信心页，低信心页会话自己看联系表再 --write-all／--exclude（流程见 knowledge/1-新书启动/页型探测与联系表确认.md）；写的是本机册 yaml，之后照常 db push
#   bash wyg_first_run.sh <册号> pins        切分钉位自检：seg_pins_check 必须「可以推」才 db sync（后汉书 12-09 经验）
#   bash wyg_first_run.sh <册号> roundcheck <job号>   整册单成功后：对该包交收轮检查单（roundcheck），看 gate/premain/放行字变
#   bash wyg_first_run.sh <册号> promote <job号> [roundcheck单号]   标 main：有 roundcheck 单号时先核「gate 过、premain 过」才标；无单号只给首跑（册还没有 main 包可比时）
# 环境：. /etc/guji_secrets.sh（令牌不写进仓）；GUJI_ACTOR、GUJI_JOBS_WHO 设自己的名字；guji 在 PATH 上。
# 可调：CV_TAG（缺省 v0.10.50）、MGR_MIN（缺省 0.7.114）、GROUP_VER（缺省 15）、SEG_PINS_CHECK（cv 仓 scripts/seg_pins_check.py 路径）、RC_ALLOW（放行清单 TSV，缺省 经验/实验记录/2026-12-06-premain放行清单.tsv，有才带）、BASE_VER（缺省 38）、PRIO（缺省 150；汉书类优先的单给 10）。
set -u
VOL="${1:?册号，如 01}"; MODE="${2:-check}"; JOB="${3:-}"; RCJOB="${4:-}"
WS="$(pwd)"; BOOK_ID="$(basename "$WS" | cut -d- -f1)"; REPO="${GUJI_WS_REPO:-guji-workspace/$(basename "$WS")}"
CV="${CV_TAG:-v0.10.50}"; MGR="${MGR_MIN:-0.7.114}"; GV="${GROUP_VER:-15}"; BV="${BASE_VER:-38}"; PRIO="${PRIO:-150}"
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
grep -q "page_kinds" "$Y" && ok "有 page_kinds" || echo "！ 没声明 page_kinds：先跑 bash wyg_first_run.sh $VOL pagekinds 自动探测；卷首目录/职名短列页要 roster，表册要 table＋table_cols，书衣/校官职名整页跳过用 cover（册 01 必做；不声明则这些页全进待审）"
guji db status -w "$WS" 2>/dev/null | grep -q '"unpushed": \[\]' && ok "中心库无未推" || bad "有未推文件：guji db push -w ."
RD="$(dirname "$0")/near_groups_readiness.py"; [ -f "$RD" ] && { python3 "$RD" --ws "$BOOK_ID" >/dev/null 2>&1 && ok "形近字组设置齐（book_prompt、l2、pair_clf、stages.pair）" || echo "！ 形近字组设置不齐：python3 $RD --ws $BOOK_ID 看缺哪项。首跑不挡；出 v0.1／上站前必须补齐（组层带不了模型文件，见 文渊阁册首跑与迭代手册「形近字组闸」）"; }
SP="$(dirname "$0")/submit_preflight.py"; [ -f "$SP" ] && python3 "$SP" --books "$VOL" --ws "$BOOK_ID" ${DATASET_REF:+--dataset-ref "$DATASET_REF"} 2>&1 | tail -6
}

CMD="guji job submit --kind rerun --book $VOL --book-id $BOOK_ID --cv $CV --manager-min $MGR --ws-repo $REPO --pipeline guji_default --pages all --override '{\"cv_version\":\"${CV#v}\"}' --priority $PRIO --why \"册$VOL 首跑 整册 cv${CV#v}\""

case "$MODE" in
  prep) prep; check;;
  check|submit)
    check
    echo "== 2 整册首跑（长跑走任务库，不要本机后台跑：会话重启会杀；不要 --from/--base；--pages all；manager≥$MGR 才领，避开旧 manager 的 glyph_near TypeError 钩子 bug）"
    echo "$CMD"
    [ "$FAIL" = 1 ] && { echo "有 ✗，先改再交单"; exit 1; }
    [ "$MODE" = submit ] && eval "$CMD" || echo "(干跑：用 submit 才提交)";;
  pagekinds)
    shift 2 2>/dev/null; EXTRA=("$@")
    SHEET="${PK_SHEET:-/tmp/pk-$BOOK_ID-$VOL}"
    pull
    guji pipeline guji_default "$VOL" --from border_detect --to border_detect --pages all --no-pack --no-prep \
      --allow-cv-mismatch --why "本机试算 border_detect 供页型探测，不推库" -w "$WS" 2>&1 | tail -2
    if [ "${EXTRA[0]:-}" = "--write-all" ]; then
      guji pagekinds-detect "$VOL" --sheet "$SHEET" "${EXTRA[@]}" -w "$WS"
    else
      guji pagekinds-detect "$VOL" --sheet "$SHEET" --write -w "$WS"
      echo "· 低信心页（弱特征并入／补洞／孤页／短列／zhiming）没写：看 $SHEET 下联系表，真的再 pagekinds --write-all，误报用 --exclude 页范围 剔除；拿不准挂网站待审，不找用户"
    fi
    echo "· 写的是本机册 yaml：确认后 db push（先 --dry-run），重跑受影响的步";;
  pins)
    pull
    SPC="${SEG_PINS_CHECK:-$HOME/cv/scripts/seg_pins_check.py}"
    [ -f "$SPC" ] || { echo "✗ 找不到 seg_pins_check.py（设 SEG_PINS_CHECK=cv 仓 scripts/seg_pins_check.py）"; exit 1; }
    OUTP=$(python3 "$SPC" 2>&1 | tail -5); echo "$OUTP"
    echo "$OUTP" | grep -q "结论：可以推" || { echo "✗ 钉位自检没过，不 db sync（先改钉子）"; exit 1; }
    guji db sync -w "$WS" 2>&1 | tail -3;;
  roundcheck)
    [ -n "$JOB" ] || { echo "用法：roundcheck <整册job号>"; exit 1; }
    LABEL=$(guji job show "$JOB" 2>&1 | grep -E "已存包" | grep -oE "cv[0-9][^ （]*" | head -1)
    [ -n "$LABEL" ] || { echo "✗ 单 #$JOB 没存包标签"; exit 1; }
    ALLOW="${RC_ALLOW:-经验/实验记录/2026-12-06-premain放行清单.tsv}"
    guji job submit --kind roundcheck --book "$VOL" --book-id "$BOOK_ID" --cv "$CV" --ws-repo "$REPO" --rc-pack "$LABEL" --rc-body ${ALLOW:+$([ -f "$ALLOW" ] && echo --rc-allow "$ALLOW")} --priority 5 2>&1 | tail -2
    echo "· 提交后不排定时：单成功会有通知；没通知就去问 EXE2。出结果后看 gate/premain/放行字变，再 promote。";;
  promote)
    [ -n "$JOB" ] || { echo "用法：promote <job号>"; exit 1; }
    pull
    if [ -n "$RCJOB" ]; then
      RCL=$(guji job show "$RCJOB" 2>&1 | grep -E "收轮检查 $VOL .*(通过|不能标 main)" | head -1)
      echo "$RCL" | grep -q "通过｜gate 过" && echo "$RCL" | grep -q "premain 过" || { echo "✗ roundcheck 未全过：$RCL"; echo "  premain 命中（TALL 等）→ 看图判是不是误报；放行字变 → 对比 char_decide id 看是否钉位后对位修正；确认后再人工 promote"; exit 1; }
    fi
    LABEL=$(guji job show "$JOB" 2>&1 | grep -E "^  结果 pack|已存包" | grep -oE "cv[0-9][^ （]*" | head -1)
    [ -n "$LABEL" ] || { echo "✗ 单 #$JOB 没有存包（未成功？）"; exit 1; }
    case "$LABEL" in *-c--*) echo "✗ 包标签含 c--（corpus 号为空），包没有参校语料，不标 main"; exit 1;; esac
    OUT=$(guji pipeline products pack promote "$VOL" --label "$LABEL" --why "$(basename "$WS") 册$VOL 任务库首跑 job$JOB cv$CV，按新书自动推进契约标main" -w "$WS" 2>&1); echo "$OUT" | tail -3
    RATE=$(echo "$OUT" | grep -oE "待审 [0-9]+ / [0-9]+ 格" | tail -1)
    guji db push -w "$WS" 2>&1 | grep -E '"delete"|rror' | sort | uniq -c; git checkout -q workspace.yaml 2>/dev/null
    mkdir -p 经验; echo "- $(date -u +%F) 册$VOL 任务库 #$JOB cv$CV 整册首跑 $RATE，已标 main、推库。" >> 经验/开书经验.md
    git add 经验/开书经验.md; git commit -qm "册$VOL 任务库首跑记录"; git pull -q --rebase origin main; git push -q origin HEAD:main && echo "PUSHED $LABEL $RATE";;
  *) echo "模式：prep | pagekinds | pins | check | submit | roundcheck <job号> | promote <job号> [roundcheck单号]"; exit 1;;
esac
