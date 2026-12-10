import json,sys,re
# 用法：python merge_pages.py 族1,族2 页名 族1=组名1,族2=组名2（W 改成书仓路径）
fams=sys.argv[1].split(','); name=sys.argv[2]; nm=dict(x.split('=') for x in sys.argv[3].split(','))
W='/home/user/995ejelvk0-quan-tang-wen'
allit=[];mp={}
for f in fams:
    for i in json.load(open(f'{W}/experiments/family-{f}/items.json')):
        k=f"{f}_{i['key']}"; mp[k]={'family':f,'cl':i['key']}
        i2=dict(i); i2['key']=k; i2['label']=f"【{nm[f]}】"+i['label']; allit.append(i2)
import os; os.makedirs(f'{W}/experiments/{name}',exist_ok=True)
json.dump(allit,open(f'{W}/experiments/{name}/items.json','w'),ensure_ascii=False); json.dump(mp,open(f'{W}/experiments/{name}/keymap.json','w'),ensure_ascii=False)
print(len(allit))
