#!/bin/bash
# 写中心库的一圈：拉最新 → 本机改（你的命令）→ push 干跑 → push → 读回。流程内的事不等批准，直接跑。
# 用法：GUJI_WORKSPACE=<书仓> GUJI_ACTOR=<名字> bash write_cycle.sh "<本机改库的命令，例如 guji glyph-db ai-audit --specs x.jsonl ... --apply>"
# 前提：已设 GUJI_DATA_TOKEN_PROD（用 gsecrets export 取，值不打印），书仓有写库锁时先把锁改成「已锁定、谁：<GUJI_ACTOR>」再跑，跑完改回已解锁。
# 长活（>9 分钟）：用 setsid nohup 起后台，前台 sleep 轮询；回复一结束后台会被停，所以别在回复结束后才等它。
set -e
: "${GUJI_WORKSPACE:?}"; : "${GUJI_ACTOR:?}"; : "${GUJI_DATA_TOKEN_PROD:?}"
export GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD GUJI_LOCK_ENFORCE=1
guji db pull -w "$GUJI_WORKSPACE" | grep -v 取图 | tail -2
eval "$1"
guji db push -w "$GUJI_WORKSPACE" --with-glyph --dry-run | grep -E '"voids"|"problems"|"changes"'
guji db push -w "$GUJI_WORKSPACE" --with-glyph | grep -E '"rev_from"|"rev_to"|"changes"'
export GUJI_DATA_TOKEN=${GUJI_DATA_TOKEN_READ:-$GUJI_DATA_TOKEN_PROD}
guji db status -w "$GUJI_WORKSPACE" | grep -E '"rev"|"behind"|"unpushed"'
