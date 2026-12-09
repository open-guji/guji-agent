#!/usr/bin/env python3
"""两个产物包的「放行字变」清单：同一格 id 两边都放行、字不同。roundcheck 报「放行字变 N」时，用它定位是哪几格。
用法：pack_admit_diff.py <旧包目录> <新包目录>   （目录里要有 char_decide/pNNNN.json；guji products pack fetch 取回）
读法：成片连续位移（同一列一串字依次后移/前移）＝钉位或重切后对位修正，看图确认列文是否更对；
零星单格字变＝才是风险，逐个看图。"""
import json,glob,sys
def load(d):
    m={}
    for f in glob.glob(d+'/char_decide/p*.json'):
        for c in json.load(open(f))['char_decide']['columns']:
            for ch in c['chars']: m[ch['id']]=(ch['char'],ch['admit'])
    return m
a,b=load(sys.argv[1]),load(sys.argv[2])
for k in sorted(set(a)&set(b)):
    if a[k][1] and b[k][1] and a[k][0]!=b[k][0]: print('放行字变',k,a[k][0],'->',b[k][0])
