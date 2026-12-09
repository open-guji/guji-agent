#!/usr/bin/env bash
# 文渊阁册首跑一键脚本（WYG，2026-12-09；合并后汉书 12-06～12-09 的零散经验）
# 用法：在书仓根执行  bash wyg_first_run.sh <册号> [--go]   缺省只打印要跑的命令和检查结果，不提交。
# 前提：已 export JOBSDB_TOKEN（不要写进仓）、GUJI_ACTOR、GUJI_JOBS_WHO；cv/manager 用统一目标（现 cv v0.10.40 + manager 0.7.114）。
set -u
VOL="${1:?册号，如 01}"; GO="${2:-}"
WS="$(pwd)"; BOOK_ID="$(basename "$WS" | cut -d- -f1)"; REPO="${GUJI_WS_REPO:-guji-workspace/$(basename "$WS")}"
CV="${CV_TAG:-v0.10.40}"; DATA="/root/.guji-data/main/$BOOK_ID"
export GUJI_WORKSPACE="$WS"
ok(){ echo "✓ $*"; }; bad(){ echo "✗ $*"; FAIL=1; }; FAIL=0

echo "== 1 检查（经验：升钉后配置在中心库数据目录，不在 git 仓）"
grep -q "wenyuange@" "$DATA/config/book_defaults.yaml" && ok "组配置 $(grep -o 'wenyuange@[0-9]*' "$DATA/config/book_defaults.yaml" | head -1)" || bad "book_defaults 没有 groups: wenyuange@N"
grep -q "cv_version: \"${CV#v}\"" "$DATA/books/$VOL.yaml" && ok "册 yaml cv_version=${CV#v}" || bad "册 yaml cv_version 不是 ${CV#v}（sed 改后 guji db sync）"
grep -q "^corpus:" "$DATA/books/$VOL.yaml" && ok "corpus 已钉 $(grep '^corpus:' "$DATA/books/$VOL.yaml" | head -1)" || bad "没钉 corpus：guji corpus pin --vol $VOL --global-ver <底库号>（否则 CorpusDrift 白跑）"
[ -f "$DATA/config/codepoints.yaml" ] && ok "有 codepoints.yaml（别→別 晩→晚 屛→屏 等按本书补）" || bad "缺 config/codepoints.yaml（F-OV-19 异体码位）"
grep -q "page_kinds" "$DATA/books/$VOL.yaml" && ok "有 page_kinds（roster/cover/table）" || echo "! 没声明 page_kinds：卷首目录/职名短列页要 roster，校官职名页整页跳过用 cover"
guji db status -w "$WS" 2>/dev/null | grep -q '"unpushed": \[\]' && ok "中心库无未推" || bad "有未推文件：GUJI_ACTOR=\$GUJI_ACTOR guji db sync -w ."
python3 "$(dirname "$0")/submit_preflight.py" --books "$VOL" --ws "$BOOK_ID" --dataset-ref "${DATASET_REF:-0000000000000000000000000000000000000000}" 2>&1 | tail -5

echo "== 2 整册首跑（新书无人裁事件目录：GUJI_ALLOW_NO_EVENTS=1；不要 --from/--base；不要 --pages；优先级 10 插队）"
CMD="guji job submit --book $VOL --book-id $BOOK_ID --cv $CV --ws-repo $REPO --env GUJI_ALLOW_NO_EVENTS=1 --no-base-check --priority 10 --why \"首跑 整册 cv$CV\""
echo "$CMD"
echo "== 3 收轮（云端，不要本机后台跑：回合结束会被杀）"
echo "guji job submit --kind roundcheck --book $VOL --book-id $BOOK_ID --cv $CV --ws-repo $REPO --rc-pack <整册包标签> --rc-body --rc-allow 经验/实验记录/premain放行清单.tsv --priority 5"
echo "== 4 过硬闸后标 main（默认操作，不问）；闸挡的列看图确认切分对 → guji seg pin <册:页:列> --why … --write → db sync → 页级重跑 --from row_segment --pages N --base <整册包> → 再收轮"
echo "guji products pack promote $VOL --label <包> --note \"WYG：round-check 通过\""
echo "== 经验：glyph_near OOM 已于 cv0.10.36 修；执行机 manager 太旧会 TypeError(_patches)，等新版或 retry；seg pin 不能写 0 格列，要用 --insert-after/--ys 手给格线。"
[ "$FAIL" = 1 ] && { echo "有 ✗，先改再交单"; exit 1; }
[ "$GO" = "--go" ] && { eval "$CMD"; } || echo "(干跑：加 --go 才提交)"
