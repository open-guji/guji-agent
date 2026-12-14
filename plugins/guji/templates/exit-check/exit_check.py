#!/usr/bin/env python3
"""出口自判：读各册整册包的 char_decide，算放行率（整册）、正文率、原因码分桶，可并入 T8 的 col_exact，
对照第一步出口线（整册放行≥90%、正文≥95%、col_exact≥0.95），指出下一步该修哪一桶。输出 text + JSON（喂 g1-health 模板）。
包布局：<包根>/<册>/**/char_decide/pNNNN.json（`guji pipeline products pack fetch` 取得）。
用法：exit_check.py --packs <包根> --vols 001,002,... [--body-from 44] [--t8 t8.json] [--out exit.json]
  --body-from：正文起始页（本书页型普查得出，之前是序/目录/卷首）。可用 --body-pages 册:起-止,... 逐册覆盖。
  --t8：{"col_exact":0.87,"lower":0.80,"n":150} 之类，由盲样比对（blind_compare）产出，缺省不判该项。
原因码 = char_decide 里未放行格的 doubts 去数字后合并；下一步建议见 NEXT 表（关键词匹配，按桶占比排序）。"""
import json,glob,os,re,sys,collections,argparse
ap=argparse.ArgumentParser(); ap.add_argument('--packs',required=True); ap.add_argument('--vols',required=True)
ap.add_argument('--body-from',type=int,default=1); ap.add_argument('--body-pages',default='')
ap.add_argument('--special',default='',help="特殊页型单列，不算正文率：'铭文=003:29,30,34;图版=005:7'（格式 名=册:页,页;…）；整页内只有某几列特殊时写 页:列（如 '署名列=005:26:10,82:10'，12-14 加）")
ap.add_argument('--t8'); ap.add_argument('--out',default='exit.json')
ap.add_argument('--line-vol',type=float,default=0.90); ap.add_argument('--line-body',type=float,default=0.95); ap.add_argument('--line-col',type=float,default=0.95)
A=ap.parse_args()
NEXT=[('库里没有|无字形|no glyph','字形库覆盖：做冷启动扩库（templates/glyph-coldstart），缺字先做形近聚类'),
      ('margin|差距|不足以|unsure|不确定','字形裁决：补库覆盖 / 形近字聚类页 / 校准裁决阈值（guji-step2d-near-groups）'),
      ('对位|anchor|align|未锚','对位：未锚页恢复、参校本换版（nm 展开）、align_ref 参数'),
      ('切分|cut|列|row|行|frame|框','切分：版框/列线问题走 templates/border-hints（hint、vline_overrides），余下交 CV'),
      ('夹注|sub|小字','夹注层：单独校准，改人抽看')]
sp={}   # 特殊页型：{册:{页:类名}}
spc_cols={}   # 特殊列：{(册,页):{列:类名}}
for it in filter(None,A.special.split(';')):
    nm,r=it.split('='); v,ps=r.split(':',1)
    for p in ps.split(','):
        if ':' in p:
            pg,cl=p.split(':'); spc_cols.setdefault((v,int(pg)),{})[int(cl)]=nm
        else: sp.setdefault(v,{})[int(p)]=nm
ov={}
for it in filter(None,A.body_pages.split(',')):
    v,r=it.split(':'); a,b=r.split('-'); ov[v]=(int(a),int(b))
res={}; tot=collections.Counter(); allr=collections.Counter()
for v in A.vols.split(','):
    d=glob.glob(f'{A.packs}/{v}/**/char_decide',recursive=True)
    if not d: print('缺包',v); continue
    T=Ta=B=Ba=0; codes=collections.Counter(); spc=collections.defaultdict(lambda:[0,0,set()])
    lo,hi=ov.get(v,(A.body_from,10**9))
    for f in sorted(glob.glob(d[0]+'/p*.json')):
        p=int(os.path.basename(f)[1:5]); body=lo<=p<=hi; kind=sp.get(v,{}).get(p)
        if kind: body=False
        for col in json.load(open(f))['char_decide']['columns']:
            ckind=kind or spc_cols.get((v,p),{}).get(col.get('col'))
            for c in col['chars']:
                T+=1; Ta+=bool(c['admit'])
                if ckind: spc[ckind][0]+=1; spc[ckind][1]+=bool(c['admit']); spc[ckind][2].add(p)
                if body and not ckind:
                    B+=1; Ba+=bool(c['admit'])
                    if not c['admit']: codes[' | '.join(sorted(set(re.sub(r'[\d.]+','#',x).strip() for x in (c.get('doubts') or ['(无doubt)']))))]+=1
    res[v]=dict(special={k:dict(pages=len(x[2]),cells=x[0],release=x[1]/max(1,x[0])) for k,x in spc.items()},cells=T,release=Ta/T if T else 0,body_cells=B,body=Ba/B if B else 0,codes=codes.most_common(8))
    tot['T']+=T; tot['Ta']+=Ta; tot['B']+=B; tot['Ba']+=Ba; allr.update(codes)
t8=json.load(open(A.t8)) if A.t8 else {}
sumry=dict(release=tot['Ta']/max(1,tot['T']),body=tot['Ba']/max(1,tot['B']),col_exact=t8.get('col_exact'),col_lower=t8.get('lower'),codes=allr.most_common(12),vols=res)
ok=lambda x,l: None if x is None else x>=l
sumry['pass']=dict(release=ok(sumry['release'],A.line_vol),body=ok(sumry['body'],A.line_body),col_exact=ok(sumry['col_exact'],A.line_col))
def nxt(code):
    for pat,adv in NEXT:
        if re.search(pat,code,re.I): return adv
    return '未归类：看样例格再定'
sumry['next']=[dict(code=c,n=n,share=n/max(1,tot['B']),advice=nxt(c)) for c,n in allr.most_common(5)]
json.dump(sumry,open(A.out,'w'),ensure_ascii=False,indent=1)
print('整册放行 %.1f%%（线 %.0f%%） 正文 %.1f%%（线 %.0f%%） col_exact %s（线 %.2f）'%(100*sumry['release'],100*A.line_vol,100*sumry['body'],100*A.line_body,t8.get('col_exact','—'),A.line_col))
for v,r in sorted(res.items()):
    print(' ',v,'放行 %.1f%% 正文 %.1f%%'%(100*r['release'],100*r['body']),'最大桶:',r['codes'][0] if r['codes'] else '-')
    for k,x in r['special'].items(): print('     特殊页型 %s：%d 页 %d 格 放行 %.1f%%（不计入正文率）'%(k,x['pages'],x['cells'],100*x['release']))
print('下一步（按桶占正文格比例）:')
for x in sumry['next']: print('  %.1f%% %s → %s'%(100*x['share'],x['code'],x['advice']))
