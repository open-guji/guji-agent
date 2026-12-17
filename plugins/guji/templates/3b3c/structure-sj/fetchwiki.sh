#!/bin/bash
cd /home/user/work/wiki
for n in $(seq -w 1 130); do
  n3=$(printf "%03d" $((10#$n)))
  [ -s w$n3.txt ] && continue
  for try in 1 2 3 4 5; do
    curl -s -m 40 -A "guji-text-research/1.0 (open-guji book-text paragraphing)" "https://zh.wikisource.org/w/index.php?title=%E5%8F%B2%E8%A8%98_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)/%E5%8D%B7$n3&action=raw" -o w$n3.tmp
    if head -c 40 w$n3.tmp | grep -q "making too many"; then sleep 20; continue; fi
    if [ -s w$n3.tmp ]; then mv w$n3.tmp w$n3.txt; break; fi
    sleep 5
  done
  sleep 2
done
echo done > DONE
