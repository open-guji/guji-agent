import json,sys,cv2,numpy as np,subprocess,os,shutil,collections
sys.path.insert(0,'/home/user/guji-manager')
import guji_manager.review_triage.ocr as O
from rapidocr_onnxruntime import RapidOCR
class OcrScorer(O.OcrScorer):
    def __init__(self):
        self._rec=RapidOCR().text_rec
        self.chars=list(self._rec.postprocess_op.character)
        self.index={c:i for i,c in enumerate(self.chars)}
S=OcrScorer()
rows=json.load(open('/home/user/work/rare_nv.json'))
rows=[r for r in rows]
if not any(r[0]=='15' and r[1]=='24:4:19' for r in rows): rows.append(['15','24:4:19',5155,'太','大','','',True])
by=collections.defaultdict(list)
for r in rows: by[r[0]].append(r)
BT='/home/user/open-guji/book-text/Book/w/s/u/988g3f0wsu/default/'
WS='/home/user/988g3f0wsu-shi-ji-wen-yuan-ge'
env=dict(os.environ)
out=[]
for v in sorted(by):
    d=f'{WS}/data_full/{v}'
    if not os.path.isdir(d):
        subprocess.run(['/home/user/venv/bin/guji','start','source','pull',v,'-w',WS],env=env,capture_output=True)
    cord=json.load(open(BT+f'{v}.cord.json'))
    pages={p['page']:{c['a']:c['box'] for c in p['cells']} for p in cord['pages']}
    cache={}
    for r in by[v]:
        pg=int(r[1].split(':')[0]);box=pages.get(pg,{}).get(r[1])
        if not box: continue
        if pg not in cache:
            cache={pg:cv2.imread(f'{d}/{pg}.png',0)}
        im=cache[pg]
        if im is None: continue
        x,y,w,h=box;g=im[max(0,y-3):y+h+3,max(0,x-3):x+w+3]
        if g.size==0: continue
        a=S.score(g,r[3]);b=S.score(g,r[4])
        out.append({'vol':v,'a':r[1],'u':r[2],'book':r[3],'wiki':r[4],'ctxb':r[5],'ctxw':r[6],'pb':a.get('ocr_pref'),'pw':b.get('ocr_pref'),'ocr':a.get('ocr')})
    shutil.rmtree(d,ignore_errors=True)
    print(v,len(out),flush=True)
json.dump(out,open('/home/user/work/scored.json','w'),ensure_ascii=False)
