#!/usr/bin/env python3
"""盲读结果对 key：compare.py gate/key.json <起始编号> "<读出的字串>"（可分张多次调用）。只打印不一致的格。"""
import json,sys
k=json.load(open(sys.argv[1])); a=int(sys.argv[2]); r=sys.argv[3]
for x,c in zip(k[a-1:],r):
    if x['ch']!=c: print(x['n'],'key',x['ch'],'read',c,x['vol'],x['page'],x['id'],'<<<< DIFF')
print('done',len(r),'cells')
