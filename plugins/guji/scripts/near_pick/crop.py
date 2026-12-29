"""第 5 步：按 sha 取原图、裁出字图到 crops_<tag>/<序号>.png（可重跑，已裁的跳过）。

    python crop.py --tag p6 [--jobs 12]
"""
import argparse, io, json, os, time, urllib.request, collections as C
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from common import D2, WORK
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--jobs", type=int, default=12); a = ap.parse_args()
O = json.load(open(D2 / f"{a.tag}.json")); out = WORK / f"crops_{a.tag}"; out.mkdir(exist_ok=True)
by = C.defaultdict(list)
for i, o in enumerate(O): by[o["sha"][0]].append(i)
todo = [s for s in sorted(by) if not all((out / f"{i}.png").exists() for i in by[s])]
def f(s):
    for t in range(3):
        try:
            d = urllib.request.urlopen(urllib.request.Request(f"https://blob.open-guji.com/sha256/{s[:2]}/{s}.png", headers={"User-Agent": "guji"}), timeout=30).read(); break
        except Exception as e: r = repr(e)[:60]; time.sleep(1 + t)
    else: return r
    im = Image.open(io.BytesIO(d)).convert("L")
    for i in by[s]:
        o = O[i]; x, y, w, h = o["box"]; z = o["sha"][1] / im.width
        im.crop(tuple(int(q / z) for q in (x - 4, y - 4, x + w + 4, y + h + 4))).save(out / f"{i}.png")
    return "ok"
with ThreadPoolExecutor(a.jobs) as ex: print(len(todo), "张原图", C.Counter(ex.map(f, todo)))
