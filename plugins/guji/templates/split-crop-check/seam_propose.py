# 按外框量新 crop：x_L/x_R＝每开最外侧版框粗竖线；b.x0＝x_L−60，a.x1＝x_R+57，缝＝二者中点（核对：宋体正常开 0092ab 得 488/2274/4060，0091cd 得 612/2416/4220）
import sys,json,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def outer(tif,y0,y1,thr=0.45):
    im=np.array(Image.open(tif).convert('L'))<128
    prof=im[y0:y1].mean(0); W=len(prof)
    xs=np.where(prof>thr)[0]
    L=[x for x in xs if x<W*0.35]; R=[x for x in xs if x>W*0.65]
    # 外框常为粗线(>=12px)+细线：取最外粗簇
    def clus(v):
        cl=[]
        for x in v:
            if cl and x-cl[-1][-1]<=8: cl[-1].append(x)
            else: cl.append([x])
        return cl
    # 去掉贴图像边的扫描黑边（距边<60 或 簇宽>45）
    cl=[c for c in clus(L) if c[0]>=60 and c[-1]-c[0]<=45]; cr=[c for c in clus(R) if c[-1]<=W-60 and c[-1]-c[0]<=45]
    return (cl[0][0] if cl else None),(cr[-1][-1] if cr else None)
def propose(S,T,pg):
    p=[q for q in S['pages'] if q['page']==pg][0]
    leaf=p['seq'][:4]; half='ab' if p['seq'][4] in 'ab' else 'cd'
    cs={q['seq'][4]:q for q in S['pages'] if q['seq'][:4]==leaf and q['seq'][4] in half}
    ks=sorted(cs); a,b=cs[ks[0]],cs[ks[1]]
    ca=a['ops'][0]['crop']; cb=b['ops'][0]['crop']; t=a['src'].split(':')[1]
    xl,xr=outer(f'{T}/{t}',ca[1],ca[1]+ca[3])
    if xl is None or xr is None: return None
    bx0=xl-60; ax1=xr+57; seam=(bx0+ax1)//2
    return dict(leaf=leaf,half=half,page_a=a['page'],page_b=b['page'],seq_a=a['seq'],seq_b=b['seq'],frame=(xl,xr),
       cur_a=ca,cur_b=cb,new_a=[seam,ca[1],ax1-seam,ca[3]],new_b=[bx0,cb[1],seam-bx0,cb[3]])
if __name__=='__main__':
    T='/tmp/crop02/leaves'
    for vol,pgs in (('02',[92,98,96,86]),('13',[84,180,186]),('11',[33])):
        S=json.load(open('/home/user/work/sgz_src02.json' if vol=='02' else f'sgz_src{vol}.json'))
        for pg in pgs:
            r=propose(S,T,pg); print(vol,pg,r)
