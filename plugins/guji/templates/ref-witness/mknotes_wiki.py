import csv,json,importlib.util,collections,sys
sys.path.insert(0,'/home/user/guji-manager')
spec=importlib.util.spec_from_file_location('wn','/home/user/guji-manager/tools/dianjiao/write_notes.py');wn=importlib.util.module_from_spec(spec);spec.loader.exec_module(wn)
D='/root/.guji-data/main/995ejelvk0/feedback/notes/'
BATCH='qtw-p01-wiki-20261214'
rows=list(csv.DictReader(open('witness.tsv'),delimiter='\t'))
last={}
for v in {x['vol'] for x in rows}:
    try:
        for l in open(D+v+'.jsonl'):
            r=json.loads(l); last[(v,r['u'])]=r
    except FileNotFoundError: pass
out=collections.defaultdict(list);stat=collections.Counter()
for x in rows:
    wc,ref,mach,ok=x['wiki'],x['ref'],x['machine'],x['wikiok']
    strong=bool(wc) and ok in('3/3','2/3')
    title=x['title']; url='https://zh.wikisource.org/wiki/'+title.replace(' ','_') if title else ''
    ctxs=(x['pre'][-4:]+'【'+wc+'】'+x['post'][:4]) if wc else ''
    if not wc:
        side='none'
    else: side='ref' if wc==ref else 'mach' if wc==mach else 'other'
    if strong and side=='ref':
        ai,conf,st=ref,'mid','pending'; s=f"维基文库作「{ref}」同参校；机器认「{mach}」；偏参校"; res='同字'; tail=f"维基文库《{title}》里这一处作「{wc}」，与参校字相同，与机器认的「{mach}」不同。"
    elif strong and side=='mach':
        ai,conf,st=mach,'mid','pending'; s=f"维基文库作「{mach}」同机器；参校「{ref}」；偏机器"; res='同字'; tail=f"维基文库《{title}》里这一处作「{wc}」，与机器认的字相同，与参校字「{ref}」不同。"
    elif strong:
        ai,conf,st='','low','unsure'; s=f"维基文库作「{wc}」，机器「{mach}」参校「{ref}」都不同，请看图"; res='异字'; tail=f"维基文库《{title}》里这一处作「{wc}」，与机器的「{mach}」、参校的「{ref}」都不同；可能是第三个字，也可能是对位偏了，请看图。"
    else:
        ai,conf,st='','low','unsure'; s="维基文库没找到可靠对上的原文，请看图"; res='查无' if not wc else '异字'; tail="维基文库查到的上下文只对上一部分，不能当证据。"
    det=tail+"回测：此前 147 格人裁里，维基同机器字时人裁同机器约九成二，同参校字时约七成（多是异体字被维基统一写法），所以只作参考，仍请看图定。"
    r=dict(册=x['vol'],u=x['u'],格号=x['cell'],AI判=ai,置信=conf,状态=st,一句话=s[:40],详情=det,检索=f"维基文库《{title}》|{res}|上下文 {ok} 字对上 {ctxs}" if title else "维基文库|查无|没有搜到对应上下文",出处=(f"{url} {ctxs}" if url and ctxs else ''))
    new=wn.row_to_note(r,'L3','claude-session',BATCH)
    old=last.get((x['vol'],int(x['u'])))
    if old:
        merged=dict(old);merged['trace']=old['trace']+new['trace'];merged['batch']=BATCH
    else: merged=new; stat['nonotes']+=1
    out[x['vol']].append(merged); stat[st]+=1
print(stat,{v:len(r) for v,r in out.items()}.__len__())
if len(sys.argv)>1 and sys.argv[1]=='apply':
    for v,R in out.items():
        with open(D+v+'.jsonl','a',encoding='utf-8') as f:
            for m in R: f.write(json.dumps(m,ensure_ascii=False)+'\n')
    print('files',' '.join(f'feedback/notes/{v}.jsonl' for v in sorted(out)))
