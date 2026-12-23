"""抜差を抜いたとき、動く部品(頭管・中管・桂)がほかの部品に当たらないかを調べる(2026-12-23 ユーザー指示「Bb3抜差とF管抜差は抜いた時に
管体に干渉しないかのチェックが必要」)。

形は、直前に model_horner.py を表示したときの保存済みの形(output/viewer_registry/<名前>.brep)から読む(組立は作らない)。
中管の先端が外管の開いた端から CLEAR 出るまで STEP ずつ動かし、三角形の上に細かく取った点どうしの最短距離で概算する。
近い組は、その位置で distance_to で確かめる。自分の外管と、その外管の奥につながる管は相手から除く。

    timeout 100 uv run python cad/model_horner/tools/pullout_check.py  # GAP_CHECK_REQUESTED
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
REG = ROOT / "output/viewer_registry"
sys.path.insert(0, str(ROOT / "src"))
SLIDES = {"Bb3": (0.0, -1.0, 0.0), "f_slide": (-1.0, 0.0, 0.0), "f2_slide": (1.0, 0.0, 0.0)}  # 名前の頭 → 抜く向き
CLEAR, STEP, NEAR, PITCH = 5.0, 2.5, 3.0, 1.0  # 抜けた先の余裕、刻み、表に出す距離、点の間隔
SKIP = ("centerline",)
MOVING_BRACES = {"Bb3": ("brace_bb3_ferrules", "brace_bb3_bow")}  # 頭管・桂に付いていて一緒に動く支柱


def points(shape):
    """三角形の上の点(間隔 PITCH 以下)。"""
    v, f = shape.tessellate(0.05, 0.2)
    v = np.array([[q.X, q.Y, q.Z] for q in v])
    t = v[np.array(f)]
    n = np.ceil(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2).max(axis=1) / PITCH).astype(int).clip(1, 400)
    out = [v]
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        m = i + j <= k
        a, b = i[m] / k, j[m] / k
        s = t[n == k]
        out.append((s[:, None, 0] * (1 - a - b)[None, :, None] + s[:, None, 1] * a[None, :, None] + s[:, None, 2] * b[None, :, None]).reshape(-1, 3))
    p = np.vstack(out)
    return p[np.unique(np.round(p / (PITCH / 2)).astype(int), axis=0, return_index=True)[1]]


def main():
    from build123d import Pos, import_brep
    from scipy.spatial import cKDTree

    t0 = time.time()
    names = list(json.loads((REG / "index.json").read_text())["parts"])
    shp = {n: import_brep(str(REG / f"{n}.brep")) for n in names if not any(k in n for k in SKIP)}
    box = {n: np.array([list(s.bounding_box().min), list(s.bounding_box().max)]) for n, s in shp.items()}
    pts: dict = {}
    print(f"{len(shp)} shapes read, {time.time() - t0:.0f} s", flush=True)
    only = [a for a in sys.argv[1:] if a in SLIDES] or list(SLIDES)
    for tag in only:
        d = np.array(SLIDES[tag])
        own = [n for n in shp if n.startswith(tag + "_") and "_brace" not in n] + [n for n in shp if n.startswith(MOVING_BRACES.get(tag, ("-",)))]
        outer = [n for n in own if "outer_tube" in n]
        mov = [n for n in own if "outer_tube" not in n and "dummy" not in n]
        end = max((box[n] @ d).max() for n in outer)  # 外管の開いた端
        tip = min((box[n] @ d).min() for n in mov if "inner_tube" in n)  # 中管の先端
        pull = end - tip + CLEAR
        lo = np.min([box[n][0] for n in mov], axis=0) + np.minimum(0, d * pull) - NEAR
        hi = np.max([box[n][1] for n in mov], axis=0) + np.maximum(0, d * pull) + NEAR
        obs = [n for n in shp if n not in own and (box[n][0] < hi).all() and (box[n][1] > lo).all()]
        for n in mov + obs:
            if n not in pts:
                pts[n] = points(shp[n])
        print(f"== {tag}: pull {pull:.1f} (inner tip {CLEAR:g} past the outer end), moving {mov}, {len(obs)} obstacles, {time.time() - t0:.0f} s", flush=True)
        steps = np.r_[np.arange(0, pull, STEP), pull]
        prof = {}  # 相手 → (刻みごとの最短距離, そのときの動く部品)
        for o in obs:
            q = pts[o]
            q = q[((q > lo) & (q < hi)).all(axis=1)]
            if len(q):
                tr = cKDTree(q)
                a = np.array([[tr.query(pts[m] + s * d, distance_upper_bound=15.0)[0].min() for m in mov] for s in steps])
                prof[o] = (a.min(axis=1), [mov[i] for i in a.argmin(axis=1)])
        rows = sorted(prof.items(), key=lambda kv: kv[1][0].min())
        for o, (r, ms) in rows[:9]:
            k = int(r.argmin())
            hit = f"; below 0.5 from pull {steps[np.argmax(r < 0.5)]:.1f}" if (r < 0.5).any() else ""
            print(f"  {o:38s} ~{r[k]:6.2f} at pull {steps[k]:5.1f} ({ms[k]}; pushed in {r[0]:.2f}, tip leaves the outer at {pull - CLEAR:.1f}: {np.interp(pull - CLEAR, steps, r):.2f}){hit}", flush=True)
        for o, (r, ms) in rows[:2]:
            k = int(r.argmin())
            mv = Pos(*map(float, steps[k] * d)) * shp[ms[k]]
            x = mv & shp[o] if r[k] < 1.0 else None
            print(f"  exact: {ms[k]} - {o} at pull {steps[k]:.1f}: {mv.distance_to(shp[o]):.3f}, overlap {sum(s.volume for s in x.solids()) if x else 0.0:.2f} mm3, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
