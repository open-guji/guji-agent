#!/usr/bin/env python3
"""字形库冷启动·选格：从整册包里挑「对位一致」的格，作为待入库候选。
条件（缺一不可）：align_ref 该格 op=equal 且 align_char == glyph_match 头选；字不在排除表；本库该字刻例 < --own-max；
置信 cov >= --cov；格无 flags/不是夹注小字/墨量 0.12–0.65；整列不在 --bad-cols。每字按册轮转最多 --per-char 个，同页不重复取。
排除表（--excl，文件，字符任意分隔）= GM4 表里 A(同词异体)+N(形近异字)+本书不涉及；加上 SIM 默认的易混对。
注意：cov 不能区分形近对（SGW g3 实测 0.99 的格也读错），所以库里缺的字必须过盲读闸（gate.py）；对「缺字」的候选，形近对要先做聚类页。
用法：select_cells.py --packs <包根> --vols 001,...,012 --db output/glyph.db --excl excl.txt --out sel.json [--cov 0.9 --own-max 8 --per-char 12 --min-page 44]"""
import json,glob,os,collections,sqlite3,argparse
ap=argparse.ArgumentParser()
for k,d in [('packs',None),('vols',None),('db',None),('out','sel.json'),('excl',None),('bad-cols',None)]: ap.add_argument('--'+k,default=d)
ap.add_argument('--cov',type=float,default=0.90); ap.add_argument('--own-max',type=int,default=8)
ap.add_argument('--per-char',type=int,default=12); ap.add_argument('--min-page',type=int,default=1)
A=ap.parse_args()
con=sqlite3.connect(f'file:{A.db}?mode=ro',uri=True)
own=collections.Counter(dict(con.execute("select label,count(*) from instances where label_status in ('human','auto') group by 1")))
SIM=set("日曰己已巳末未木王玉主冡冢子于約田還環入八人卞十面而宫官東束大太犬春泰丈文衞椒土士志忘侯矦毁毀爭争并幷間閒")
if A.excl: SIM|={c for c in open(A.excl,encoding='utf-8').read() if not c.isspace() and c!='#'}
bad=set(json.load(open(A.bad_cols))) if A.bad_cols else set()
def walk(o,acc):
    if isinstance(o,dict):
        if 'id' in o and 'align_char' in o: acc.setdefault(o['id'],{}).update(ac=o['align_char'],op=o.get('align_op'))
        for v in o.values(): walk(v,acc)
    elif isinstance(o,list):
        for v in o: walk(v,acc)
byc=collections.defaultdict(list); st=collections.Counter()
for v in A.vols.split(','):
    base=glob.glob(f'{A.packs}/{v}/**/glyph_match',recursive=True)[0][:-len('glyph_match')]
    for f in sorted(glob.glob(base+'glyph_match/p*.json')):
        pg=os.path.basename(f); p=int(pg[1:5])
        if p<A.min_page: continue
        Al={}; walk(json.load(open(base+'align_ref/'+pg)),Al)
        ci={c['id']:c for col in json.load(open(base+'cell_shrink/'+pg))['char_index']['columns'] for c in col['chars']}
        for col in json.load(open(f))['glyph_match']['columns']:
            for c in col['chars']:
                st['cells']+=1; a=Al.get(c['id'],{}); ref=a.get('ac'); cd=c.get('candidates') or []
                if not(ref and a.get('op')=='equal' and cd and cd[0][0]==ref): continue
                if ref in SIM: st['excl']+=1; continue
                if own[ref]>=A.own_max: st['own']+=1; continue
                if cd[0][1]<A.cov: st['cov']+=1; continue
                x=ci.get(c['id'])
                if not x or x.get('flags') or x.get('sub') or x.get('cell_type')!='char' or not(0.12<=x.get('ink_ratio',0)<=0.65): st['cellq']+=1; continue
                if f"{v}:{p}:{c['id'].split(':')[2]}" in bad: st['badcol']+=1; continue
                byc[ref].append((cd[0][1],v,p,c['id'])); st['cand']+=1
sel=[]
for ch,L in byc.items():
    vc=collections.Counter(); seen=set(); k=0; pool=L[:]
    while pool and k<A.per_char:
        pool.sort(key=lambda t:(vc[t[1]],-t[0])); t=pool.pop(0)
        if (t[1],t[2]) in seen: continue
        seen.add((t[1],t[2])); vc[t[1]]+=1; sel.append(dict(ch=ch,cov=t[0],vol=t[1],page=t[2],id=t[3])); k+=1
json.dump(sel,open(A.out,'w'),ensure_ascii=False); print(dict(st),len(sel),'cells',len(byc),'chars')
