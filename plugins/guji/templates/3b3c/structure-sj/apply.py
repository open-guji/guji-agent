import sys,json
sys.path.insert(0,'/home/user/work')
from stageA import *
import stageB
def run(v,write=True,useB=True):
    pu,new,H,notes,nb=build(v)
    ch=json.load(open(f'{D}/{v}.char.json'))
    order=[c for pg in ch['pages'] for col in pg['columns'] for c in col['cells']]
    pos={c['u']:k for k,c in enumerate(order)}
    cellu={c['u']:c for c in order}
    have={(p['u'],p['kind'],p['pos']) for p in new if p['kind']!='point'}
    nB=0
    if useB:
        out,st=stageB.paragraph_breaks(v)
        for u in out:
            k=pos[u]
            if k==0: continue
            pc=order[k-1]
            key=(pc['u'],'break','after')
            if key in have: continue
            new.append(dict(mark='\n\n',kind='break',pos='after',pre_char=pc['c'],anchor=pc['a'],source=SRC,u=pc['u'])); have.add(key); nB+=1
    new.sort(key=lambda p:(pos[p['u']],0 if p['pos']=='before' else 1))
    # a break on a cell that is an in-line 小注 sibling? keep
    pu['punctuations']=new
    # version patch
    a,b,c=pu['version'].split('.'); 
    if not getattr(run,'nobump',False) and not pu.get('_bumped'): pu['version']=f'{a}.{b}.{int(c)+1}'
    if write:
        hdr={k:v_ for k,v_ in pu.items() if k!='punctuations' and k!='_bumped'}
        lines=[json.dumps(p,ensure_ascii=False) for p in new]
        txt='{\n'
        for k,v_ in hdr.items(): txt+=f'  {json.dumps(k)}: {json.dumps(v_,ensure_ascii=False)},\n'
        txt+='  "punctuations": [\n'+',\n'.join('    '+l for l in lines)+'\n  ]\n}\n'
        open(f'{D}/{v}.punct.json','w').write(txt)
    return pu['version'],len(H),nb,nB
if __name__=='__main__':
    for v in sys.argv[1:]: print(v,run(v))
