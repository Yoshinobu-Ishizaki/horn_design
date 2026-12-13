"""model_a103 の植込どうしをつなぐ管(外径 12.8 / 内径 12.0)。どの管も、第 4 の口の表示用の枝管(ケースの外面から 4.5)の先から始める
(2026-12-13: 口の枝管と 1 本続きにしたら、枝管の出口の境界線が見えなくなった、ユーザー指摘)。曲がる所は、両端の直線と G2 連続の
5 次 Bézier(両端の 2 つの制御点を直線の上に置く)。制御点の間隔 H0・H1 は、芯線の最小曲げ半径が最大になる値(探した値を書いておく)。

- v4_to_v3_bb(): 第 4 の 4 番(B♭ 迂回への出口、-X 向き)→ 第 3 の 2 階(B♭ 管の階、Z 34)の左の枝管(+Y へ曲げたもの)の先。
  -X の直線を X = -17.5 まで、間は Bézier(Z の高さの差もここで付ける。H0 13.5・H1 4.5)、第 3 の枝管へ -Y の直線 5(2026-12-13)。
- v4_to_v3_f(): 第 4 の 3 番(F からの回収口、120°)→ 第 3 の 1 階(F 管の階、Z 17)の左の枝管の先。第 4 側の直線 5、第 3 側の直線 5、
  間は Bézier で、平面で見て円弧状に回り込み、第 4 から見て Z が下がっていく。第 3 側で強く曲がる(H0 29・H1 10。+Y の張り出しは最初の半分)(2026-12-13)。
- v1_bb_out_elbow(): 第 1 の 2 階(B♭ 管の階)の右(+X)の枝管の先につなぐ L 字の管。+X の直線 5、半径 9 の円弧、-Y の直線 5(2026-12-13)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad/valves/ocp"))

OD, ID = 12.8, 12.0
X_STRAIGHT_END = -17.5
END_STRAIGHT = 5.0
H0, H1 = 13.5, 4.5  # v4_to_v3_bb の Bézier(0.5 刻みで探した。最小曲げ半径 10.935)
F_START_STRAIGHT, F_H0, F_H1 = 5.0, 29.0, 10.0  # v4_to_v3_f(2026-12-13: 第 4 側の直線 10 → 5、第 3 側で強く曲がるよう H1 を 10 に抑え、y ≤ 81.7(張り出しは前と同じ)で最小曲げ半径が最大の H0 = 29(0.5 刻み)。最小曲げ半径 15.56、いちばん曲がるのは t = 0.93。前は 10・18.5・27.5)
ELBOW_STRAIGHT, ELBOW_R = 5.0, 9.0  # v1_bb_out_elbow


def v3_left_knuckle_end(level: int = 1):
    """第 3 の左(+Y へ曲げた、ケースの座標の 45° の)枝管の先の端(ワールド)。level 1 = B♭ 管の階(Z 34)。"""
    import valve_row as VR
    from knuckle import D1, L2
    from valve_case import SPACING, Z_LOW

    c = D1 / math.sqrt(2)
    z = Z_LOW + (level - 1) * SPACING
    return (VR.VALVES["valve3"] - c, c + L2, VR.Z_TOP - z)


def v4_port(no: int):
    """第 4 の口 no の、表示用の枝管の先の点と向き(ワールド)。"""
    import valve4 as V4
    import valve_layout as L

    a = math.radians(L.V4_ROT + V4.PORTS[L.PORT_NO[no]])
    r = V4.R_OUT + V4.STUB_LEN
    d = (math.cos(a), math.sin(a), 0.0)
    return (L.V4_X + r * d[0], L.V4_Y + r * d[1], L.V4_Z), d


def g2_bezier(s, d0, e, d1, h0, h1):
    """s で向き d0 の直線から、e で向き d1 の直線へ、G2 連続でつなぐ 5 次 Bézier の制御点。"""
    return [s, tuple(s[i] + h0 * d0[i] for i in range(3)), tuple(s[i] + 2 * h0 * d0[i] for i in range(3)),
            tuple(e[i] - 2 * h1 * d1[i] for i in range(3)), tuple(e[i] - h1 * d1[i] for i in range(3)), e]


def _tube(points_and_edges):
    from build123d import Wire

    path = Wire(points_and_edges)
    return pipe(path, OD) - pipe(path, ID), path


def v4_to_v3_bb():
    from build123d import Bezier, Line

    p0, _ = v4_port(4)
    s = (X_STRAIGHT_END, p0[1], p0[2])
    e0 = v3_left_knuckle_end(1)
    e = (e0[0], e0[1] + END_STRAIGHT, e0[2])
    ctrl = g2_bezier(s, (-1.0, 0.0, 0.0), e, (0.0, -1.0, 0.0), H0, H1)
    return _tube([Line(p0, s), Bezier(*ctrl), Line(e, e0)])


def v4_to_v3_f():
    from build123d import Bezier, Line

    p0, d = v4_port(3)
    s = tuple(p0[i] + F_START_STRAIGHT * d[i] for i in range(3))
    e0 = v3_left_knuckle_end(2)
    e = (e0[0], e0[1] + END_STRAIGHT, e0[2])
    ctrl = g2_bezier(s, d, e, (0.0, -1.0, 0.0), F_H0, F_H1)
    return _tube([Line(p0, s), Bezier(*ctrl), Line(e, e0)])


def v1_bb_out_elbow():
    from build123d import Line, ThreePointArc

    import valve_layout as L
    import valve_row as VR

    (x, y, z), _ = L.knuckle_end(VR.VALVES["valve1"], "knuckle_L1_135")  # +X 向き
    a = (x + ELBOW_STRAIGHT, y, z)
    c = (a[0], y - ELBOW_R)  # 円弧の中心
    m = (c[0] + ELBOW_R / math.sqrt(2), c[1] + ELBOW_R / math.sqrt(2), z)
    b = (c[0] + ELBOW_R, c[1], z)
    e = (b[0], b[1] - ELBOW_STRAIGHT, z)
    return _tube([Line((x, y, z), a), ThreePointArc(a, m, b), Line(b, e)])


def pipe(path, d: float):
    """円断面(直径 d)を path に沿って掃引した中実。build123d の sweep(MakePipeShell)はこの曲線で失敗したので、
    model202611 の吹込管の支柱(mouthpipe_stay.py)と同じく BRepOffsetAPI_MakePipe(DiscreteTrihedron)を使う。"""
    from build123d import Circle, Plane, Solid
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GeomFill import GeomFill_Trihedron

    sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * Circle(d / 2)).face()
    mp = BRepOffsetAPI_MakePipe(path.wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
    mp.Build()
    return Solid.cast(mp.Shape()) if isinstance(Solid.cast(mp.Shape()), Solid) else Solid(mp.Shape())


def min_bend_radius(path, n: int = 2000) -> float:
    """Bézier の部分の、芯線の最小曲げ半径(数値で)。"""
    import numpy as np

    e = path.edges()[1]
    t = np.linspace(0, 1, n + 1)
    X = np.array([tuple(e.position_at(tt)) for tt in t])
    d = np.gradient(X, t, axis=0)
    dd = np.gradient(d, t, axis=0)
    return 1.0 / (np.linalg.norm(np.cross(d, dd), axis=1) / np.linalg.norm(d, axis=1) ** 3).max()
