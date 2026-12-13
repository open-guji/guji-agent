#!/usr/bin/env bash
# 收单/推库前预检：db sync 演练会不会撞「会作废 N 格人裁」闸（HumanVoidRefused）。
# 用法：sync_void_precheck.sh <工作区目录>   退出码 0=可推；3=会作废人裁（别推、别 --approve-voids，读 4-反馈迭代/特殊情况/撤事件与推库闸.md）
set -u
ws="${1:?用法: $0 <工作区目录>}"
out=$(GUJI_ACTOR="${GUJI_ACTOR:-GM4}" guji db sync -w "$ws" --dry-run --no-admit 2>&1); rc=$?
if echo "$out" | grep -q "HumanVoidRefused\|会作废"; then
  echo "$out" | grep -E "作废|evict|rebind-audit" | head -5
  echo "→ 会作废人裁：按文档排查未记账的撤库事件；不要强推" >&2; exit 3
fi
[ $rc -eq 0 ] && echo "可推（演练无作废）" || { echo "$out" | tail -5; exit $rc; }
