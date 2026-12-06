"""第 4 レバー(2026-12-06)。z = 34 の面(第 4 レバーホルダの溝の中央)で芯線を作図する。

- 芯線の最初の円弧: 半径 ARC_R = 12。鍵管(外径 lever2.HOLE_D = 5、軸は第 4 レバーホルダの R4 の中心、Z 向き)の表面に外から接し、
  中心は鍵管の軸から右上(+X から 30°)に 12 + 2.5 = 14.5 の位置。角度は中心から見て +X を 0° とし、165° から 260° まで(反時計回り)。
  鍵管の表面に接する点は 210° の点。
- 直線(2026-12-06): 円弧の 165° の端から、円弧の接線の向き(円弧から離れる側)に長さ LINE_L = 15。
- 直線 2(2026-12-06): 円弧の 260° の端から、接線の向き(円弧から離れる側)に長さ LINE2_L = 5。
  芯線の向きは直線の先 → 165° の端 → 円弧 → 260° の端 → 直線 2 の先。
- ベアリングへ(2026-12-06、to_bearing): 第 4 の回転子のベアリング(補助)の球の中心から、円筒の軸の向き(+Y)の直線。直線の先は円筒の端面から
  BEARING_LINE_BEYOND = 10(球の中心から bearing.ROD_END + 10)。
  直線 2 の先と、その直線の先を、両端 G2(直線につなぐので両端の曲率 0)の 5 次ベジェのスプラインでつなぐ。
  制御点: 直線 2 の先 P0 から接線の向きに a・2a、直線の先 P5 から逆向きに b・2b(G2 の条件)。a・b は曲率の最大が最小になる値。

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
LINE2_L = 5.0  # 260° の端からの接線の直線(10 → 5 2026-12-06)


def arc_centre(pivot):
    """pivot: 鍵管の軸上の z = 34 の点。"""
    import lever2 as L

    d = ARC_R + L.HOLE_D / 2
    a = math.radians(ARC_DIR_DEG)
    return (pivot[0] + d * math.cos(a), pivot[1] + d * math.sin(a), pivot[2])


def centerline(pivot):
    """第 4 レバーの芯線: 直線(165° の端の接線、長さ LINE_L)+ 円弧(165°〜260°)+ 直線 2(260° の端の接線、長さ LINE2_L)。"""
    from build123d import CenterArc, Line, Plane, Wire

    c = arc_centre(pivot)
    arc = CenterArc((c[0], c[1]), ARC_R, ARC_FROM, ARC_TO - ARC_FROM)
    a = math.radians(ARC_FROM)
    p0 = (c[0] + ARC_R * math.cos(a), c[1] + ARC_R * math.sin(a))
    u = (math.sin(a), -math.cos(a))  # 反時計回りの円弧の接線 (-sin, cos) の逆(円弧から離れる向き)
    line = Line((p0[0] + LINE_L * u[0], p0[1] + LINE_L * u[1]), p0)
    b = math.radians(ARC_TO)
    p1 = (c[0] + ARC_R * math.cos(b), c[1] + ARC_R * math.sin(b))
    v = (-math.sin(b), math.cos(b))  # 反時計回りの円弧の接線(円弧から離れる向き)
    line2 = Line(p1, (p1[0] + LINE2_L * v[0], p1[1] + LINE2_L * v[1]))
    return Plane.XY.offset(c[2]).location * Wire([line, arc, line2])


def _bezier(P, n=400):
    import numpy as np
    from math import comb

    u = np.linspace(0, 1, n)[:, None]
    m = len(P) - 1
    B = lambda k, d: sum(comb(k, i) * u**i * (1 - u) ** (k - i) * d[i] for i in range(k + 1))  # noqa: E731
    D1 = [m * (P[i + 1] - P[i]) for i in range(m)]
    D2 = [(m - 1) * (D1[i + 1] - D1[i]) for i in range(m - 1)]
    d1, d2 = B(m - 1, D1), B(m - 2, D2)
    kap = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    return kap


def to_bearing(cl, ball_centre, rod_dir=(0.0, 1.0, 0.0)):
    """芯線 cl の終点(直線 2 の先)からベアリングの直線の先へ G2 のスプライン + ベアリングの直線(球の中心へ)。
    戻り値: (Wire, 情報)。"""
    import numpy as np
    from build123d import Bezier, Line, Wire
    from scipy.optimize import minimize

    p0 = np.array(list(cl.position_at(1)))
    t0 = np.array(list(cl.tangent_at(1)))
    c = np.asarray(ball_centre, float)
    r = np.asarray(rod_dir, float) / np.linalg.norm(rod_dir)
    import bearing as B

    p5 = c + (B.ROD_END + BEARING_LINE_BEYOND) * r
    t1 = -r  # スプラインの終点での向き(球の中心へ向かう)
    chord = float(np.linalg.norm(p5 - p0))

    def pts(ab):
        a, b = ab
        return [p0, p0 + a * t0, p0 + 2 * a * t0, p5 - 2 * b * t1, p5 - b * t1, p5]

    res = minimize(lambda ab: float(_bezier(pts(ab)).max()) if min(ab) > 0.5 else 1e9, [chord / 5, chord / 5], method="Nelder-Mead")
    P = pts(res.x)
    kap = _bezier(P)
    spl = Bezier(*[tuple(map(float, q)) for q in P])
    w = Wire([spl, Line(tuple(map(float, p5)), tuple(map(float, c)))])
    return w, dict(a=float(res.x[0]), b=float(res.x[1]), spline_len=spl.length, min_R=1 / float(kap.max()), kap_ends=(float(kap[0]), float(kap[-1])),
                   start=p0, end=p5, chord=chord)
