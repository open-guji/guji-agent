# 用法: mk3b.sh VOL ; 生成 punct/entity 放入 book-text 并修标题分段/版本
v=$1; D=/home/user/book-text/Book/i/0/x/988g25ri0x/default
cd /home/user/open-guji/guji-manager/tools/dianjiao
python3 to_punct.py /home/user/work/3b$v /home/user/work/3b$v S 988g25ri0x $v /home/user/work/3b$v/umap.json 2>&1 | tail -1 | cut -c1-200
python3 - $v <<'PY'
import json,sys
v=sys.argv[1];D='/home/user/book-text/Book/i/0/x/988g25ri0x/default/'
c=json.load(open(D+f'{v}.char.json'));cells=[ce for p in c['pages'] for col in p['columns'] for ce in col['cells']]
byu={ce['u']:i for i,ce in enumerate(cells)}
p=json.load(open(f'/home/user/work/3b{v}/{v}.S.punct.draft.json'));P=p['punctuations']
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
e=json.load(open(f'/home/user/work/3b{v}/{v}.S.entity.draft.json'));e['text_version']='0.1.0';json.dump(e,open(D+f'{v}.entity.json','w'),ensure_ascii=False)
i=json.load(open(D+'index.json'))
for ch in i['chapters']:
    if ch['n']==int(v): ch['punct_version']='0.1.0';ch['entity_version']='0.1.0'
json.dump(i,open(D+'index.json','w'),ensure_ascii=False,indent=2)
print(v,'punct',len(P),'ent',len(e['entities']),'+break',len(add))
PY
