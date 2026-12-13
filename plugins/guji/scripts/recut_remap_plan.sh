#!/usr/bin/env bash
# 重切后老待审条目与库例图的清单（只读，不写库）：每册出 `pending remap` 计划和 `glyph-db ncc-check` 清单。
# 云端自取执行条件，不等执行机（见 guji-step2c-glyphlib「重标待审」）。2026-12-13 Agent；12-13 已在脉经第 2 册上跑通。
#
# 用法：recut_remap_plan.sh <书仓克隆目录> <书ID> <册号,册号…> [输出目录]
#   册号用中心库的标准名（数据目录 books/ 下 yaml 的文件名，如脉经是 2，不是 02；旧名并存会报「没有 books/02.yaml」）。
#   例：recut_remap_plan.sh ~/guji-workspace/mai-jing 99k3i35yww 2 /tmp/remap
#   12-13 在脉经第 2 册实跑过：db pull 约 4 分钟，其余各约几十秒；remap 计划「要挪 0、格号没变 173」，ncc-check 抽 300 例错位嫌疑 0。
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
