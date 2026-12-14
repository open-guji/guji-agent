import json,time,urllib.request,urllib.parse
UA='qtw-research/1.0'
def api(**p):
    p['format']='json';p['formatversion']='2'
    url='https://zh.wikisource.org/w/api.php?'+urllib.parse.urlencode(p)
    for i in range(8):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60).read())
        except urllib.error.HTTPError as e:
            time.sleep(3+i*5 if e.code==429 else 2)
        except Exception: time.sleep(3)
    return None
def search(phrase,n=3):
    r=api(action='query',list='search',srsearch='"%s"'%phrase,srnamespace=0,srlimit=n,srwhat='text')
    return [(h['title'],h['snippet']) for h in (r or {}).get('query',{}).get('search',[])]
