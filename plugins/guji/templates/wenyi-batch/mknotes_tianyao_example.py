import json,csv,collections
W={0:"天書，天賜之書",1:"與「順」對照，逆動則夭折",2:"從天運而逝，夭運亦可通",3:"天厲降疫於其身",4:"草木不夭，昆蟲咸遂",5:"不夭不札，承富壽",6:"代天理物，為天所子",7:"夭枉成詞，承上文",8:"物順成而無夭",9:"夭閼，摧折阻遏",10:"遘天禍，夭禍亦可",11:"江東之於天下",12:"得天而合於道",13:"天憲，朝廷法度",14:"天監保我子孫",15:"兄夭年，悼亡",16:"與「壽」對，夭",17:"同生繼夭，故慘戚",18:"聖資天縱",19:"夭閼盛年",20:"並早夭",21:"不幸早夭",22:"其不夭，天亦勉通",23:"才長命夭",24:"天庭，承鈞天",25:"夭閼泉塗",26:"天地，與長幼對",27:"天慈入道",28:"天地之氣，承畫天地",29:"生靈之夭札",30:"官天下，讓國",31:"未笄而夭命",32:"壽夭之數",33:"夭夭申申，語出論語",34:"不幸道夭",35:"夭壽之數",36:"夭夭申申，同上",37:"夭閼之痛，祭文悼亡",38:"天厲之災，驅疫",39:"使天下熙熙",40:"卒夭於鐘鼓，海鳥典故",41:"天官擾而吏擾",42:"慶自雲天",43:"夭其性而喪其真",44:"悲遽夭於先春",45:"先公而夭，年二十一",46:"天香氛氳",47:"不夭天年，乞歸",48:"夭亡，承罰夭",49:"夭閼，對桀跖龜壽",50:"夭矯，蛟屈伸貌",51:"夭斃，早死之痛"}
rows=json.load(open('gate.json'))
adm={}
for l in open('mine.jsonl'):
    p=json.loads(l)['payload']
    if p['admit_ok']: adm[p['cell']]=1
cm={'h':'high','m':'mid','l':'low'}
rank={'l':0,'m':1,'h':2}
by=collections.defaultdict(list)
for r in rows:
    a,b=r['A'],r['B']
    ch=a[0]
    conf=cm[min(a[1],b[1],key=lambda x:rank[x])]
    both=(a[2]=='1' or b[2]=='1')
    rel=r['cell'] in adm
    if rel:
        st='released'; s=f"两次文意都判{ch}；{W[r['k']]}；字形与{'整理本' if ch==r['ref'] else '机器首选'}同"
        d=f"两次独立文意判断（互不共享上下文）都判「{ch}」，把握都高：{W[r['k']]}。天夭刻形难分，按文意；所判字与{'整理本字' if ch==r['ref'] else '机器首选字'}一致，已按天夭文意口径放行。"
    else:
        st='pending'
        if a[0]!=b[0]: st='unsure'
        why=[]
        if both: why.append("两读皆通")
        if a[1]!='h' or b[1]!='h': why.append("把握不够高")
        if r['tier']=='B' and not rel: why.append("字形闸未过（整理本无字或字不同）")
        if r['tier']=='G': why.append("所判字与机器首选、整理本都不同，须看图")
        if r['tier']=='-' and not why: why.append("两次判断不够一致")
        s=f"文意倾向{ch}；{W[r['k']]}；未放行：{'、'.join(why)}"[:40]
        d=f"两次独立文意判断倾向「{ch}」（{W[r['k']]}）。未放行原因：{'、'.join(why) or '无'}。天夭刻形难分，留网站待审，人审时按文意并看图核。"
    by[r['册']].append(dict(册=r['册'],u=r['u'],格号=r['cell'],AI判=ch,置信=conf,状态=st,一句话=s,详情=d,检索='',出处='',档位='B' if rel else ''))
for v,L in by.items():
    with open(f'notes_{v}.tsv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(L[0]),delimiter='\t');w.writeheader();w.writerows(L)
print({v:len(L) for v,L in by.items()})
