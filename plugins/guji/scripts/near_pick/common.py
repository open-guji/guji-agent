"""near_pick 共用：书表、各仓路径、工作目录。

各仓默认是本仓旁边的兄弟目录（`../open-guji-cv` 等），可用环境变量改：
NEAR_CV、NEAR_SCADA、NEAR_MANAGER、NEAR_BOOK_TEXT。工作目录是当前目录，中间文件放 `d2/`。
读中心库用 guji-scada 的 `build_near_steps`（令牌由它从环境变量取，本仓不碰令牌）。
"""
import os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                     # guji-agent 仓根
def repo(env, name):
    return Path(os.environ.get(env) or ROOT.parent / name).resolve()
CV = repo("NEAR_CV", "open-guji-cv")
SCADA = repo("NEAR_SCADA", "guji-scada")
MANAGER = repo("NEAR_MANAGER", "guji-manager")
BOOK_TEXT = repo("NEAR_BOOK_TEXT", "book-text")
WORK = Path.cwd()
D2 = WORK / "d2"; D2.mkdir(exist_ok=True)

BOOKS = {"995ejelvk0": "全唐文", "96mid1ogzk": "殿本總目", "988g3f0wsu": "史記", "988g89tszv": "漢書",
         "988g25ri0x": "後漢書", "988g44mdch": "三國志", "98y4ks162q": "全上古文", "988mhdsvsz": "康熙字典",
         "99k3i35yww": "脈經", "98y6h42f41": "朱楓林集", "988g14m9dw": "宋書"}
#: 文渊阁系列（共用 glyph_sim_wyg 嵌入）；选字页、训练默认只做这几部
WYG = ["988g89tszv", "988g14m9dw", "988g25ri0x", "988g44mdch", "988g3f0wsu"]
SHORT = {w[-2:]: n for w, n in BOOKS.items()}

def scada():
    sys.path[:0] = [str(SCADA / "scripts"), str(SCADA)]
    import build_near_steps as B
    return B

def registry():
    """cv 登记表 + 文意表 → guji_scada.near_steps.Registry，和 SCADA 同一口径。"""
    import json, glob
    sys.path.insert(0, str(SCADA))
    from guji_scada.near_steps import Registry
    wf = glob.glob(str(CV / "config/**/wenyi.json"), recursive=True)
    return Registry(json.load(open(CV / "config/near_groups/v2.json")), json.load(open(wf[0])) if wf else None)

def pua(c):
    return bool(c) and (0xE000 <= ord(c) <= 0xF8FF or ord(c) >= 0xF0000)
