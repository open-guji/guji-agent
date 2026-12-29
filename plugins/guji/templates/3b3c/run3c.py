import os,sys,json,collections
sys.path.insert(0,'/home/user/open-guji/guji-manager/tools/dianjiao/entity_match')
import match as M
T={'people':'人','place':'地','office':'官','dynasty':'邦','reign':'時'}
D='/home/user/book-text/Book/i/0/x/988g25ri0x/default/'
alias=M.tsv(M.HERE+'/alias.tsv');annot=M.tsv(M.HERE+'/annotators.tsv')
era=M.era_of(os.environ.get('GUJI_BOOK_ERA'))   # 书的时代窗，汉书类填 han；不填＝不按时代卡
idx=M.build_index('/home/user/open-guji/book-index')
vols=sys.argv[1:]
tot=collections.Counter()
for v in vols:
    p=D+f'{v}.entity.json';j=json.load(open(p,encoding='utf8'))
    st=collections.Counter();n=0;samp=[]
    for e in j['entities']:
        t=T.get(e['type'])
        if not t: st['skip']+=1;continue
        e2=dict(e,tag=t);r=M.match(e2,idx,alias,annot,era);st[r['status']]+=1
        if r['status']=='matched' and r['n']==1 and not r.get('weak') and e.get('target',{}).get('status')!='matched':
            e['target']={'status':'matched','entity_id':r['cands'][0],'by':r['by']};n+=1
            if len(samp)<3: samp.append((e['text'],t,r['cands'][0]))
    if n: j['version']=j.get('version');j['text_version']='0.1.1'
    json.dump(j,open(p,'w',encoding='utf8'),ensure_ascii=False)
    print(v,len(j['entities']),dict(st),'written',n,samp,flush=True)
