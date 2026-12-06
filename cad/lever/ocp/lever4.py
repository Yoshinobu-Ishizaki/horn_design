"""第 4 レバー(2026-12-06)。z = 34 の面(第 4 レバーホルダの溝の中央)で芯線を作図する。

- 芯線の最初の円弧: 半径 ARC_R = 12。鍵管(外径 lever2.HOLE_D = 5、軸は第 4 レバーホルダの R4 の中心、Z 向き)の表面に外から接し、
  中心は鍵管の軸から右上(+X から 30°)に 12 + 2.5 = 14.5 の位置。角度は中心から見て +X を 0° とし、165° から 260° まで(反時計回り)。
  鍵管の表面に接する点は 210° の点。
- 直線(2026-12-06): 円弧の 165° の端から、円弧の接線の向き(円弧から離れる側)に長さ LINE_L = 15。
- 直線 2(260° の端の接線 5)は 2026-12-06 にやめた(スプラインを円弧に直接つなぐ)。芯線の向きは直線の先 → 165° の端 → 円弧 → 260° の端。
- ベアリングへ(2026-12-06、to_bearing): 第 4 の回転子のベアリング(補助)の球の中心から、円筒の軸の向き(+Y)の直線。直線の先は円筒の端面から
  BEARING_LINE_BEYOND = 10(球の中心から bearing.ROD_END + 10)。
  円弧の 260° の端と直線の先を、両端 G2 の 5 次ベジェのスプラインでつなぐ(円弧の側は曲率 1/12、直線の側は 0)。
  制御点: P1 = P0 + a·t0、P2 = P0 + (2a + s1)·t0 + (5/4)·a²/12·n0(n0 は円弧の中心へ。G2 の条件)、P3 = P5 + (2b + s2)·r、P4 = P5 + b·r。
  a・b・s1・s2 は、曲率が円弧(1/12)を超えず、補助管 bb_return の外面との距離が CLEAR_MIN = 4 以上で、曲げのエネルギー ∫κ² ds が最小の値。
- ソリッド(2026-12-06、lever_solid): 芯線(直線 + 円弧 + スプライン + ベアリングの直線)に沿って φROD_D = 4 の円の断面でスイープし、
  鍵管と重なる部分は鍵管の外面(φ lever2.HOLE_D の円筒)で切る。
- 先端の斜めのカット(2026-12-06): Z の向きに見て、直線の先(+Y 側の先端)で残りの厚さが TIP_T = 0.5 になるように、
  芯線に対して TIP_ANGLE = 20° の Z に平行な面で切り、X の小さい側を取る。
- ベアリング側の端(2026-12-06): ソリッドはベアリングの直線を円筒の端面から ROD_GAP = 5 の位置で切る(芯線は球の中心まで)。
  そこから円筒の端面までは φNECK_D = 3 の丸棒(2026-12-06)。

    表示はレバー周りの表示(cad/lever_bearing/ocp/bearing_on_valve2.py)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ARC_R = 12.0
ARC_DIR_DEG = 30.0  # 鍵管の軸から円弧の中心への向き(右上。45 → 30 2026-12-06)
ARC_FROM, ARC_TO = 165.0, 260.0  # 170 → 165、270 → 260(2026-12-06)
LINE_L = 15.0  # 165° の端からの接線の直線(20 → 15 2026-12-06)
BEARING_LINE_BEYOND = 10.0  # ベアリングの直線: 円筒の端面から先の長さ(2026-12-06。前は球の中心から 15)
ROD_D = 4.0  # レバーの断面の直径
NECK_D = 3.0  # φ4 の末端からベアリングの円筒の端面までの丸棒の直径
ROD_GAP = 5.0  # ソリッドのベアリング側の端: 円筒の端面からの距離
TIP_T, TIP_ANGLE = 0.5, 20.0  # 先端のカット: 先端での残りの厚さ、芯線との角度
CLEAR_MIN = 4.0  # スプラインと補助管 bb_return の外面との距離の下限


def arc_centre(pivot):
    """pivot: 鍵管の軸上の z = 34 の点。"""
    import lever2 as L

    d = ARC_R + L.HOLE_D / 2
    a = math.radians(ARC_DIR_DEG)
    return (pivot[0] + d * math.cos(a), pivot[1] + d * math.sin(a), pivot[2])


def centerline(pivot):
    """第 4 レバーの芯線: 直線(165° の端の接線、長さ LINE_L)+ 円弧(165°〜260°)。"""
    from build123d import CenterArc, Line, Plane, Wire

    c = arc_centre(pivot)
    arc = CenterArc((c[0], c[1]), ARC_R, ARC_FROM, ARC_TO - ARC_FROM)
    a = math.radians(ARC_FROM)
    p0 = (c[0] + ARC_R * math.cos(a), c[1] + ARC_R * math.sin(a))
    u = (math.sin(a), -math.cos(a))  # 反時計回りの円弧の接線 (-sin, cos) の逆(円弧から離れる向き)
    line = Line((p0[0] + LINE_L * u[0], p0[1] + LINE_L * u[1]), p0)
    return Plane.XY.offset(c[2]).location * Wire([line, arc])


def _bezier(P, n=400, points=False):
    import numpy as np
    from math import comb

    u = np.linspace(0, 1, n)[:, None]
    m = len(P) - 1
    B = lambda k, d: sum(comb(k, i) * u**i * (1 - u) ** (k - i) * d[i] for i in range(k + 1))  # noqa: E731
    D1 = [m * (P[i + 1] - P[i]) for i in range(m)]
    D2 = [(m - 1) * (D1[i + 1] - D1[i]) for i in range(m - 1)]
    d1, d2 = B(m - 1, D1), B(m - 2, D2)
    kap = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    if points:
        return B(m, P), kap, np.linalg.norm(d1, axis=1) / (n - 1)
    return kap


def to_bearing(cl, pivot, ball_centre, obstacle, rod_dir=(0.0, 1.0, 0.0)):
    """芯線 cl の円弧の終点(260°)からベアリングの直線の先へ G2 のスプライン + ベアリングの直線(球の中心へ)。
    obstacle: (芯線の Wire, 外半径) よける管(補助管 bb_return)。戻り値: (Wire, 情報)。"""
    import numpy as np
    from build123d import Bezier, Line, Wire
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    import bearing as B

    arc = cl.edges()[-1]
    p0 = np.array(list(arc.position_at(1)))
    t0 = np.array(list(arc.tangent_at(1)))
    cc = np.array(arc_centre(pivot))
    n0 = (cc - p0) / np.linalg.norm(cc - p0)
    k0 = 1 / ARC_R
    c = np.asarray(ball_centre, float)
    r = np.asarray(rod_dir, float) / np.linalg.norm(rod_dir)
    p5 = c + (B.ROD_END + BEARING_LINE_BEYOND) * r
    ow, orad = obstacle
    tree = cKDTree(np.array([list(ow.position_at(u)) for u in np.linspace(0, 1, 4000)]))

    def pts(x):
        a, b, s1, s2 = x
        return [p0, p0 + a * t0, p0 + (2 * a + s1) * t0 + 1.25 * k0 * a * a * n0, p5 + (2 * b + s2) * r, p5 + b * r, p5]

    def ev(x):
        X, kap, ds = _bezier(pts(x), points=True)
        return kap, float((kap**2 * ds).sum()), float(tree.query(X)[0].min() - orad)

    def f(x):
        if min(x[0], x[1]) < 0.5:
            return 1e9
        kap, en, clr = ev(x)
        return en + 1e3 * max(0.0, kap.max() - k0 * (1 + 1e-6)) + 1e3 * max(0.0, CLEAR_MIN + 0.02 - clr)

    best = None
    for x0 in ([10, 15, 0, 0], [15, 15, 0, 0], [20, 10, 5, 5], [8, 20, 0, 5], [12, 25, 2, 2]):
        res = minimize(f, x0, method="Nelder-Mead", options=dict(maxiter=6000, xatol=1e-7, fatol=1e-10))
        if best is None or res.fun < best.fun:
            best = res
    P = pts(best.x)
    kap, en, clr = ev(best.x)
    spl = Bezier(*[tuple(map(float, q)) for q in P])
    w = Wire([spl, Line(tuple(map(float, p5)), tuple(map(float, c)))])
    return w, dict(x=best.x, spline_len=spl.length, min_R=1 / float(kap.max()), kap_ends=(float(kap[0]), float(kap[-1])), energy=en,
                   clear=clr, start=p0, end=p5, chord=float(np.linalg.norm(p5 - p0)))


def lever_solid(cl, to_bearing_wire, pivot):
    """芯線 cl(直線 + 円弧)と to_bearing の Wire をつないだ芯線に沿う φROD_D の丸棒。鍵管の外面で切る。"""
    from build123d import Align, Circle, Cylinder, Plane, Pos, Transition, Wire, extrude, sweep

    import lever2 as L

    import bearing as B
    from build123d import Line

    es = list(to_bearing_wire.edges())
    q0, q1 = es[-1].position_at(0), es[-1].position_at(1)  # ベアリングの直線: 先 → 球の中心
    end = q1 + (q0 - q1).normalized() * (B.ROD_END + ROD_GAP)
    path = Wire(list(cl.edges()) + es[:-1] + [Line(q0, end)])
    prof = Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2)
    rod = sweep(prof, path=path, transition=Transition.RIGHT)
    cut = Pos(*pivot) * Cylinder(L.HOLE_D / 2, 100, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    u = (q1 - q0).normalized()
    neck = extrude(Plane(origin=end, z_dir=u) * Circle(NECK_D / 2), amount=ROD_GAP)
    return (rod - cut - tip_cut(path)) + neck


def tip_cut(path):
    """先端(直線の先、+Y 側)の斜めのカットで取る部分(Z に平行な面の X の小さい側、直線の範囲だけ)。"""
    import numpy as np
    from build123d import Align, Box, Plane

    tip = np.array(list(path.position_at(0)))
    d = -np.array(list(path.tangent_at(0)))  # 先端へ向かう芯線の向き
    nx = np.array([d[1], -d[0], 0.0])  # 芯線に直角、X の大きい側
    if nx[0] < 0:
        nx = -nx
    a = math.radians(TIP_ANGLE)
    p = tip + (ROD_D / 2 - TIP_T) * nx  # 先端で X の大きい側の面から TIP_T
    e = -math.cos(a) * d - math.sin(a) * nx  # 先端から根元へ、X の小さい側へ寄っていく
    m = np.cross(e, [0, 0, 1.0])
    if m @ nx > 0:
        m = -m
    L = (ROD_D - TIP_T) / math.sin(a) + 2
    pl = Plane(origin=tuple(p - 3 * e), x_dir=tuple(e), z_dir=tuple(m))
    return pl * Box(L + 3, 4 * ROD_D, 3 * ROD_D, align=(Align.MIN, Align.CENTER, Align.MIN))
