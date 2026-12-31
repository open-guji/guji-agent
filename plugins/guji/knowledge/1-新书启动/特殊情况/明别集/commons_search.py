import sys,json,time,urllib.request,urllib.parse,os
sys.path.insert(0,'/tmp/w')
out=json.load(open('/tmp/w/out.json'))
seen={};order=[]
for o in sorted([o for o in out if o['v'] is not None],key=lambda o:(o['s'],o['v'],o['p'])):
    b=o['base']
    if b and b not in seen and len(b)>=2:
        seen[b]=1;order.append(b)
done={}
fn='/tmp/w/commons_hits.jsonl'
if os.path.exists(fn):
    for l in open(fn):
        d=json.loads(l);done[d['q']]=1
f=open(fn,'a')
def q(t):
    p=urllib.parse.urlencode({'action':'query','list':'search','srsearch':t,'srnamespace':'6|14','srlimit':8,'format':'json'})
    for a in range(6):
        try:
            r=urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+p,headers={'User-Agent':'mbj-metadata-survey/0.1 (research)'})
            return [x['title'] for x in json.load(urllib.request.urlopen(r,timeout=40))['query']['search']]
        except Exception as e:
            time.sleep(20*(a+1))
    return None
for b in order:
    if b in done:continue
    r=q(b)
    if r is not None:
        f.write(json.dumps({'q':b,'hits':r},ensure_ascii=False)+'\n');f.flush()
    time.sleep(9)
