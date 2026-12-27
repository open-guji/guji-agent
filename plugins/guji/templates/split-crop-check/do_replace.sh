#!/bin/bash
# 按 fixA/fixB 的 fix.tsv 逐页 source replace（宋书拆页修正，12-27）
cd <书仓工作区>
for d in fixA fixB; do
  tail -n +2 /home/user/$d/fix.tsv | while IFS=$'\t' read vol pg pair seq page oldc newc; do
    [ "$vol/$seq" = "01/0021a" ] && continue
    /home/user/tools/gj.sh source replace 988g14m9dw $vol $seq /home/user/$d/$vol/$seq.png --why "宋书拆页修正：djvu页$pg $pair 开版框边被裁短，按中缝粗线重算 crop" -w . 2>&1 | tail -1 | sed "s|^|$vol $seq |"
  done
done
echo ALLDONE
