#!/usr/bin/env bash
# 重切后老待审条目与库例图的清单（只读，不写库）：每册出 `pending remap` 计划和 `glyph-db ncc-check` 清单。
# 云端自取执行条件，不等执行机（见 guji-step2c-glyphlib「重标待审」）。2026-12-13 Agent；未在真实册上跑过，首次用先拿一册试。
#
# 用法：recut_remap_plan.sh <书仓克隆目录> <书ID> <册号,册号…> [输出目录]
#   例：recut_remap_plan.sh ~/guji-workspace/988g3f0wsu-shiji 988g3f0wsu 03,15 /tmp/remap
# 需要：已 pip install -e guji-manager、open-guji-cv；GUJI_DATA_TOKEN（只看变量名在不在，别打印）。
set -euo pipefail
ws=${1:?书仓克隆目录}; book=${2:?书ID}; vols=${3:?册号清单}; out=${4:-/tmp/remap-plan}
mkdir -p "$out"; cd "$ws"
[ -n "${GUJI_DATA_TOKEN:-}" ] || { echo "缺 GUJI_DATA_TOKEN" >&2; exit 2; }
export GUJI_ACTOR=${GUJI_ACTOR:-agent-remap-plan}
guji db pull -w . >/dev/null                       # 带 glyph.db，不加 --no-rebuild
for v in ${vols//,/ }; do
  echo "== 册 $v"
  guji pipeline products pack fetch "$v" -w . >/dev/null          # ★main 包
  guji pending remap "$v" -w . --text-id "$book" --json > "$out/$v.remap.json" || echo "  remap 计划失败（看 $out/$v.remap.json）"
  guji glyph-db ncc-check --books "$v" --sample 500 -w . > "$out/$v.ncc.txt" 2>&1 || true
  echo "  计划 → $out/$v.remap.json ；键漂清单 → $out/$v.ncc.txt"
done
echo "只出计划。要落：确认后 guji pending remap <册> --apply（撤老开新，不动人裁）；库例图错位的走 glyph-db 改标／撤库（见字形库维护与刻例）。"
