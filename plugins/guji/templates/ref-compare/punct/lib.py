import re, json, os
BT='/home/user/bt/Book/w/s/u/988g3f0wsu/default'
TERM='，。、；：？！'
QUOTE='「」『』'
HANZI=re.compile(r'[㐀-鿿\U00020000-\U0002ffff-]')
VAR=str.maketrans({'爲':'為','髙':'高','衞':'衛','槩':'概','隂':'陰','歩':'步','恠':'怪','嵗':'歲','歳':'歲','㑹':'會','徃':'往','竒':'奇','賔':'賓','髪':'髮','舎':'舍','啓':'啟','説':'說','衆':'眾','羣':'群','綉':'繡','逺':'遠','𫝊':'傳','脩':'修','叀':'惠','恵':'惠','悳':'德','徳':'德','斉':'齊','麤':'粗','刦':'劫','刼':'劫','鬭':'鬥','鬬':'鬥','讐':'讎','閒':'間','牀':'床','啇':'商','并':'並','祕':'秘','濵':'濱','秪':'祇','兇':'凶','妬':'妒','効':'效','観':'觀','関':'關','闗':'關','茍':'苟','聼':'聽','覩':'睹','盖':'蓋','葢':'蓋','䟱':'懼','垔':'堙','𤣥':'玄','玆':'茲','嶽':'岳','懐':'懷','吕':'呂','隐':'隱','顔':'顏','逹':'達','覔':'覓','䖍':'虔','鴈':'雁','勑':'敕','裏':'裡','崑':'崙','於':'于','乃':'迺','才':'纔','内':'內','册':'冊','歴':'歷','暦':'曆','旣':'既','巳':'已','己':'已','曰':'日','異':'异','為':'為','後':'后','裏':'里','裡':'里','采':'採','并':'並','兼':'兼'})
def norm(c): return c.translate(VAR)

def load_ours(v):
    """returns list of dict(c,u,note,a) in reading order, and punct map u->(before,after)"""
    ch=json.load(open(f'{BT}/{v:02d}.char.json'))
    cells=[]
    for pg in ch['pages']:
        for col in pg['columns']:
            for cell in col['cells']:
                a=cell['a']
                cells.append(dict(c=cell['c'],u=cell['u'],note=a.endswith(('a','b')),a=a,page=pg['page'],col=col['col']))
    p=json.load(open(f'{BT}/{v:02d}.punct.json'))
    pm={}
    for x in p['punctuations']:
        b=pm.setdefault(x['u'],['',''])
        if x['pos']=='before': b[0]+=x['mark']
        else: b[1]+=x['mark']
    return cells,pm,p
def dump_punct(p):
    J=lambda x: json.dumps(x,ensure_ascii=False,separators=(', ',': '))
    lines=['{']
    keys=list(p)
    for n,k in enumerate(keys):
        comma=',' if n<len(keys)-1 else ''
        if k=='punctuations':
            lines.append('  "punctuations": [')
            for j,e in enumerate(p[k]):
                lines.append('    '+J(e)+(',' if j<len(p[k])-1 else ''))
            lines.append('  ]'+comma)
        else:
            lines.append(f'  {J(k)}: {J(p[k])}{comma}')
    lines.append('}')
    return '\n'.join(lines)+'\n'
