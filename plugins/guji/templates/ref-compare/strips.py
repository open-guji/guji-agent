import json,os,subprocess,cv2,collections,sys,numpy as np
WS='/home/user/988g3f0wsu-shi-ji-wen-yuan-ge';BT='/home/user/open-guji/book-text/Book/w/s/u/988g3f0wsu/default/'
s=json.load(open('scored.json'));f=lambda v:v or 0
cand=[x for x in s if f(x['pw'])-f(x['pb'])>0]
cand.sort(key=lambda x:-(f(x['pw'])-f(x['pb'])))
os.makedirs('strips',exist_ok=True)
by=collections.defaultdict(list)
for x in cand:by[x['vol']].append(x)
meta=[]
for v,xs in by.items():
    d=f'{WS}/data_full/{v}'
    if not os.path.isdir(d): subprocess.run(['/home/user/venv/bin/guji','start','source','pull',v,'-w',WS],capture_output=True)
    cord=json.load(open(BT+f'{v}.cord.json'))
    P={p['page']:p for p in cord['pages']}
    for x in xs:
        pg=int(x['a'].split(':')[0]);p=P[pg];cells=p['cells']
        col=x['a'].split(':')[1]
        same=[c for c in cells if c['a'].split(':')[1]==col]
        pass  # 邻格按 cord cells 数组顺序取（夹注先 a 列后 b 列），不按 box.y 也不按 u 排（12-04 Book 定）
        i=[c['a'] for c in same].index(x['a']);t=same[i]['box']
        nb=same[max(0,i-1):i+2]
        x0=min(c['box'][0] for c in nb)-8;x1=max(c['box'][0]+c['box'][2] for c in nb)+8
        y0=min(c['box'][1] for c in nb)-6;y1=max(c['box'][1]+c['box'][3] for c in nb)+6
        im=cv2.imread(f'{d}/{pg}.png');H,W=im.shape[:2]
        x0=max(0,x0);y0=max(0,y0)
        cr=im[y0:y1,x0:x1].copy()
        cv2.rectangle(cr,(t[0]-x0-4,t[1]-y0-4),(t[0]-x0+t[2]+4,t[1]-y0+t[3]+4),(0,0,255),2)
        fn=f"strips/{v}_{x['a'].replace(':','_')}.png";cv2.imwrite(fn,cr)
        x['strip']=fn;meta.append(x)
    import shutil;shutil.rmtree(d,ignore_errors=True)
json.dump(meta,open('cand333.json','w'),ensure_ascii=False);print(len(meta))
