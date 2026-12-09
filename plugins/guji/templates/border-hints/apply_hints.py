#!/usr/bin/env python3
"""把 compute_hints.py 的 hints.json 写进册配置 yaml 的 border_detect.hline_hints（合并已有，已有的页优先保留）。
要求册配置里 border_detect 行以 `bottom_weak_ratio: 0.3}` 结尾（锚点；不同书改下面 ANCHOR）。
用法：apply_hints.py --hints hints.json --books <册配置目录> [--dry]；写后务必 db push 再 job submit。"""
import json,re,sys,yaml,argparse
ANCHOR=r'^(  border_detect: \{.*?bottom_weak_ratio: 0\.3)\}'
ap=argparse.ArgumentParser(); ap.add_argument('--hints',required=True); ap.add_argument('--books',required=True); ap.add_argument('--dry',action='store_true')
A=ap.parse_args(); h=json.load(open(A.hints))
for v,hv in sorted(h.items()):
    if not hv: continue
    f=f'{A.books}/{v}.yaml'; s=open(f,encoding='utf-8').read(); ex={}
    if 'hline_hints' in s:
        ex={int(k):x['top'] for k,x in yaml.safe_load(s)['params']['border_detect']['hline_hints'].items()}
        s=re.sub(r'hline_hints: \{(?:[^{}]|\{[^{}]*\})*\}, ?','',s,count=1)
        hv={**{int(p):y for p,y in hv.items()},**ex}
    body=', '.join(f'{p}: {{top: {y}}}' for p,y in sorted((int(p),y) for p,y in hv.items()))
    n=re.subn(ANCHOR,lambda m:m.group(1)+', hline_hints: {'+body+'}}',s,count=1,flags=re.M)
    assert n[1]==1,v
    y=yaml.safe_load(n[0]); hh=y['params']['border_detect']['hline_hints']; assert len(hh)==len(hv)
    print(v,len(hh),'ok')
    if not A.dry: open(f,'w',encoding='utf-8').write(n[0])
