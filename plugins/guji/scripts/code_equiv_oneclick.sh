#!/usr/bin/env bash
# code_equiv_oneclick.sh — 「结果不变」逐字节核对（cv code_equiv）一条命令版。
# 来由：别线 PR 常请 CV4 核「缺省关、产物逐字节同」，每次手工搭环境约 25 分钟且步骤零散（经验见
#       knowledge/4-反馈迭代/特殊情况/code-equiv一键核对-1209.md）。按流程直接跑，不必先问人。
#
# 用法（云端会话；已 add_repo open-guji-cv、书仓，已 clone）：
#   bash code_equiv_oneclick.sh --cv /home/user/open-guji-cv --ws-repo /home/user/<书仓克隆> --ws <工作区名> \
#        --book <册号> --pages 5,10,15 --step cell_shrink [--base origin/dev] [--gate cut_gate] \
#        [--backfill column_band,column_end,column_geometry,row_segment] [--pr <分支或PR号，仅用于提示>]
# 退出码：0＝逐字节同（末尾打印登记行，贴 PR 评论）；1＝有页不同（看输出里的页）；2＝参数或环境错
# 页要挑得杂（含夹注／印章／空白格），殿本 04 夹注页少时按 jiazhu 键数取前 12。
set -uo pipefail
CV=; WSREPO=; WS=; BOOK=; PAGES=; STEP=; BASE=origin/dev; GATE=; BACKFILL=
while [ $# -gt 0 ]; do case "$1" in
  --cv) CV=$2; shift 2;; --ws-repo) WSREPO=$2; shift 2;; --ws) WS=$2; shift 2;;
  --book) BOOK=$2; shift 2;; --pages) PAGES=$2; shift 2;; --step) STEP=$2; shift 2;;
  --base) BASE=$2; shift 2;; --gate) GATE=$2; shift 2;; --backfill) BACKFILL=$2; shift 2;;
  --pr) shift 2;; *) echo "未知参数 $1"; exit 2;; esac; done
for v in CV WSREPO WS BOOK PAGES STEP; do [ -n "${!v}" ] || { echo "缺 --$(echo $v|tr A-Z a-z)"; exit 2; }; done
say(){ echo "[code_equiv_oneclick] $*"; }

# 1 令牌（不打印）
if [ -z "${GUJI_DATA_TOKEN:-}" ] && [ -f /home/user/guji-dev-secret/gsecrets.py ]; then
  eval "$(python3 /home/user/guji-dev-secret/gsecrets.py export)"; fi

# 2 环境：cv 自带幂等 bootstrap（torch CPU 版；缺 torch 会因 cellq_v2 拒跑）
bash "$CV/scripts/bootstrap_cloud.sh" || { say "环境装失败"; exit 2; }
PY="${GUJI_VENV:-$CV/.venv}/bin"; export PATH="$PY:$PATH"
command -v guji >/dev/null || { say "没有 guji（manager 未装：uv pip install --no-deps -e <guji-manager 克隆>）"; exit 2; }

# 3 每书独立数据目录 + 私有产物/缓存根（不动共享包）
T=${GUJI_EQUIV_TMP:-/tmp/equiv-$WS-$BOOK}; mkdir -p "$T/dh" "$T/products" "$T/cache"
export GUJI_DATA_HOME="$T/dh" GUJI_WORKSPACE="$WSREPO" GUJI_PRODUCTS_DIR="$T/products" GUJI_CACHE_DIR="$T/cache"
( cd "$WSREPO" && guji db pull -w . --no-rebuild --no-glyph --exclude run ) || { say "db pull 失败"; exit 2; }   # 约 5–7 分钟，大头
guji model fetch                      # 不带 -w，才补 models/ 里 glyph_sim_wyg 等
guji products pack fetch "$BOOK" && guji source pull "$BOOK" || { say "取包/取图失败"; exit 2; }

# 4 老包缺上游（如 column_image）时补跑；缺省不补，--backfill 指定
if [ -n "$BACKFILL" ]; then
  for s in ${BACKFILL//,/ }; do
    ( cd "$CV" && guji step "$s" --book "$BOOK" --pages "$PAGES" --allow-cv-mismatch --why "code_equiv 补上游" ) || { say "补跑 $s 失败"; exit 2; }
  done; fi

# 5 核对（git worktree 起 base 检出，新旧各跑一遍，逐页 sha256）
cd "$CV" && python scripts/code_equiv.py check --base "$BASE" --step "$STEP" ${GATE:+--gate "$GATE"} \
   --book "$BOOK" --pages "$PAGES" -w "$WSREPO" --products "$T/products" --cache "$T/cache" --jobs 4
rc=$?
[ $rc -eq 0 ] && say "全同：把上面登记行贴 PR 评论，并 send.py 告对方；old 写直接哈希或链尾均可（canonical 沿链走到头）" || say "有页不同或失败，rc=$rc；不要登记"
exit $rc
