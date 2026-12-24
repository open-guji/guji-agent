#!/usr/bin/env bash
# 用法: mk3b.sh VOL [BOOK_ID] ; 生成 punct/entity 放入 book-text 并修标题分段/版本
# 目录可用环境变量改：BOOK_DIR（书的 default 目录）、WORK（工作目录，内有 3b<VOL>/）、DIANJIAO（guji-manager 的 tools/dianjiao）
# 缺段、缺字、缺页时 to_punct.py 退出 1，本脚本跟着停，不拿残稿写书；连续 120 字以上没标点也停。
set -euo pipefail
v=$1; B=${2:-988g25ri0x}
export BOOK_DIR=${BOOK_DIR:-$(echo "/home/user/book-text/Book/${B: -3:1}/${B: -2:1}/${B: -1:1}/$B/default")}
export WORK=${WORK:-/home/user/work}
W=$WORK/3b$v
cd "${DIANJIAO:-/home/user/open-guji/guji-manager/tools/dianjiao}"
rm -f "$W/$v.S.punct.draft.json" "$W/$v.S.entity.draft.json"   # 不留上一趟的草稿
python3 to_punct.py "$W" "$W" S "$B" "$v" "$W/umap.json"
python3 - $v <<'PY'
import json,os,sys
v=sys.argv[1];D=os.environ['BOOK_DIR'].rstrip('/')+'/';W=f"{os.environ['WORK']}/3b{v}"
c=json.load(open(D+f'{v}.char.json'));cells=[ce for p in c['pages'] for col in p['columns'] for ce in col['cells']]
byu={ce['u']:i for i,ce in enumerate(cells)}
p=json.load(open(f'{W}/{v}.S.punct.draft.json'));P=p['punctuations']
# 从头到尾核一遍：连续 120 字（□ 不算）没有任何标点就停
marked={m['u'] for m in P};n=0;st=None
for ce in cells:
    if ce['u'] in marked: n=0;st=None
    elif ce['c']!='□':
        st=st or ce['a'];n+=1
        if n>=120: sys.exit(f'{v} 册从格 {st} 起连续 120 字没有标点，先补齐再写书')
brk={m['u'] for m in P if m['kind']=='break'};add=[]
for m in P:
    if m['kind']=='heading':
        i=byu[m['u']]
        if i>0 and cells[i-1]['u'] not in brk:
            pc=cells[i-1];add.append(dict(mark='\n\n',kind='break',pos='after',pre_char=pc['c'],anchor=pc['a'],source='claude:A31-dianjiao',u=pc['u']));brk.add(pc['u'])
last=cells[-1]
if last['u'] not in brk: add.append(dict(mark='\n\n',kind='break',pos='after',pre_char=last['c'],anchor=last['a'],source='claude:A31-dianjiao',u=last['u']))
P.extend(add);P.sort(key=lambda m:m['u']);p['text_version']='0.1.0'
json.dump(p,open(D+f'{v}.punct.json','w'),ensure_ascii=False)
e=json.load(open(f'{W}/{v}.S.entity.draft.json'));e['text_version']='0.1.0';json.dump(e,open(D+f'{v}.entity.json','w'),ensure_ascii=False)
i=json.load(open(D+'index.json'))
for ch in i['chapters']:
    if ch['n']==int(v): ch['punct_version']='0.1.0';ch['entity_version']='0.1.0'
json.dump(i,open(D+'index.json','w'),ensure_ascii=False,indent=2)
print(v,'punct',len(P),'ent',len(e['entities']),'+break',len(add))
PY
