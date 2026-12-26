"""model_milano の主管補助管: V5 の吹込管用の枝管(+Z へ 29.46° 上がる)から、1番管の直線の上(+Z 側)を越えて、主管抜差の中管 1 まで。

芯線は 4 次の B スプライン 1 本(曲率が連続)。両端はまっすぐ(V5 側 START、主管側 END)。曲げの強さとその変化を小さくし、
途中で −X へ向かわず、1番管との外面どうしの距離を GAP 以上、曲げ半径を RMIN 以上にする条件で解く。  # GAP_CHECK_REQUESTED(1番管だけ。ほかの部品とは計算しない)
解いた結果は solved/main_aux.json。つながりの位置・1番管・定数を変えたら `uv run python cad/model_milano/ocp/m_main_aux.py` で解き直す
(古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

SOLVED = HERE / "solved/main_aux.json"
BORE, WALL = 12.0, 0.4
GAP = 1.4
RMIN = 20.0
START, END = 5.0, 107.0  # 両端のまっすぐな部分。主管側は x −33 まで延ばし、曲げを −X の端に小さくまとめる(2026-12-26 ユーザー指示)
N_CTRL, N_S = 14, 301
LIFTS = (0.0, 10.0)  # 解き始めの形(2 通りから良い方)
W_K, W_DK = 1.0, 25.0  # 曲率、曲率の変化の重み


def ends():
    """(V5 の口の中心, 外向き, 主管 1 の管の端, 中管へ入る向き)。"""
    import math

    import m_slides
    import model_milano as M
    import valve4_knuckle as V4K
    import wing_valve as W
    from knuckle import D1, L2

    th, ps = V4K.solve()[:2]
    d = V4K.exit_axis_world(th, ps, W.PORTS["valve5"]["common"])
    a = math.radians(W.PORTS["valve5"]["common"])
    s = D1 + V4K.PULL_OUT
    x, y = M.WING_XY["valve5"]
    c = (x + s * math.cos(a), y + s * math.sin(a), W.Z)
    return (tuple(c[i] + L2 * d[i] for i in range(3)), d, *m_slides.tube_end("main_slide", 1))


def _branch1():
    """1番管の芯線の点と外半径(ベル側 → V4)。"""
    import m_branch1 as B
    import numpy as np
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    w = B.wire()
    u = np.linspace(0, 1, 500)
    return np.array([list(w.position_at(v)) for v in u]), diameter(np.minimum(TOTAL + u * w.length, X_END)) / 2 + WALL


def inputs():
    import m_branch1 as B

    return {"ends": [[round(float(v), 6) for v in p] for p in ends()], "branch1": B.inputs(), "port": list(B.port()),
            "const": [BORE, WALL, GAP, RMIN, START, END, N_CTRL, N_S, W_K, W_DK]}


def solve():
    import numpy as np
    from scipy.interpolate import BSpline
    from scipy.optimize import least_squares

    p0, d0, p1, d1 = (np.array(v, float) for v in ends())
    a, b = p0 + START * d0, p1 - END * d1
    deg = 4
    knots = np.r_[[0] * deg, np.linspace(0, 1, N_CTRL - deg + 1), [1] * deg]
    u = np.linspace(0, 1, N_S)
    B0 = BSpline.design_matrix(np.minimum(u, 1 - 1e-12), knots, deg).toarray()
    B1, B2 = (BSpline(knots, np.eye(N_CTRL), deg).derivative(n)(u) for n in (1, 2))
    q, rq = _branch1()
    r = BORE / 2 + WALL

    def ctrl(x):
        # 両端の 3 点ずつは端の直線の上に置く(向きと曲率 0 を守る)
        s, e = (np.cumsum(np.exp(v)) for v in (x[:2], x[2:4]))
        return np.r_[[a, a + s[0] * d0, a + s[1] * d0], x[4:].reshape(-1, 3), [b - e[1] * d1, b - e[0] * d1, b]]

    def curve(x):
        c = ctrl(x)
        p, v, w = B0 @ c, B1 @ c, B2 @ c
        sp = np.linalg.norm(v, axis=1)
        k = np.cross(v, w) / sp[:, None] ** 3
        gap = (np.linalg.norm(p[:, None] - q[None], axis=2) - rq).min(1) - r
        return p, v, sp, k, gap

    def resid(x):
        p, v, sp, k, gap = curve(x)
        ds = (sp[1:] + sp[:-1]) / 2 / (N_S - 1)
        t = v / sp[:, None]
        kn = np.linalg.norm(k, axis=1)
        return np.r_[(k[1:] * np.sqrt(ds)[:, None] * W_K).ravel(), (np.diff(np.cross(k, t), axis=0) / np.sqrt(ds)[:, None] * W_DK).ravel(),
                     np.maximum(GAP + 0.02 - gap, 0) * 3, np.maximum(kn - 1 / RMIN, 0) * 300, np.diff(sp) / sp.mean() * 0.2,
                     np.maximum(-t[:, 0], 0) * 100]  # 途中で −X へ向かわない(2026-12-26 ユーザー指示)

    # 大きく回り込む解に行かないよう、制御点を両端のまわりの箱に収める
    lo, hi = np.minimum(a, b) - 25, np.maximum(a, b) + 25
    bounds = (np.r_[np.full(4, -2.0), np.tile(lo, N_CTRL - 6)], np.r_[np.full(4, 3.5), np.tile(hi, N_CTRL - 6)])
    best = None
    for lift in LIFTS:
        m = np.linspace(0.2, 0.8, N_CTRL - 6)[:, None]
        c = np.array([a[0], b[1], b[2] + lift])  # 初めの形: a → c → b
        mid = (1 - m) ** 2 * a + 2 * m * (1 - m) * c + m**2 * b
        sol = least_squares(resid, np.r_[np.log([6.0, 8.0, 8.0, 10.0]), mid.ravel()], bounds=bounds, max_nfev=120)
        if best is None or sol.cost < best.cost:
            best = sol
    p, v, sp, k, gap = curve(best.x)
    kn = np.linalg.norm(k, axis=1)
    el = np.degrees(np.arcsin(v[:, 2] / sp))
    i, j, h = int(kn.argmax()), int(gap.argmin()), int(el.argmax())
    length = float(((sp[1:] + sp[:-1]) / 2).sum() / (N_S - 1)) + START + END
    info = {"cost": float(best.cost), "length": length, "rmin": float(1 / kn[i]), "rmin_at": p[i].round(1).tolist(), "gap_branch1": float(gap[j]), "gap_at": p[j].round(1).tolist(),
            "steepest_deg": float(el[h]), "steepest_at": p[h].round(1).tolist(), "lowest_deg": float(el.min()), "zmax": float(p[:, 2].max()), "y": [float(p[:, 1].min()), float(p[:, 1].max())], "xmin": float(p[:, 0].min()), "tx_min": float((v[:, 0] / sp).min())}
    return {"points": p[::6].round(6).tolist(), "info": info}


def centerline():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("主管補助管: 解いたときから、つながりの位置・1番管・定数のどれかが変わっている。uv run python cad/model_milano/ocp/m_main_aux.py で解き直す")
    return d["value"]


def wire():
    """芯線(ワールド)。V5 の口 → 主管の中管 1。"""
    from build123d import Line, Spline, Vector, Wire

    p0, d0, p1, d1 = (Vector(*v) for v in ends())
    pts = [Vector(*p) for p in centerline()["points"]]
    return Wire([Line(p0, pts[0]), Spline(*pts, tangents=(d0, d1)), Line(pts[-1], p1)])


@part("milano_main_aux")
def main_aux():
    """主管補助管(内径 12、板厚 0.4)。"""
    from build123d import Circle, Plane, sweep

    w = wire()
    pl = Plane(origin=w.position_at(0), z_dir=w.tangent_at(0))
    r = BORE / 2
    return sweep(pl * (Circle(r + WALL) - Circle(r)), path=w)


if __name__ == "__main__":
    import m_main_aux as A

    value = A.solve()
    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": A.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, v in value["info"].items():
        print(key, v)
