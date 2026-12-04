import json,base64,io,collections,html
from PIL import Image
sel=json.load(open('sel.json'))
f=lambda v:v or 0
pc=collections.Counter((x['book'],x['wiki']) for x in sel)
groups=collections.OrderedDict()
def key(x):
    if x['book'] in('□','〓','▣','？'):return '书文是占位符，维基有字'
    if pc[(x['book'],x['wiki'])]>=2:return f"同一字对：{x['book']} → {x['wiki']}"
    return '孤例（图上更像维基字）'
for x in sorted(sel,key=lambda x:(key(x)=='孤例（图上更像维基字）',key(x),-(f(x['pw'])-f(x['pb'])))):
    groups.setdefault(key(x),[]).append(x)
items=[]
for g,xs in groups.items():
    for x in xs:
        im=Image.open(x['strip']).convert('RGB')
        h=190
        if im.height>im.width: im=im.resize((max(30,int(im.width*h/im.height)),h))
        else: im=im.resize((150,int(im.height*150/im.width)))
        b=io.BytesIO();im.save(b,'JPEG',quality=72)
        items.append({'id':f"{x['vol']}_{x['a'].replace(':','_')}",'g':g,'cell':f"{x['vol']}册 {x['a']}",'u':x['u'],'book':x['book'],'wiki':x['wiki'],'cb':x['ctxb'],'cw':x['ctxw'],'img':'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()})
json.dump([{k:v for k,v in i.items() if k!='img'} for i in items],open('page_items.json','w'),ensure_ascii=False)
data=json.dumps(items,ensure_ascii=False).replace('<','\\u003c')
tpl=open('tpl.html',encoding='utf-8').read().replace('__DATA__',data).replace('__N__',str(len(items)))
open('shiji_ref2_review.html','w',encoding='utf-8').write(tpl)
print(len(items),len(tpl)/1e6,{g:len(v) for g,v in groups.items() if len(v)>0}.__len__())
