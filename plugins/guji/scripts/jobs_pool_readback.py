#!/usr/bin/env python3
"""任务库读回：近 N 小时各池（w2- / 旧池）× 单型 × 结局的领单数（只发 SELECT）。
用于重型池、失联率类读回，不必等执行机会话回话。
用法：eval "$(python3 <guji-dev-secret>/gsecrets.py export --names JOBSDB_TOKEN_RO)"; python3 jobs_pool_readback.py [--hours 3]
令牌值不打印。输出：kind / pool / outcome / n；末行给旧池重型单（rerun/ab/bench）数。
"""
import json, os, re, sys, urllib.request
H = int(sys.argv[sys.argv.index("--hours") + 1]) if "--hours" in sys.argv else 3
actor = re.sub(r"[^A-Za-z0-9_.:/-]+", "", os.environ.get("GUJI_ACTOR") or os.environ.get("GUJI_JOBS_WHO") or "guji-agent") or "guji-agent"
sql = ("select j.kind, case when a.worker like 'w2-%' then 'w2' else 'old' end pool, coalesce(a.outcome,'running') o, count(*) n "
       "from attempt a join job j on j.id=a.job_id "
       f"where a.started_at>=strftime('%Y-%m-%dT%H:%M:%fZ','now','-{H} hours') group by 1,2,3 order by 1,2,3")
req = urllib.request.Request("https://data.open-guji.com/v1/sql?db=jobs", method="POST",
    data=json.dumps({"query": {"sql": sql, "params": []}}).encode(),
    headers={"authorization": "Bearer " + os.environ["JOBSDB_TOKEN_RO"], "content-type": "application/json", "user-agent": "guji-manager-d1", "x-guji-src": f"{actor}/jobs_pool_readback"[:64]})
rows = json.loads(urllib.request.urlopen(req, timeout=120).read())["rows"]
print(f"近 {H} 小时 kind / 池 / 结局 / 数")
for r in rows:
    print("\t".join(map(str, r)))
old_heavy = sum(r[3] for r in rows if r[1] == "old" and r[0] in ("rerun", "ab", "bench"))
print(f"旧池重型单(rerun/ab/bench)领单数：{old_heavy}")
