"""model_horner の管体組立の管(2026-12-20)。作り方は model_a103 の tubes.py と同じ。

主管補助管 = main_aux_tube: 第 4 の 2 階左下のねじった枝管(model202611 の valve4_knuckle.twisted_knuckle_2f をそのまま動かしたもの)の先から、
主管抜差の中管 1 の開いた端へ。a103 の main_aux_tube と同じ作り: 両端に直線 MAIN_AUX_STRAIGHT(枝管側は枝管の軸の向き、
中管側は +X)、中管の端と MAIN_AUX_GAP 離す。間は G2 の 5 次 Bézier で、H0・H1 は 1 刻みで、最小曲げ半径 MIN_BEND 以上の最短を探す。

    uv run python cad/model_horner/ocp/tubes.py     # H の探索の結果を印字
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, ROOT / "cad/valves/ocp", ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

OD, ID = 12.8, 12.0
MAIN_AUX_STRAIGHT, MAIN_AUX_GAP = 5.0, 1.0  # a103 と同じ
MIN_BEND = 10.0  # 最小曲げ半径の下限(a103 と同じ決め方)
MAIN_AUX_H = (5, 5)  # (H0, H1)。2026-12-20: 輪を描く (48, 42)(芯線 144.44)はユーザーが却下。主管の中管 1 を +11 ずらし(slides.X_SHIFT)、
# 輪を描かない(曲がりの合計 < 95°)形で H を 1 刻みで探した最短: 最小曲げ半径 10.98、芯線 47.46


def g2_bezier(s, d0, e, d1, h0, h1):
    """s で向き d0 の直線から、e で向き d1 の直線へ、G2 連続でつなぐ 5 次 Bézier の制御点(a103 の tubes.g2_bezier と同じ)。"""
    s, d0, e, d1 = (np.asarray(v, float) for v in (s, d0, e, d1))
    return [tuple(v) for v in (s, s + h0 * d0, s + 2 * h0 * d0, e - 2 * h1 * d1, e - h1 * d1, e)]


def _bezier_pts(ctrl, n=801):
    from math import comb

    P = np.array(ctrl)
    t = np.linspace(0, 1, n)[:, None]
    k = len(P) - 1
    return sum(comb(k, i) * t**i * (1 - t) ** (k - i) * P[i] for i in range(k + 1))


def _min_radius_and_len(ctrl):
    p = _bezier_pts(ctrl)
    d1 = np.gradient(p, axis=0)
    d2 = np.gradient(d1, axis=0)
    k = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    return 1.0 / k.max(), float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def v4_f2_225_exit():
    """第 4 の 2 階左下のねじった枝管の出口の端面の中心と外向きの軸(ワールド)。model202611 の valve4_knuckle の式(kp1_2f・solve_2f・
    exit_axis_world)で、第 4 を model_horner の位置へ動かした分(valve_layout.v4_move)を足す。"""
    import valve4_knuckle as V
    import valve_layout as VL
    from knuckle import L2

    th, ps = V.solve_2f()
    u = np.array(V.exit_axis_world(th, ps, V.HOLE_ANGLE))
    e = np.array(V.kp1_2f()) + L2 * u
    return e + np.array([VL.V4_X - VL.V4_X_202611, VL.V4_Y, VL.V4_DZ]), u


def main_aux_ends():
    """(枝管の出口 e、直線の先 s、向き d、中管側の直線の始め ee、中管の手前の端 q、中管へ入る向き din)。"""
    import bow_plane as BPL
    import slides

    e, d = v4_f2_225_exit()
    s = e + MAIN_AUX_STRAIGHT * d
    (y1, _), _, sgn = slides.SLIDES["main_slide"]
    q = np.array([slides.open_x("main_slide", 1) - sgn * MAIN_AUX_GAP, y1, BPL.A * y1 + BPL.B])
    din = np.array([float(sgn), 0.0, 0.0])
    return e, s, d, q - MAIN_AUX_STRAIGHT * din, q, din


def _turn_deg(ctrl):
    p = _bezier_pts(ctrl)
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    return float(np.degrees(np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)).sum()))


# 主管補助管の曲線部(2026-12-20 ユーザー指示「それぞれの直線の近辺で折れて見えます。K2最小化でなだらかにしたい」):
# 5 次 (H 5, 5) は直線の近くで曲げ半径が 11 まで下がり、中ほどで 47 まで戻る(K2 2.098)。7 次の Bézier にして、両端は G2(直線の向きに
# 2 点ずつ、端の曲率 0)、中の 2 点 P3・P4 と H0・H1 を自由にし、直線も含めた芯線の正規化 RMS 曲率 K2(doc/eval_curvature)を
# 最小化した(最小曲げ半径 10 以上、曲がりの合計 150° 以下。Nelder-Mead)。K2 1.896、最小曲げ半径 16.79、曲げ半径はほぼ 22〜25 でそろう。
# 主管の中管 1 を +4 にした(2026-12-20)ので求め直した: K2 2.032、最小曲げ半径 12.18、芯線 43.79(H1 は下限 0.5 に当たる)。+11 のときは上の値と
# MAIN_AUX_K2 = (1.7075, 1.8194, (59.2885, 0.8419, 68.0034), (65.433, 0.4139, 76.6305))。
# 値は main_aux_ends() の端に対するもの。端が動いたら optimize_main_aux_k2() で求め直す。
# 主管の中管 1 を +13.25 にした(2026-12-20 ユーザー指示「主管頭と中管を +X へ移動して稼ぐ」)ので求め直した: K2 1.890、最小曲げ半径 16.00、芯線 50.542
# (+12 では K2 1.891・16.41・49.526)。+4 のときは (5.5169, 0.5000, (61.4357, -0.5673, 77.5375), (71.0056, 0.1468, 77.0039))
MAIN_AUX_K2 = (1.6688, 2.0299, (59.2937, 0.1934, 68.3715), (66.7688, 0.3796, 76.5637))  # (H0, H1, P3, P4)


def main_aux_ctrl7(h0, h1, p3, p4):
    _, s, d, ee, _, din = main_aux_ends()
    return [tuple(v) for v in (s, s + h0 * d, s + 2 * h0 * d, np.asarray(p3, float), np.asarray(p4, float),
                               ee - 2 * h1 * din, ee - h1 * din, ee)]


def optimize_main_aux_k2(trials=6):
    """MAIN_AUX_K2 を求め直す。戻り値 (K2, (H0, H1, P3, P4))。"""
    from scipy.optimize import minimize

    sys.path.insert(0, str(ROOT / "doc/eval_curvature"))
    from eval_curvature import k2

    e, s, d, ee, q, din = main_aux_ends()

    def unpack(x):
        return x[0], x[1], x[2:5], x[5:8]

    def f(x):
        if x[0] < 0.5 or x[1] < 0.5:
            return 1e3
        c = main_aux_ctrl7(*unpack(x))
        r, _ = _min_radius_and_len(c)
        pen = (0 if r >= MIN_BEND else 100 * (MIN_BEND - r)) + (100 if _turn_deg(c) > 150 else 0)
        P = np.vstack([np.linspace(e, s, 30)[:-1], _bezier_pts(c, 1601), np.linspace(ee, q, 30)[1:]])
        return k2(P) + pen

    x = np.r_[4, 4, s + (ee - s) * 0.4 + 6 * d, ee - (ee - s) * 0.4 - 6 * din]
    best = None
    for t in range(trials):
        x0 = x if best is None else best.x + np.random.default_rng(t).normal(0, 1.0, 8)
        r = minimize(f, x0, method="Nelder-Mead", options=dict(maxiter=20000, maxfev=20000, xatol=1e-4, fatol=1e-7, adaptive=True))
        if best is None or r.fun < best.fun:
            best = r
    h0, h1, p3, p4 = unpack(best.x)
    return best.fun, (h0, h1, tuple(p3), tuple(p4))


def search_main_aux_h(hmax=40, max_turn=95.0):
    """H0・H1 を 1 刻みで、最小曲げ半径 MIN_BEND 以上・曲がりの合計 max_turn 未満(輪を描かない)で Bézier が最短になる組。
    戻り値 (H0, H1, 最小曲げ半径, Bézier の長さ)。"""
    _, s, d, ee, _, din = main_aux_ends()
    best = None
    for h0 in range(1, hmax + 1):
        for h1 in range(1, hmax + 1):
            c = g2_bezier(s, d, ee, din, h0, h1)
            r, ln = _min_radius_and_len(c)
            if r >= MIN_BEND and _turn_deg(c) < max_turn and (best is None or ln < best[3]):
                best = (h0, h1, r, ln)
    return best


def _sweep_tube(e):
    """辺 e 1 本に沿って、外径 OD・内径 ID の輪の断面を BRepOffsetAPI_MakePipe(DiscreteTrihedron)で掃引した管。
    a103 は外と内の円を別々に掃引して引いたが、主管補助管の Bézier では引き算が空になった(2026-12-20)。輪の面を 1 回で掃引すれば正しい。"""
    from build123d import Circle, Plane, Solid, Wire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GeomFill import GeomFill_Trihedron

    path = Wire([e])
    sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * (Circle(OD / 2) - Circle(ID / 2))).face()
    mp = BRepOffsetAPI_MakePipe(path.wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
    mp.Build()
    return Solid.cast(mp.Shape())


def main_aux_tube():
    """主管補助管の形と芯線。"""
    from build123d import Bezier, Line, Wire

    e, s, d, ee, q, din = main_aux_ends()
    ctrl = main_aux_ctrl7(*MAIN_AUX_K2)  # 前は 5 次: g2_bezier(s, d, ee, din, *MAIN_AUX_H)
    from build123d import Compound

    tp = lambda v: tuple(float(x) for x in v)  # noqa: E731
    edges = [Line(tp(e), tp(s)), Bezier(*[tp(c) for c in ctrl]), Line(tp(ee), tp(q))]
    return Compound([_sweep_tube(x) for x in edges]), Wire(edges)


# F 管 4(2026-12-20 ユーザー指示「F 管 4 を設計。V4 の 2 階左上の C 字の枝管から出て F 管抜差中管 2 へつながる。中管の先端とは 1 の隙間。a103 と似た感じで、
# 中間部はベル内円をオフセットしたライン」「V4 側の直線を通ってベル平面に平行な平面内にベルに沿ったカーブを収める」「両端は少なくとも 5mm の直線」「まず芯線だけ描く」):
#   直線 F4_STRAIGHT(第 4 の C 字の出口から +X)→ つなぎ 1(7 次ベジェ、両端 G2)→ 円弧(ベル内円を内側へ F4_OFFSET ずらした円を、V4 側の直線を通り
#   ベル芯線平面に平行な平面へ移したもの、+X 側をワールドの y F4_ARC_Y[0] → [1] へ時計回り)→ つなぎ 2(同)→ 直線 F4_STRAIGHT(−X 向き、中管 2 の先端から F4_GAP)。
#   つなぎは K2 最小(scratch f4.py)。F4_J = (a, a2, b, b2, P3, P4): 始点側 P1 = S + a·d、P2 = S + (a + a2)·d + h·n(h は曲率から)、終点側も同じ。
#   円弧 y 20 → −100: つなぎ 1 K2 1.277・最小 R 30.88(平面からのずれ 0.0001)、つなぎ 2 K2 1.260・最小 R 51.76、芯線 308.11。ベル芯線平面からの平面のずれ −1.453
F4_STRAIGHT, F4_GAP, F4_OFFSET = 5.0, 1.0, 6.4 + 3.4
F4_ARC_Y = (20.0, -100.0)
F4_J1 = (0.5, 9.7887, 0.5112, 22.423, (99.7376, 63.0935, 51.062), (112.5857, 46.7539, 52.3483))
F4_J2 = (0.5, 15.3969, 0.6162, 18.3795, (98.375, -134.3204, 66.9185), (69.5466, -136.4021, 85.7471))


def f4_circle():
    """(中心, 円の面の 2 軸 ex・ey, 半径, 法線): F 管 4 の円弧の円。"""
    import body_layout as BL
    import valve_layout as VL
    from make_centerline import RI, geometry

    M = BL.bell_matrix()
    R3, T3 = M[:3, :3], M[:3, 3]
    c3 = R3 @ np.r_[np.array(geometry(rot_z=BL.BELL_ROT_Z)["c"]), 0.0] + T3
    ex, ey = R3 @ np.array([1.0, 0, 0]), R3 @ np.array([0, 1.0, 0])
    n3 = np.cross(ex, ey)
    a0 = np.array(VL.c_knuckle_exit(VL.V4_X, VL.V4_Y, 34.0 + VL.V4_DZ))
    return c3 - ((c3 - a0) @ n3) * n3, ex, ey, RI - F4_OFFSET, n3


def f4_centerline():
    """F 管 4 の芯線(第 4 の出口 → F 管抜差の中管 2 の手前)。"""
    from build123d import Bezier, Line, ThreePointArc, Wire

    import bow_plane as BPL
    import slides as SL
    import valve_layout as VL

    c, ex, ey, r, _ = f4_circle()
    circ = lambda th: c + r * (np.cos(th) * ex + np.sin(th) * ey)  # noqa: E731
    tan_cw = lambda th: np.sin(th) * ex - np.cos(th) * ey  # noqa: E731
    th = np.linspace(-np.pi / 2, np.pi / 2, 200001)
    yy = c[1] + r * (np.cos(th) * ex[1] + np.sin(th) * ey[1])
    t0, t1 = (th[np.argmin(abs(yy - y))] for y in F4_ARC_Y)
    X = np.array([1.0, 0, 0])
    a0 = np.array(VL.c_knuckle_exit(VL.V4_X, VL.V4_Y, 34.0 + VL.V4_DZ))
    s1 = a0 + F4_STRAIGHT * X
    (_, y2), _, _ = SL.SLIDES["f_slide"]
    e0 = np.array([SL.open_x("f_slide", 2) + F4_GAP, y2, BPL.A * y2 + BPL.B])
    s2 = e0 + F4_STRAIGHT * X

    def join(S, dS, kS, nS, E, dE, kE, nE, x):
        a, a2, b, b2, p3, p4 = x
        hS, hE = kS * 7 * a * a / 6, kE * 7 * b * b / 6
        return [S, S + a * dS, S + (a + a2) * dS + hS * nS, np.array(p3), np.array(p4), E - (b + b2) * dE + hE * nE, E - b * dE, E]

    p0, p1 = circ(t0), circ(t1)
    z = np.zeros(3)
    q1 = join(s1, X, 0.0, z, p0, tan_cw(t0), 1 / r, (c - p0) / r, F4_J1)
    q2 = join(p1, tan_cw(t1), 1 / r, (c - p1) / r, s2, -X, 0.0, z, F4_J2)
    T = lambda v: tuple(float(x) for x in v)  # noqa: E731
    return Wire([Line(T(a0), T(s1)), Bezier(*[T(q) for q in q1]), ThreePointArc(T(p0), T(circ((t0 + t1) / 2)), T(p1)),
                 Bezier(*[T(q) for q in q2]), Line(T(s2), T(e0))])


# F 管 3(2026-12-21 ユーザー指示「F 管抜差 1 の右側に例によって 1mm の隙間を空け直線を 5mm。V1 の 1 階右上枝管出口につなげる直線 5。芯線だけ書く」):
#   F 管抜差の中管 1 の開いた端(+X、x 40)から F3_GAP 離れて直線 F3_STRAIGHT(+X)→ U(7 次ベジェ、両端 G2)→ 直線 F3_STRAIGHT(−X)→ 第 1 の 1 階右上の枝管
#   (valve1_knuckle_L2_135)の出口 (52.5, 10, 17)(+X 向き)。2 本の直線はどちらも X に平行なので、U はそれらを含む平面(法線 (0, 0.6017, 0.7987))の中。
#   F3_U = (a, a2, b, b2, P3 の (X, v), P4 の (X, v)): P1 = S + a·X、P2 = S + (a + a2)·X、P5 = E + (b + b2)·X、P6 = E + b·X(端の曲率 0)、
#   P3・P4 = S + 平面の座標(X と、平面の中で X に直交する v)。直線も含めた芯線の K2 最小(scratch f3.py): K2 3.247、最小曲げ半径 46.44、U 173.147、x 最大 107.49
F3_GAP, F3_STRAIGHT = 1.0, 5.0
F3_V1_EXIT = (52.5, 10.0, 17.0)
# 2026-12-21 ユーザー指示「U の形が XY に投影したとき F 管 4 の芯線の XY 投影のオフセットに見えるように」→「+X 方向の張り出し量を規制して見栄えを判断」:
# x の最大の上限ごとに K2 最小(最小曲げ半径 25 以上、scratch f3d.py)。上限 100 / 95 / 90 / 85 で K2 3.285 / 3.364 / 3.504 / 3.754、
# F 管 4 との XY の距離 37〜58 / 42〜59 / 47〜60 / 50〜62。ユーザー指示「90 を採用」: K2 3.504、最小曲げ半径 25.00、U 147.422。
# 前は制限なし (0.6635, 28.9885, 0.5, 25.8979, (91.0595, 0.6257), (90.0139, 108.0704))(x 最大 107.49)
# 2026-12-21 ユーザー指示「F 抜差 2 中管 2 と芯線が交錯するので Z を上げる。芯線間距離を 6.4 + 6.8 + 0.2 に」: 平面の U では中管 2 の軸から 2.20(x 89.8)。
# 窓の形の +Z の山を足すだけでは H 14.0 で K2 5.0〜7.8・最小 R 4.7〜11.6 になるので、P3・P4 を平面の法線(+Z 寄り)の向きにも動かせるようにして、
# 中管 2 の軸(線分)との距離 ≥ 13.4・x 最大 ≤ 90・最小曲げ半径 ≥ 25 で K2 最小(scratch f3e.py): K2 3.650、最小曲げ半径 25.00、距離 13.400、
# U 150.878、平面からの最大のずれ 11.60。P3・P4 = (X, v, 法線)。平面の U は (0.645, 24.4506, 0.5, 22.9614, (59.4792, 3.1068), (61.5992, 106.1471))
# 2026-12-21 ユーザー指示「F 抜中 1 の近くで吹込管及び主管中 2 と干渉しているのでその部分の Z は下げる。X 方向から見たとき S 字状、あるいは W 状に周辺を
# 干渉を避けて迂回。今 Bb の J 字管とも干渉する距離。W 状の迂回は必須かな」: P3・P4 をワールドで自由にした 7 次ベジェ、芯線の距離 吹込管・J 字管 ≥ 13.0
# (6.4 + 6.4 + 0.2)、主管中管 2・F 抜差 2 中管 2 ≥ 13.4(6.4 + 6.8 + 0.2)、x 最大 ≤ 90、最小曲げ半径 ≥ 25 で K2 最小(scratch f3f.py):
# K2 3.748、最小曲げ半径 25.00、余裕 吹込管 1.32・主管中管 2 1.58・F 抜差 2 中管 2 0.00・J 字管 3.90。X から見て z は 82 → 17 へ下がる一方(W は要らない)、
# 中管 2 の下を通る。前(中管 2 の上を越える案)は (4.3751, 19.9335, 5.3776, 55.462, (58.373, 18.4631, -1.6537), (32.0965, 45.2098, 40.7125))(平面の座標)
F3_U_WORLD = True  # 中の制御点はワールドの座標
# 道の切り替え(2026-12-21 ユーザー指示「次数を上げて(上を越える)形を求めるが、最終的には Z の低い方で回避したほうが曲げが素直になってオリジナルの
# Horner よりも良いという結論に持っていくので、今の形は必ず再現できるようにする」): "low" = 中管 2 の下を通る今の形(7 次、採用)、"high" = 実物の Horner と同じく
# F 抜差 2 中管 2 の上を越える比較用の形。F3_ROUTES[道] = (a, a2, b, b2, (中の制御点, ...))。中の点の数で次数が決まる(2 点で 7 次)
F3_ROUTE = "low"
F3_ROUTES = {
    "low": (5.7435, 55.8824, 5.0326, 42.4659, ((87.629, -43.3994, 17.6924), (87.9831, -42.8745, 22.7123))),
    # 上を越える形(9 次、2026-12-21、scratch f3i.py): 同じ条件で K2 4.360、最小曲げ半径 25.00(下限)、主管中管 2・F 抜差 2 中管 2・J 字管で余裕 0、吹込管 0.49。
    # 7 次では解けない(J 字管と −1.9〜−2.9、最小 R 13〜16)
    "high": (7.151, 36.0382, 5.5982, 32.5379, ((106.6764, -74.7972, 17.958), (73.1091, 8.6368, 99.535), (101.6366, -3.2475, 56.3421), (86.811, -28.6078, 29.1485))),
}
F3_U = F3_ROUTES[F3_ROUTE][:4] + F3_ROUTES[F3_ROUTE][4]  # 前の書き方(P3, P4 が 2 つ)との互換


def f3_centerline(route=None):
    """F 管 3 の芯線(F 管抜差の中管 1 の手前 → 第 1 の 1 階右上の出口)。route: F3_ROUTES の道(既定は F3_ROUTE)。"""
    from build123d import Bezier, Line, Wire

    import bow_plane as BPL
    import slides as SL

    (y1, _), _, _ = SL.SLIDES["f_slide"]
    X = np.array([1.0, 0, 0])
    a0 = np.array([SL.open_x("f_slide", 1) + F3_GAP, y1, BPL.A * y1 + BPL.B])
    s = a0 + F3_STRAIGHT * X
    bx = np.array(F3_V1_EXIT)
    e = bx + F3_STRAIGHT * X
    v = (e - s) - ((e - s) @ X) * X
    v /= np.linalg.norm(v)
    nrm = np.cross(X, v)
    nrm = nrm if nrm[2] >= 0 else -nrm
    a, a2, b, b2, mid = F3_ROUTES[route or F3_ROUTE]
    P = (lambda c: np.array(c, dtype=float)) if F3_U_WORLD else (lambda c: s + c[0] * X + c[1] * v + (c[2] if len(c) > 2 else 0.0) * nrm)  # noqa: E731
    q = [s, s + a * X, s + (a + a2) * X, *[P(c) for c in mid], e + (b + b2) * X, e + b * X, e]
    T = lambda u: tuple(float(x) for x in u)  # noqa: E731
    return Wire([Line(T(a0), T(s)), Bezier(*[T(c) for c in q]), Line(T(e), T(bx))])


def body_tubes() -> list[tuple[str, object]]:
    return [("main_aux_tube", main_aux_tube()[0]), ("f_tube_4", f4_tube()), ("f_tube_3", f3_tube())]


def f3_tube(route=None):
    """F 管 3 の管(外径 12.8 / 内径 12.0、芯線の区間ごとに掃引。2026-12-21 ユーザー指示「管にしたものを viewer に出す」)。"""
    from build123d import Compound

    return Compound([_sweep_tube(e) for e in f3_centerline(route).edges()])


def f4_tube():
    """F 管 4 の管(外径 12.8 / 内径 12.0、芯線の区間ごとに掃引。2026-12-20 ユーザー指示「F 管 4 を管にする」)。"""
    from build123d import Compound

    return Compound([_sweep_tube(e) for e in f4_centerline().edges()])


if __name__ == "__main__":
    e, s, d, ee, q, din = main_aux_ends()
    print("branch exit", np.round(e, 3), "axis", np.round(d, 4), "→ inner tube end", np.round(q, 3))
    r, ln = _min_radius_and_len(main_aux_ctrl7(*MAIN_AUX_K2))
    print(f"degree 7 (K2 min): min bend radius {r:.2f}, Bezier length {ln:.3f}, centerline {ln + 2 * MAIN_AUX_STRAIGHT:.3f}")
