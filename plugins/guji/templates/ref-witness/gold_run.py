import csv,sys,time
from witness import look
rows=list(csv.DictReader(open('/mnt/project-files/QTW/refdiff-1210/人裁金标-ref_ocr_diff-147格.tsv'),delimiter='\t'))
f=open('witness_gold.tsv','w',buffering=1);w=csv.writer(f,delimiter='\t')
w.writerow(['vol','cell','ref','machine','human','wiki','wikiok','title'])
for x in rows:
    try: r=look(x['册'],x['格'])
    except Exception as e: r=None
    time.sleep(0.4)
    if not r or not r[3]: w.writerow([x['册'],x['格'],x['参校字'],x['机器字'],x['人裁字'],'','','']);continue
    out=r[3]; good=[o for o in out if o[3]>=2 and o[2]>=2] or out; o=good[0]
    w.writerow([x['册'],x['格'],x['参校字'],x['机器字'],x['人裁字'],o[1],f'{o[2]}/{o[3]}',o[0]])
