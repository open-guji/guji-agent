#!/usr/bin/env bash
# 形近字组看板一键跑：各书状态表 + 跨书对比。只读。
# 用法：bash near_group_board.sh <cv 仓路径> <输出目录>
# 需要：环境变量 GUJI_DATA_TOKEN_READ（不打印）、SSL_CERT_FILE=~/.ccr/ca-bundle.crt（云端）。
set -euo pipefail
CV=${1:?cv 仓路径}; OUT=${2:?输出目录}
HERE=$(cd "$(dirname "$0")" && pwd)
BOOKS=("995ejelvk0:全唐文" "988g89tszv:前漢書" "988g3f0wsu:史記" "988g44mdch:三國志" "988g25ri0x:後漢書" "99k3i35yww:脉经")
mkdir -p "$OUT"
for b in "${BOOKS[@]}"; do
  python3 "$HERE/near_group_status.py" --cv "$CV" --book "${b%%:*}" --name "${b##*:}" --out-dir "$OUT" | tail -1
done
python3 "$HERE/near_group_compare.py" --dir "$OUT" --books "${BOOKS[@]}" --out "$OUT/跨书对比.md"
