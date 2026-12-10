#!/usr/bin/env python3
"""G1 体检页生成：exit_check.py 的 exit.json（+ 可选人审项、样例图）→ 自包含 HTML（无外链），可直接作为 Artifact 发布给用户。
用法：make_g1.py --exit exit.json --title "《书名》G1 体检" [--human human_review.json] [--notes notes.md] [--out g1.html]
  human_review.json：[{"vol":"003","page":89,"col":10,"why":"标题小字列","img":"相对路径或 data: URI(可选)"}]（书层办法无效的页，交人审）
  notes.md：给用户的一段话（本轮做了什么、没做到的、需要用户定什么）；缺省不显示。
发布：Artifact 的发布规则见 mcp 的 guide（先读 pages/design 两个主题）；本文件产出的 HTML 已内联样式，浅/深色自适应。
G1 线：整册放行≥90%、正文≥95%、col_exact≥0.95；三项都过才出「建议通过 G1」，否则页首写明差在哪一桶。
G1 结论仍须发给用户裁决（花钱/改方案/首发新书除外的流程事不问，G1 体检结论要问）。"""
import json,html,argparse
ap=argparse.ArgumentParser(); ap.add_argument('--exit',required=True); ap.add_argument('--title',required=True)
ap.add_argument('--human'); ap.add_argument('--notes'); ap.add_argument('--out',default='g1.html')
A=ap.parse_args(); d=json.load(open(A.exit)); e=html.escape
pc=lambda x:'—' if x is None else '%.1f%%'%(100*x)
def tile(name,val,line,ok,fmt=pc):
    c={True:'ok',False:'bad',None:'na'}[ok]
    return f'<div class="tile {c}"><div class="k">{name}</div><div class="v">{fmt(val)}</div><div class="s">线 {line}　{"达标" if ok else ("未达标" if ok is False else "未测")}</div></div>'
P=d['pass']; allok=all(v for v in P.values() if v is not None) and P['col_exact'] is not None
tiles=tile('整册放行',d['release'],'90%',P['release'])+tile('正文放行',d['body'],'95%',P['body'])+tile('单字切分 col_exact',d.get('col_exact'),'0.95',P['col_exact'],lambda x:'—' if x is None else '%.3f'%x)
rows=''.join(f'<tr><td>{e(v)}</td><td>{r["cells"]}</td><td><span class="bar"><i style="width:{100*r["release"]:.0f}%"></i></span> {pc(r["release"])}</td><td>{pc(r["body"])}</td><td>{e(str(r["codes"][0][0]) if r["codes"] else "-")}</td></tr>' for v,r in sorted(d['vols'].items()))
nx=''.join(f'<tr><td>{100*x["share"]:.1f}%</td><td>{e(x["code"])}</td><td>{e(x["advice"])}</td></tr>' for x in d['next'])
hr=''
if A.human:
    H=json.load(open(A.human)); hr='<h2>需要人审的页（书层办法无效）</h2><table><tr><th>册</th><th>页</th><th>列</th><th>原因</th><th>图</th></tr>'+''.join(f'<tr><td>{e(h["vol"])}</td><td>{h["page"]}</td><td>{h.get("col","")}</td><td>{e(h["why"])}</td><td>{"<img src=%s>"%chr(34)+e(h["img"])+chr(34)+">" if False else ("<img src=\""+e(h["img"])+"\" height=80>" if h.get("img") else "")}</td></tr>' for h in H)+'</table>'
nt='<div class="note">'+e(open(A.notes,encoding="utf-8").read()).replace('\n','<br>')+'</div>' if A.notes else ''
best=max(d['vols'].items(),key=lambda kv:kv[1]['body']); first='%s 册（正文放行最高 %s；仍须核该册切分最干净）'%(best[0],pc(best[1]['body']))
verdict='三项都过线，建议通过 G1。' if allok else '尚未过线：'+'；'.join(k for k,v in {'整册放行':P['release'],'正文放行':P['body'],'col_exact':P['col_exact']}.items() if v is not True)+'。下一步见下表。'
open(A.out,'w',encoding='utf-8').write(f'''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(A.title)}</title>
<style>:root{{--bg:#fff;--fg:#1d1d1f;--mut:#6e6e73;--card:#f5f5f7;--ok:#1a7f37;--bad:#c62828;--na:#8a8a8f;--ac:#0a64c8}}@media(prefers-color-scheme:dark){{:root{{--bg:#1c1c1e;--fg:#f2f2f7;--mut:#a1a1a6;--card:#2c2c2e;--ok:#4cc16a;--bad:#ff6b6b;--na:#8e8e93;--ac:#5aa9ff}}}}
body{{font:15px/1.6 -apple-system,"PingFang SC","Noto Sans CJK SC",sans-serif;background:var(--bg);color:var(--fg);max-width:880px;margin:2em auto;padding:0 1em}}
h1{{font-size:1.5em}}h2{{font-size:1.15em;margin-top:1.8em}}.tiles{{display:flex;gap:12px;flex-wrap:wrap}}.tile{{flex:1;min-width:200px;background:var(--card);border-radius:12px;padding:14px;border-top:4px solid var(--na)}}
.tile.ok{{border-color:var(--ok)}}.tile.bad{{border-color:var(--bad)}}.k{{color:var(--mut);font-size:.85em}}.v{{font-size:2em;font-weight:600}}.s{{color:var(--mut);font-size:.85em}}
table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--card);vertical-align:top}}.bar{{display:inline-block;width:90px;height:8px;background:var(--card);border-radius:4px;vertical-align:middle}}.bar i{{display:block;height:100%;background:var(--ac);border-radius:4px}}
.note{{background:var(--card);border-radius:10px;padding:12px;margin:1em 0}}.verdict{{font-weight:600;margin:1em 0}}</style></head><body>
<h1>{e(A.title)}</h1><div class="verdict">{e(verdict)}</div><div class="tiles">{tiles}</div>{nt}
<h2>各册</h2><table><tr><th>册</th><th>格数</th><th>整册放行</th><th>正文放行</th><th>最大未放行桶</th></tr>{rows}</table>
<h2>未放行原因与下一步</h2><table><tr><th>占正文格</th><th>原因码</th><th>下一步</th></tr>{nx}</table>{hr}
<h2>首册定型选哪一册（大套书分档，档位 1 只定型 1 册）</h2><p>建议：{first}。闸：切分验收硬闸过、页型声明写好；过了才进第二册。</p>
<h2>请你决定</h2><p>{"是否通过 G1，进入第二步铺开。" if allok else "继续按上表修，还是调整出口线/换册？（未过线时由 Claude 先自行推进，连续两轮无改善再来问你。）"}</p></body></html>''')
print('written',A.out)
