#!/bin/bash
cd /home/user/work/wk
for i in $(seq 1 130); do n=$(printf %03d $i)
 [ -s $n.txt ] && continue
 for t in 1 2 3 4 5; do
  c=$(curl -s -m 60 -A 'guji-text-compare/1.0 (open-guji ancient-text project; research)' -o $n.tmp -w '%{http_code}' "https://zh.wikisource.org/w/index.php?title=%E5%8F%B2%E8%A8%98%E4%B8%89%E5%AE%B6%E8%A8%BB/%E5%8D%B7$n&action=raw")
  if [ "$c" = 200 ]; then mv $n.tmp $n.txt; break; fi
  sleep $((t*20))
 done
 sleep 3
done
echo done > ../fetch.done
