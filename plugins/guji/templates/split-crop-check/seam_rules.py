import sys,json,re
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def rules(tif,y0,y1,thr=0.6):
    im=np.array(Image.open(tif).convert('L'))<128
    prof=im[y0:y1].mean(0); xs=np.where(prof>thr)[0]; cl=[]
    for x in xs:
        if cl and x-cl[-1][-1]<=6: cl[-1].append(x)
        else: cl.append([x])
    return [(c[0],c[-1]) for c in cl]
if __name__=='__main__':
    src,tdir,*pgs=sys.argv[1:]
    S=json.load(open(src))
    for p in S['pages']:
        if str(p['page']) in pgs or p['seq'][:4] in pgs:
            c=p['ops'][0]['crop']; t=p['src'].split(':')[1]
            r=rules(f'{tdir}/{t}',c[1],c[1]+c[3])
            print(p['page'],p['seq'],'crop x',c[0],c[0]+c[2],'y',c[1],c[1]+c[3],'rules',[round((a+b)/2) for a,b in r])
