"""第 6 步：算字图嵌入，写 d2/<tag>E.npy。文渊阁用 glyph_sim_wyg（和训练同一个模型）。

    python embed.py --tag p6 [--model glyph_sim_wyg]
"""
import argparse, json, sys
import numpy as np
from PIL import Image
from common import CV, D2, WORK
sys.path.insert(0, str(CV))
from open_guji_cv.ops import model_blobs as mb
from open_guji_cv.clustering import sim_cnn
from open_guji_cv.clustering.normalize import normalize_patch
ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--model", default="glyph_sim_wyg"); a = ap.parse_args()
p = CV / f"models/{a.model}/model.pt"
if not p.exists(): mb.fetch_registry("model")
O = json.load(open(D2 / f"{a.tag}.json")); net = sim_cnn.load_net(str(p))
E = sim_cnn.embed(net, [normalize_patch(np.asarray(Image.open(WORK / f"crops_{a.tag}/{i}.png"))) for i in range(len(O))])
E /= np.linalg.norm(E, axis=1, keepdims=True); np.save(D2 / f"{a.tag}E.npy", E); print(E.shape)
