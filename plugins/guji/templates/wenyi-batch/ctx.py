"""取待判格的前后文并出两路盲判材料（通用版，不写死字组与书）。
用法：python3 ctx.py <cells.json> <book-text 书目录> <候选字，如 己已巳> <输出目录> [前后字数=25]
cells.json：[{"vol":"061","cell":"061:61:5:2","u":11971,"machine":"已","ref":"巳"},…]（u 用 `guji uid show <册> --cell <格> --json` 取，pending-stats 的 cells.tsv 没有 u）
book-text 书目录：<book-text>/Book/v/k/0/<书id>/default/（只要用到的册的 <册>.char.json；浅克隆整库 11G，可稀疏检出）。
输出：ctx.json、blindA.txt（原序）、blindB.txt（打乱序，idx 仍是原编号）。两路材料里不含机器字、整理本字。
"""
import json, random, sys
cells, D, cand, out = sys.argv[1], sys.argv[2].rstrip('/') + '/', sys.argv[3], sys.argv[4].rstrip('/') + '/'
N = int(sys.argv[5]) if len(sys.argv) > 5 else 25
L = json.load(open(cells)); cache = {}; res = []
for c in L:
    v = c['vol']
    if v not in cache:
        d = json.load(open(D + v + '.char.json'))
        cache[v] = [ce for p in d['pages'] for col in p['columns'] for ce in col['cells']]
    seq = cache[v]
    i = [k for k, x in enumerate(seq) if x['u'] == c['u']]
    if not i: print('MISSING', c); continue
    i = i[0]
    c['cur'] = seq[i]['c']
    c['L'] = ''.join(x['c'] for x in seq[max(0, i - N):i]); c['R'] = ''.join(x['c'] for x in seq[i + 1:i + N + 1])
    res.append(c)
json.dump(res, open(out + 'ctx.json', 'w'), ensure_ascii=False, indent=0)
P = f"""任务：古籍整理。下面每条是一处文字，该处原字辨认不清，只可能是「{'」「'.join(cand)}」之一（另可答「無字」）。已把该处遮成【？】，前后各 {N} 字为上下文。

请只依据上下文文意（词义、语法、对句、干支、典故、固定搭配），独立判断该处是哪个字。要求：
- 不联网、不看别的文件、不猜测别人怎么判；每条独立判断。
- 在人名、字号、地名、书名里，isname 记 1；两读都说得通，both 记 1。
- conf：high（文意几乎唯一）／mid／low。why：一句白话，必须引用上下文里的原词。

只输出 JSON 数组，每项 {{"idx":编号,"char":"字|無字","conf":"high|mid|low","both":0或1,"isname":0或1,"why":"…"}}，不要别的文字。

"""
def blk(it): return P + "\n".join(f"{k}\t{o['L']}【？】{o['R']}" for k, o in it)
idx = list(enumerate(res)); open(out + 'blindA.txt', 'w').write(blk(idx))
r = idx[:]; random.Random(7).shuffle(r); open(out + 'blindB.txt', 'w').write(blk(r))
print(len(res), '格；两个子会话各读 blindA.txt／blindB.txt，写 outA.json／outB.json')
