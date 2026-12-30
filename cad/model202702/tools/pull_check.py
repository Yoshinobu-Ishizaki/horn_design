"""Hop の抜差を抜いていくとき、まわりの部品に当たらないかの概算。表示で記録した形(output/viewer_registry)を読み、表面の点どうしの距離を測る。

指示があったときだけ動かす(CLAUDE.md)。値は概算(三角形の頂点と面の点。0.3 ほどの誤差がある)。

    timeout 300 uv run python cad/model202702/tools/pull_check.py [抜差の名前...]     # 印 GAP_CHECK_REQUESTED が要る
"""

import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from build123d import import_brep
from scipy.spatial import cKDTree

REG = Path(__file__).resolve().parents[3] / "output/viewer_registry"
SLIDES = {"bb_slide": ((-1, 0, 0), 26.0), "f_aux_slide": ((1, 0, 0), 32.0), "f_slide": ((1, 0, 0), 65.0), "main_slide": ((1, 0, 0), 54.0)}  # 向き、完全に抜ける量(中管の長さ)
STEP, NEAR = 3.0, 1.5


def points(shape, h=1.2):
    """表面の点。三角形を h ほどの間隔まで分ける。"""
    v, t = shape.tessellate(0.05, 0.2)
    v = np.array([tuple(p) for p in v])
    q = v[np.array(t)]
    out = [v]
    n = np.ceil(np.linalg.norm(q - np.roll(q, 1, axis=1), axis=2).max(axis=1) / h).astype(int)
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        i, j = i[i + j <= k] / k, j[i + j <= k] / k
        w = np.c_[1 - i - j, i, j]
        out.append(np.einsum("ab,cbd->cad", w, q[n == k]).reshape(-1, 3))
    return np.vstack(out)


def main():
    t0 = time.time()
    index = json.loads((REG / "index.json").read_text(encoding="utf-8"))["parts"]
    shapes = {n: import_brep(str(REG / i["file"])) for n, i in index.items() if i["faces"]}
    box = {n: np.array([[*b.min], [*b.max]]) for n, s in shapes.items() for b in [s.bounding_box()]}
    cloud = {}
    for name in sys.argv[1:] or SLIDES:
        d, travel = np.array(SLIDES[name][0], float), SLIDES[name][1]
        moving = [n for n in shapes if re.fullmatch(rf"{name}_(inner_tube_\d|ferrule_\d|bow)", n)]
        mp = np.vstack([points(shapes[n]) for n in moving])
        lo, hi = np.minimum(mp.min(0), (mp + travel * d).min(0)) - NEAR, np.maximum(mp.max(0), (mp + travel * d).max(0)) + NEAR
        near = [n for n in shapes if n not in moving and not n.startswith(f"{name}_outer") and (box[n][0] < hi).all() and (box[n][1] > lo).all()]
        print(f"{name}: 動く部品 {len(moving)}、近くの部品 {len(near)}({time.time() - t0:.0f} 秒)", flush=True)
        steps = np.arange(0, travel + 1e-9, STEP)
        for n in near:
            if n not in cloud:
                cloud[n] = points(shapes[n])
            c = cloud[n][((cloud[n] > lo - 2) & (cloud[n] < hi + 2)).all(1)]  # 動く範囲のまわりだけ
            if not len(c):
                continue
            tree = cKDTree(c)
            g = np.array([tree.query(mp + s * d, distance_upper_bound=5, workers=-1)[0].min() for s in steps])
            if g[1:].min() < NEAR:
                i = int(g[1:].argmin()) + 1
                hit = steps[1:][g[1:] < 0.4]
                print(f"  {n}: 差し込み {g[0]:.2f}、最小 {g[i]:.2f}(抜き {steps[i]:.0f})" + (f"、抜き {hit[0]:.0f} から当たる" if len(hit) else ""), flush=True)


if __name__ == "__main__":
    main()
