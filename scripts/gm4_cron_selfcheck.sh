#!/usr/bin/env bash
# GM4 定时任务漏跑自查：只读 GitHub，报「各定时流水最近一次是什么时候、落后多久」。
# 用法：eval "$(python3 /home/user/guji-dev-secret/gsecrets.py export)"; bash scripts/gm4_cron_selfcheck.sh
# 退出码 0＝都在期内；1＝有落后（stdout 末行列出）。令牌值不打印。
set -u
now=$(date -u +%s); late=0
chk() { # 名称 仓库 workflow 允许落后秒数 [event过滤]
  local t; t=$(gh api "repos/$2/actions/workflows/$3/runs?per_page=1" --jq '.workflow_runs[0].created_at' 2>/dev/null)
  [ -z "$t" ] && { echo "?? $1: 读不到 run"; late=1; return; }
  local age=$(( now - $(date -u -d "$t" +%s) ))
  local flag=ok; [ $age -gt $4 ] && { flag=LATE; late=1; }
  printf '%-5s %-28s 最近 %s（%d 分钟前，阈值 %d）\n' $flag "$1" "$t" $((age/60)) $(($4/60))
}
chk collect-all(增量,每小时)  open-guji/guji-manager collect-all.yml 10800
chk book-text-daily-merge     open-guji/book-text   daily-merge.yml 108000
echo "--- 定时任务本体要在对话里查（脚本够不到）：list_triggers 看 last_fired_at 与 enabled；"
echo "    fire_trigger 若报「project thread is resolved」＝绑定线程被 resolve，任务不会再跑。"
exit $late
