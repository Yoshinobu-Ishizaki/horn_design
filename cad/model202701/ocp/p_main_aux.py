"""Pine の主管補助管: 第 4 の 2 階左下の斜め上げの枝管から、+Z へ上がりながら +X へ向きを変えて、主管抜差の中管 1 まで。

芯線は 直線 START + 7 次ベジェ + 直線 END(ベジェの両端は曲率 0)。ベジェは、曲率の最大と変化がいちばん少ない物を選ぶ。まわりの部品との隙間は計算しない。寸法は仮。
"""

from __future__ import annotations

import model202701  # noqa: F401  (import のパスを足す)
import p_route as R
from shape_cache import memo, part

START, END = 4.0, 5.0  # 枝管の側・主管の側の直線(桂がかぶる)
A_MIN = 2.0  # ベジェの端の制御点の間隔の下限


def ends():
    """(枝管の口の中心, 外向き, 主管 1 の管の端, 中管へ入る向き)。"""
    import p_slides
    import p_valve4

    return (*p_valve4.port("F2_225"), *p_slides.tube_end("main_slide", 1))


@memo("pine_main_aux_curve")
def curve():
    """p_route.wire に渡す dict: points(曲げの始まり → 終わり)、t0、t1、最小半径。"""
    import numpy as np
    from scipy.interpolate import BPoly
    from scipy.optimize import differential_evolution

    p0, d0, p1, d1 = (np.array(v, float) for v in ends())
    a, b = p0 + START * d0, p1 - END * d1
    u = np.linspace(0, 1, 201)

    def shape(x):
        s, e = np.cumsum(x[:2]), np.cumsum(x[2:4])
        c = np.array([a, a + s[0] * d0, a + s[1] * d0, x[4:7], x[7:10], b - e[1] * d1, b - e[0] * d1, b])
        f = BPoly(c[:, None], [0, 1])
        v, acc = f(u, 1), f(u, 2)
        sp = np.linalg.norm(v, axis=1)
        return f(u), sp, np.cross(v, acc) / sp[:, None] ** 3

    def cost(x):
        _, sp, k = shape(x)
        kn = np.linalg.norm(k, axis=1)
        ds = (sp[1:] + sp[:-1]) / 2 * u[1]
        return 100 * kn.max() + 10 * float(np.sum(np.sum(np.diff(k, axis=0) ** 2, axis=1) / ds)) + 0.002 * float(ds.sum())

    lo, hi = np.minimum(a, b) - [10, 25, 5], np.maximum(a, b) + [10, 5, 10]
    x = differential_evolution(cost, [(A_MIN, 20.0)] * 4 + list(zip(lo, hi)) * 2, seed=0, popsize=12, maxiter=600, tol=1e-8).x
    p, _, k = shape(x)
    return {"points": [tuple(q) for q in p[::10]], "t0": tuple(d0), "t1": tuple(d1), "rmin": float(1 / np.linalg.norm(k, axis=1).max())}


def wire():
    """芯線(ワールド)。枝管の口 → 主管の中管 1 の手前。"""
    from build123d import Line, Vector, Wire

    p0, _, p1, _ = (Vector(*v) for v in ends())
    e = R.wire(curve()).edges()[0]
    return Wire([Line(p0, e @ 0), e, Line(e @ 1, p1)])


@part("pine_main_aux")
def parts():
    return {"main_aux_tube": R.tube(wire())}


if __name__ == "__main__":
    import p_main_aux as P

    w = P.wire()
    print("長さ", w.length, "最小 R", P.curve()["rmin"], "点", [tuple(round(float(c), 1) for c in q) for q in P.curve()["points"]][::4])
