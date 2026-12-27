"""model_milano の主管補助管: V5 の吹込管用の枝管(+Z へ 33.77° 上がる)から、1番管の直線の上(+Z 側)を越えて、主管抜差の中管 1 まで。

芯線は一つの平面(V5 の枝管の先の軸と主管 1 の軸を含む)の中の L 字(2026-12-27 ユーザー指示)。2 本の軸が同じ平面に入るように、
主管 1 の y を m_slides で決めてある(V5 の枝管は折れ角 54°)。
形: 直線 START → 曲率が EASE_IN で 0 から 1/R へ → 半径 R の円弧 → 曲率が EASE_OUT で 0 へ → 直線 → 中管 1。
R は、2 本の軸のあいだに 90° の曲げがちょうど収まる値(約 54)。曲げを大きく、主管の側の直線を短くする(2026-12-27 ユーザー指示。前は R 25・直線 87)。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import memo, part  # noqa: E402

BORE, WALL = 12.0, 0.4
START = 5.0  # V5 の側のまっすぐな部分(桂が 4 かぶる)
EASE_IN, EASE_OUT = 25.0, 60.0  # 曲率が変わる部分の長さ(V5 の側・主管の側)
N = 2001


def ends():
    """(V5 の口の中心, 外向き, 主管 1 の管の端, 中管へ入る向き)。"""
    import m_slides
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve5"]
    c, d = W.raised_end("valve5")
    return ((x + c[0], y + c[1], c[2]), d, *m_slides.tube_end("main_slide", 1))


@memo("milano_main_aux_curve")
def curve():
    """dict: points(ワールド。曲げの始まり → 終わり)、R、straight(主管の側の直線)。"""
    import numpy as np
    from scipy.optimize import brentq

    p0, d0, p1, d1 = (np.array(v, float) for v in ends())
    u, v = (p1 - p0) @ d0, (p1 - p0) @ d1  # 平面の中の座標(d0 と d1 は直角)
    assert abs(d0 @ d1) < 1e-9 and np.linalg.norm(p0 + u * d0 + v * d1 - p1) < 1e-6, "V5 の枝管の軸と主管 1 の軸が同じ平面にない"
    ease = EASE_IN + EASE_OUT

    def bend(r):
        arc = r * np.pi / 2 - ease / 2
        s = np.linspace(0, ease + arc, N)
        k = np.interp(s, [0, EASE_IN, EASE_IN + arc, ease + arc], [0, 1 / r, 1 / r, 0])
        th = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * s[1]
        c = np.c_[np.cos(th), np.sin(th)]
        return np.r_[[[0, 0]], np.cumsum((c[1:] + c[:-1]) / 2, axis=0) * s[1]]

    r = brentq(lambda r: bend(r)[-1, 0] - (u - START), ease / np.pi, 2 * u)
    q = bend(r)
    pts = p0 + (START + q[:, :1]) * d0 + q[:, 1:] * d1
    return {"points": pts[:: (N - 1) // 25].tolist(), "R": float(r), "straight": float(v - q[-1, 1])}


def wire():
    """芯線(ワールド)。V5 の口 → 主管の中管 1。"""
    from build123d import Line, Spline, Vector, Wire

    p0, d0, p1, d1 = (Vector(*v) for v in ends())
    pts = [Vector(*p) for p in curve()["points"]]
    return Wire([Line(p0, pts[0]), Spline(*pts, tangents=(d0, d1)), Line(pts[-1], p1)])


@part("milano_main_aux")
def main_aux():
    """主管補助管(内径 12、板厚 0.4)。平面の中の芯線では build123d の sweep が失敗するので、F 管と同じ作り方にする。"""
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    w = wire()
    s = np.linspace(0, w.length, 41)
    return variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
