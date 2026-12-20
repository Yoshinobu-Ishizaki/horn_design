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
MAIN_AUX_K2 = (5.5169, 0.5000, (61.4357, -0.5673, 77.5375), (71.0056, 0.1468, 77.0039))  # (H0, H1, P3, P4)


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


def body_tubes() -> list[tuple[str, object]]:
    return [("main_aux_tube", main_aux_tube()[0])]


if __name__ == "__main__":
    e, s, d, ee, q, din = main_aux_ends()
    print("branch exit", np.round(e, 3), "axis", np.round(d, 4), "→ inner tube end", np.round(q, 3))
    r, ln = _min_radius_and_len(main_aux_ctrl7(*MAIN_AUX_K2))
    print(f"degree 7 (K2 min): min bend radius {r:.2f}, Bezier length {ln:.3f}, centerline {ln + 2 * MAIN_AUX_STRAIGHT:.3f}")
