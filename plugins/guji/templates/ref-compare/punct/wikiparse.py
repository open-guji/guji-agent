import re
from lib import *
NOTE_T=('green','deepPink','DeepPink')
def expand(t):
    t=re.sub(r'\{\{header2?.*?\n\}\}','',t,flags=re.S|re.I)
    t=re.sub(r'\{\{footer.*?\}\}','',t,flags=re.S|re.I)
    t=re.sub(r'<ref>.*?</ref>','',t,flags=re.S)
    t=re.sub(r'<[^>]+>','',t)
    pat=re.compile(r'\{\{([^{}|]*)((?:\|[^{}]*)?)\}\}')
    def rep(m):
        name=m.group(1).strip(); args=m.group(2)[1:] if m.group(2) else ''
        first=args.split('|')[0] if args else ''
        if name in NOTE_T: return '\x01'+args+'\x02'
        if name in ('專','書','地','官','人'): return first
        if name=='刪': return first
        if name=='增': return ''
        if name in ('CBox','gap','Textquality','PD-old'): return ''
        return args if name in ('*','+','楷體','quote') else ''
    for _ in range(30):
        n=pat.sub(rep,t)
        if n==t: break
        t=n
    t=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',t)
    t=re.sub(r'^=+.*?=+\s*$','',t,flags=re.M)
    t=t.replace("'''",'').replace("''",'')
    return t
def parse(t):
    t=expand(t)
    ch=[];orig=[];note=[];pun={};inn=0
    for c in t:
        if c=='\x01': inn+=1
        elif c=='\x02': inn=max(0,inn-1)
        elif c=='\n':
            pun[len(ch)]=pun.get(len(ch),'')+'¶'
        elif HANZI.match(c) or c in '□○▣':
            ch.append(norm(c));orig.append(c);note.append(inn>0)
        elif c in TERM+QUOTE+'《》—…·':
            pun[len(ch)]=pun.get(len(ch),'')+c
    return ch,orig,note,pun
