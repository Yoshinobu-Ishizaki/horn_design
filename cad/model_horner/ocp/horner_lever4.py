"""第 4 レバー(芯線・丸棒・鍵管・指板)。

形(2026-12-23、2026-12-22 ユーザー指示「ストロークをなるべく dahlia に近づけること、レバーが周囲の管にどの状態でも干渉しないこと、リンク機構の力伝達の効率性を考慮して、
1. 鍵管の軸の位置 2. 4 レバーの形状(ベアリング接続部の枝の出し位置)3. ローター回転子の基本の向き を同時に検討」):
- 鍵管の軸 P(fittings.lever4_holder_axis)= (42, 48)、レバー側の玉 B の XY = L_B (70, 58)(どちらも 2026-12-23)。連絡棒を回転子の足つきの腕(静止 −45° → +45°)と
  反対側の腕(静止 225° → 135°、ローターは逆回り)のどちらにつないでも、伝達角の sin の積の最小が 0.44 以上(Dahlia 0.41)。B の x を第 4 の軸の x 70 にそろえたので、
  2 つの腕は B から見て左右対称で、連絡棒の長さが同じになる。ストロークは 14.6・19.7(levers.lever4_press)。
- 芯線(1 本、枝なし。2026-12-23 ユーザー指示「分岐を止めて XY から見て L 字に曲がる部分の芯線が φ5 に接するように」): 親指板の直線(z 40)→ 短い 3 次元の 6 次ベジェ(l_spline)
  → 平面 X = L_PLANE_X の中の円弧(R L_RV)と水平な直線(2026-12-23 ユーザー指示「キチンと面内化して、3 次元状のカーブを指板を避ける僅かな部分だけに」「X に直交な平面」)→ 鍵管の外面(φ5)に芯線が外から接する水平な円弧(z は L_ROD_Z。Dahlia の円弧と同じつなぎ方)→ 直線 → 鉛直面の円弧(R L_BV)で真下へ → 玉の座(z BRANCH_END_Z)。
  丸棒の鍵管と重なる部分は φ5 で切る。XY での L 字の角は多少鋭角にしてよい(同)。
これまでの形(根元の直線と枝・ホルダの軸を 2.5 で回り込む SLSQP の曲線・L 字)は git の履歴と worklog。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/valves/ocp", ROOT / "src", ROOT / "cad/lever/ocp"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shape_cache import memo, part  # noqa: E402

ROD_R = 2.0  # レバーの丸棒の半径(φ4)
FP_LINE = 18.0  # 指板の位置を決める仮の直線の長さ(Dahlia の親指板の直線と同じ 18): 指板は先端から 17 の所から先端の先 8 まで(Dahlia と同じ位置)
PLATE_C = (46.66, 83.06)  # 指板の中央(XY)。ストロークを測る点(levers.lever4_press)

L_B = (70.0, 58.0)  # レバー側の玉の中心の XY
L_ROD_Z = 23.0  # 鍵管のまわりの丸棒の芯線の z(溝の中央 23.5 より 0.5 下: 1番管補助管の下端 z 27.6 の下をくぐるので、隙間を 2.6 とる)
L_CASE_R, L_CASE_GAP = 15.0, 1.5  # 第 4 のケースの半径と、丸棒との間の下限
BRANCH_END_Z = -3.5  # 玉の座(枝の末端の面)の z(2026-12-22 ユーザー指示「z = −3.5 にベアリングを乗せる」)
L_BV = 8.0  # 玉の座へ真下に曲げる円弧の芯線の R

# 立ち上がり(2026-12-23)。平面内の円弧は鉛直面 X = L_PLANE_X にあり、鍵管の円弧は角 180°(接線が −Y)から始まるので、間の直線も同じ平面に乗る。
L_PLATE = 7.5  # 指板と接する親指板の直線の長さ(同日ユーザー指示「−Y 方向に 2, 3 mm 長く」: 5 → 7.5)
L_TIP_T = 0.5  # 先端の斜めカットで残す厚さ(Dahlia の lever4.TIP_T と同じ)
L_PLANE_X = 40.0  # 平面の x(前の 8 次ベジェは −X へ 37.64 まで張り出していた)
L_ARC_R = 9.0  # 鍵管に接する水平な円弧の芯線の R
L_RV = 12.0  # 平面内の、下りから水平へ曲げる円弧の芯線の R
L_DEG = 6
L_NT = 300
L_SPLINE_RMIN = 6.0  # ベジェの最小曲げ半径(L_PLATE 5 なら 7 で解ける。7.5 では 7 の解が見つからなかった)
L_SPLINE_MAX = 14.5  # ベジェ(3 次元の部分)の長さの上限
L_FP_GAP, L_FP_RAMP = 1.0, 8.0  # 指板の面と丸棒の面の間(S からの長さ L_FP_RAMP までは 0 から 2 乗で増やす。S では指板に接する)
L_TUBE_GAP = 1.5  # 補助管・フェルール・1番管の面と丸棒の面の間の下限(静止から押し切りまでの L_PRESS_N 個の姿勢で)
L_PRESS_N = 5
L_LEAD = (0.0, 14.0)  # 平面内の円弧と鍵管の円弧の間の水平な直線の長さの範囲(補助管の下をくぐる所)
L_ARC_MARGIN = 15.0  # 接点が円弧の両端からこの角度(度)以上内側
FERRULE_R, FERRULE_X = 6.9, 36.0  # 1番管と補助管の継ぎ目のフェルールの半径と、その +X 側の端(それより −X 側は 1番管も含めてこの半径で見る)


def _bern(t, n):
    from math import comb

    t = np.atleast_1d(np.asarray(t, float))[:, None]
    k = np.arange(n + 1)[None, :]
    return np.array([comb(n, i) for i in range(n + 1)])[None, :] * t**k * (1 - t) ** (n - k)


def _deriv(P, t, k):
    """k 階の導関数(ベジェの差分)。"""
    n = len(P) - 1
    Q = P.copy()
    f = 1.0
    for j in range(k):
        Q = Q[1:] - Q[:-1]
        f *= n - j
    return f * (_bern(t, n - k) @ Q)


def he_points(n=200):
    """1番管の補助管(valve_layout.he_tube_path: 直線 5、R 10 の 45°、直線 5)の芯線の点。"""
    import valve_layout as VL

    (p0, p1, p2, p3), _ = VL.he_tube_path()
    a0 = math.radians(135.0)
    cx, cy = p1[0] - VL.HE_R * math.sin(a0), p1[1] + VL.HE_R * math.cos(a0)
    ang = np.linspace(a0, a0 + math.radians(VL.HE_TURN), n)
    arc = np.c_[cx + VL.HE_R * np.sin(ang), cy - VL.HE_R * np.cos(ang), np.full(n, p0[2])]
    seg = lambda a, b: np.linspace(a, b, n // 4)  # noqa: E731
    return np.vstack([seg(np.array(p0), np.array(p1)), arc, seg(np.array(p2), np.array(p3))])


def _l_frame():
    """(tip, u, H): 親指板の直線の先端と向き(先端 → 曲がりの側)、ホルダの軸の点 H(z は L_ROD_Z)。"""
    import fittings as FT

    tip, s = (np.array(q, float) + np.array(FT.LEVER1_SHIFT_DAHLIA) for q in FT.LEVER4_LINE_DAHLIA)
    px, py, _ = FT.lever4_holder_axis()
    return tip, (s - tip) / np.linalg.norm(s - tip), np.array([px, py, L_ROD_Z])


def finger_plate_line():
    """指板を置く仮の直線(先端 → 先端 + FP_LINE·u)の Wire。"""
    from build123d import Line, Wire

    tip, u, _ = _l_frame()
    return Wire([Line(tuple(map(float, tip)), tuple(map(float, tip + FP_LINE * u)))])


def _l_ctrl(x, s, u, e, w):
    a, a2, b, b2 = x[:4]
    mid = np.asarray(x[4:]).reshape(L_DEG - 5, 3)
    return np.vstack([s, s + a * u, s + (a + a2) * u, mid, e + (b + b2) * w, e + b * w, e])


def _l_eval(P):
    """(点, 曲率, 区間の長さ, S からの長さ)。"""
    t = np.linspace(0.0, 1.0, L_NT)
    c = _bern(t, L_DEG) @ P
    d1, d2 = _deriv(P, t, 1), _deriv(P, t, 2)
    sp = np.linalg.norm(d1, axis=1)
    k = np.linalg.norm(np.cross(d1, d2), axis=1) / sp**3
    ds = sp / (L_NT - 1)
    return c, k, ds, np.cumsum(ds) - ds[0]


def _rot_z(pts, c, deg):
    t = np.radians(deg)
    R = np.array([[np.cos(t), -np.sin(t), 0.0], [np.sin(t), np.cos(t), 0.0], [0.0, 0.0, 1.0]])
    c3 = np.array([c[0], c[1], 0.0])
    return (pts - c3) @ R.T + c3


def l_arc(h, r, dr, a0, lead):
    """鍵管に接する円弧と、その先の玉の座への線。h: ホルダの軸の点 H、r: 円弧の R、dr: 軸 → 円弧の中心の向き、a0: 円弧の始まりの角(中心から見て。どちらも rad)、lead: その前の水平な直線の長さ(始まりが E)。
    中心は軸から r + 鍵管の半径。+Z から見て反時計回りに進み、角 dr + π の点で鍵管の外面に接し、接線が B の真上を通る角 a1 で終わる。
    戻り値: 点の辞書(e, arc0, arc_mid, t, f, bend_mid, d, end)、E での進む向き、a1、T からの直線の長さ。"""
    import lever2 as L

    d = r + L.HOLE_D / 2
    o = h[:2] + d * np.array([math.cos(dr), math.sin(dr)])
    b = np.array(L_B)
    v = b - o
    dist = float(np.linalg.norm(v))
    a1 = math.atan2(v[1], v[0]) - math.acos(min(1.0, r / dist)) + 2 * math.pi

    def at(a):
        return np.array([o[0] + r * math.cos(a), o[1] + r * math.sin(a), h[2]])

    t = at(a1)
    n = float(np.linalg.norm(b - t[:2]))
    g = np.array([*((b - t[:2]) / n), 0.0])
    c, z = np.array([*b, h[2]]), np.array([0.0, 0.0, 1.0])
    f = c - L_BV * g
    k = math.sqrt(0.5)
    u0 = np.array([-math.sin(a0), math.cos(a0), 0.0])
    pts = dict(e=at(a0) - lead * u0, arc0=at(a0), arc_mid=at((a0 + a1) / 2), t=t, f=f, bend_mid=f - L_BV * z + L_BV * k * (g + z), d=c - L_BV * z, end=np.array([*b, BRANCH_END_Z]))
    return pts, u0, a1, n - L_BV


def _l_rise(h, lead, beta):
    """平面 X = L_PLANE_X の部分。戻り値: (l_arc の戻り値, Q, 円弧の中の点, E, Q での下りの向き)。
    Q → E が円弧(R L_RV、角 beta)、E → 鍵管の円弧の始まりが長さ lead の水平な直線。"""
    import lever2 as L

    dr = math.acos((L_PLANE_X - h[0] + L_ARC_R) / (L_ARC_R + L.HOLE_D / 2))  # 円弧の始まり(180°)の x が L_PLANE_X になる中心の向き
    arc = l_arc(h, L_ARC_R, dr, math.pi, lead)
    e = arc[0]["e"]

    def at(a):
        return e + L_RV * np.array([0.0, math.sin(a), 1 - math.cos(a)])

    return arc, at(beta), at(beta / 2), e, np.array([0.0, -math.cos(beta), -math.sin(beta)])


@memo("horner_lever4_spline4")
def l_spline():
    """(制御点 7 × 3, 情報)。親指板の直線の端 S → 平面 X = L_PLANE_X の点 Q の 6 次ベジェ(両端は曲率 0)。
    変数: 水平な直線の長さ lead、平面内の円弧の角 beta、両端の制御点の間隔 a・a2・b・b2、中の 1 点。(S から玉の座の上までの長さ)× ∫κ² ds(= K2²)が最小になるよう SLSQP で探す。
    条件: ベジェの最小 R と長さ、平面より −X へ出ない、指板との間、補助管・フェルール・1番管との間(静止から押し切り(levers.lever4_press)までの L_PRESS_N 個の姿勢)、
    第 4 のケースとの間、接点が円弧の中。"""
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    import levers as LVS
    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import lever4 as LV4

    tip, u, h = _l_frame()
    s = tip + L_PLATE * u
    fp, _ = LV4.finger_plate(finger_plate_line())
    g = np.linspace(0, 1, 30)
    kp = cKDTree(np.array([list(v) for v in fp.tessellate(0.02, 0.05)[0]] + [list(q.position_at(a, b)) for q in fp.faces() for a in g for b in g]))
    he = he_points()
    he = np.vstack([he, np.linspace(he[-1], he[-1] + np.array([-30.0, 0.0, 0.0]), 60)])[::3]
    hr = np.where(he[:, 0] < FERRULE_X, FERRULE_R, 6.4)
    ph = max(LVS.lever4_press(opposite=o)[0] for o in (False, True))  # 連絡棒を足つきの腕・反対側の腕につないだときの大きい方

    def ctrl(x):
        _, q, _, _, d = _l_rise(h, *x[:2])
        return _l_ctrl(x[2:], s, u, q, -d)

    def tube(c):
        return (np.linalg.norm(c[:, None] - he[None], axis=2) - hr).min(axis=1) - ROD_R

    def plane(x):
        """平面内の円弧と水平な直線の点。"""
        (q, _, _, _), _, _, e, _ = _l_rise(h, *x[:2])
        a = np.linspace(x[1], 0, 25)
        return np.vstack([e + L_RV * np.c_[0 * a, np.sin(a), 1 - np.cos(a)], np.linspace(e, q["arc0"], 8)[1:]])

    def case(x):
        """水平な直線と鍵管の円弧、その先の直線の、第 4 のケースとの隙間(静止で最も近い。押すと離れる)。"""
        q, _, a1, _ = _l_rise(h, *x[:2])[0]
        o, a = q["arc0"][:2] + np.array([L_ARC_R, 0.0]), np.linspace(math.pi, a1, 12)
        p = np.vstack([q["e"][None, :2], o + L_ARC_R * np.c_[np.cos(a), np.sin(a)], np.linspace(q["t"][:2], q["end"][:2], 25)])
        return np.linalg.norm(p - np.array([VL.V4_X, VL.V4_Y]), axis=1) - L_CASE_R - ROD_R

    def touch(x):
        """接点の角 − 円弧の始まり、円弧の終わり − 接点の角(rad)。"""
        q, _, a1, _ = _l_rise(h, *x[:2])[0]
        o = q["arc0"][:2] + np.array([L_ARC_R, 0.0])
        t = math.atan2(*(h[:2] - o)[::-1]) % (2 * math.pi)
        return np.array([t - math.pi, a1 - t])

    def cons(x):
        c, k, ds, sl = _l_eval(ctrl(x))
        pl = plane(x)
        q, sq = np.vstack([c[::3], pl]), np.r_[sl[::3], np.full(len(pl), 99.0)]
        line = _l_rise(h, *x[:2])[0][3]
        return np.concatenate([touch(x) - math.radians(L_ARC_MARGIN), [line - 1.0, L_SPLINE_MAX - ds.sum()], c[::3, 0] - L_PLANE_X, case(x) - L_CASE_GAP,
                               kp.query(q)[0] - ROD_R - L_FP_GAP * np.clip(sq / L_FP_RAMP, 0, 1) ** 2]
                              + [tube(_rot_z(q, h, a)) - L_TUBE_GAP for a in np.linspace(0, ph, L_PRESS_N)] + [1 / L_SPLINE_RMIN - k[::2]])

    def energy(x):
        _, k, ds, _ = _l_eval(ctrl(x))
        _, _, a1, line = _l_rise(h, *x[:2])[0]
        turn = a1 - math.pi
        return float((np.sum(k**2 * ds) + x[1] / L_RV + turn / L_ARC_R) * (ds.sum() + x[1] * L_RV + x[0] + turn * L_ARC_R + line))

    lo, hi = np.minimum(s, h) - [10, 10, 8], np.maximum(s, h) + [15, 15, 8]
    bnd = [L_LEAD, (math.radians(20), math.radians(90))] + [(0.3, 15.0)] * 4 + [(float(a), float(b)) for a, b in zip(lo, hi)]
    best = None
    for beta in (68.0, 60.0):
        x0 = [7.0, math.radians(beta), 1.2, 5.0, 0.7, 4.0]
        q = _l_rise(h, *x0[:2])[1]
        x0 += [L_PLANE_X, (s[1] + q[1]) / 2, (s[2] + q[2]) / 2 + 1.0]
        r = minimize(energy, x0, method="SLSQP", constraints=[{"type": "ineq", "fun": cons}], bounds=bnd, options={"maxiter": 200, "ftol": 1e-8})
        print(f"  lever 4 spline from {beta:g}: {r.fun:.4f}, margin {cons(r.x).min():.4f}, {r.message}", flush=True)
        if cons(r.x).min() > -2e-3 and (best is None or r.fun < best.fun):
            best = r
    assert best is not None, "no feasible spline"
    x = best.x
    P = ctrl(x)
    c, k, ds, sl = _l_eval(P)
    _, _, a1, line = _l_rise(h, *x[:2])[0]
    pl = plane(x)
    ca = np.vstack([c, pl])
    return P, dict(k2=math.sqrt(float(best.fun)), min_r=float(1 / k.max()), length=float(ds.sum()), rise=(float(x[0]), float(x[1])), x_min=float(ca[:, 0].min()),
                   turn=math.degrees(a1 - math.pi), line=line, case_gap=float(case(x).min()),
                   plate_gap=float((kp.query(np.vstack([c[sl > L_FP_RAMP], pl]))[0] - ROD_R).min()),
                   tube_gap=[float(tube(_rot_z(ca, h, a)).min()) for a in np.linspace(0, ph, L_PRESS_N)], press_deg=float(ph), message=str(best.message))


def l_curve():
    """(Wire, 情報): 第 4 レバーの芯線。親指板の直線(先端 → S)、ベジェ(S → Q)、平面 X = L_PLANE_X の円弧と直線、鍵管に接する円弧、直線、真下への円弧、玉の座までの直線。"""
    from build123d import Bezier, Line, ThreePointArc, Wire

    tip, _, h = _l_frame()
    P, info = l_spline()
    (q, _, _, _), _, mid, e, _ = _l_rise(h, *info["rise"])

    def T(v):
        return tuple(map(float, v))

    w = Wire([Line(T(tip), T(P[0])), Bezier(*[T(p) for p in P]), ThreePointArc(T(P[-1]), T(mid), T(e)), *([Line(T(e), T(q["arc0"]))] if info["rise"][0] > 1e-3 else []), ThreePointArc(T(q["arc0"]), T(q["arc_mid"]), T(q["t"])), Line(T(q["t"]), T(q["f"])),
              ThreePointArc(T(q["f"]), T(q["bend_mid"]), T(q["d"])), Line(T(q["d"]), T(q["end"]))])
    return w, dict(info, S=P[0], Q=P[-1], E=e, T=q["t"], H=h, b1=q["end"], total=w.length)


def l_parts():
    """[(名前, 芯線)]: 第 4 レバーの芯線。"""
    w, i = l_curve()
    r = lambda v: np.round(v, 3).tolist()  # noqa: E731
    lead, beta = i["rise"]
    print(f"lever 4: thumb plate straight {L_PLATE:.3f}, S {r(i['S'])} -> spline (length {i['length']:.3f}, min R {i['min_r']:.2f}) -> Q {r(i['Q'])} -> plane x = {L_PLANE_X:g}: arc R{L_RV:g} "
          f"{math.degrees(beta):.2f} deg -> E {r(i['E'])} -> straight {lead:.3f} -> arc R{L_ARC_R:g} touching the key tube, turn {i['turn']:.2f} deg -> T {r(i['T'])} -> straight {i['line']:.3f}, "
          f"down R{L_BV:g}, end {r(i['b1'])}; total {i['total']:.3f}, K2 (S to the seat bend) {i['k2']:.3f}, x min {i['x_min']:.2f}; finger plate gap {i['plate_gap']:.3f}, tube gap from rest to pressed ({i['press_deg']:.3f} deg) "
          f"{np.round(i['tube_gap'], 2).tolist()}, valve 4 case gap {i['case_gap']:.2f}; {i['message']}")
    return [("lever4_centerline", w)]


def _pipe(w):
    """芯線 w に沿う φ ROD_R·2 の丸棒。OCP の Pipe(離散トリヘドロン)で 1 回で掃引する(2026-12-22 ユーザー指示「面の分割について Pipe を試しては?」。
    build123d の sweep はベジェで失敗し、Frenet は S 字の変曲点で面がねじれて足し引きが壊れ、円のロフトは面が細かく分かれる)。"""
    from build123d import Face, Plane, Wire
    from build123d.topology import Shape
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GeomFill import GeomFill_Trihedron

    prof = Face(Wire.make_circle(ROD_R, Plane(origin=w.position_at(0), z_dir=w.tangent_at(0))))
    mk = BRepOffsetAPI_MakePipe(w.wrapped, prof.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
    mk.Build()
    return Shape.cast(mk.Shape())


def _tip_cut():
    """(取る部分, 角度 deg): 先端の斜めカット(2026-12-23 ユーザー指示「指板の接触面の反対面に斜めカット」)。Dahlia の lever4.tip_cut と同じく Z に平行な面で切り、
    指板に接する側を先端で L_TIP_T 残す。角度は、カットが親指板の直線の端 S でちょうど終わる値(Dahlia の 20° だと長さ 9.6 で直線 7.5 を超え、ベジェにかかる)。"""
    from build123d import Polyline, extrude, make_face

    tip, u, _ = _l_frame()
    n = np.array([-u[1], u[0], 0.0])  # 芯線に直角、指板の側(X の大きい側)
    n = n if n[0] > 0 else -n
    e = 3.0  # 先端の外と側面の外へはみ出す分
    k = (2 * ROD_R - L_TIP_T) / L_PLATE  # 斜面の傾き(先端 → S で −ROD_R まで)

    def at(s, d):
        return tuple(map(float, tip + s * u + d * n - np.array([0.0, 0.0, 2 * ROD_R])))

    prof = make_face(Polyline(at(-e, ROD_R - L_TIP_T + k * e), at(L_PLATE, -ROD_R), at(-e, -ROD_R), close=True))
    return extrude(prof, 4 * ROD_R, dir=(0, 0, 1)), math.degrees(math.atan(k))


# 鍵管と丸棒(2026-12-22 ユーザー指示「レバー 4 の鍵管を配置。分岐してるカーブに沿って φ4。鍵管で φ4 のホルダ軸側は切り取られる」。分岐は 2026-12-23 にやめた):
# 鍵管は cad/lever の key_tube(外径 lever2.HOLE_D 5・内径 3)を、長さはホルダの溝の内のり(fittings.LEVER4_HOLDER_GAP)で、軸をホルダの軸(Z)に、長さの中央を溝の中央に置く。
# 指板(同日「指板を face0 に接触させて配置」「Dahlia と同じ位置へ」): cad/lever の lever4.finger_plate に仮の直線 FP_LINE を渡す。
@part("horner_lever4_rod")
def l_solids():
    """[(名前, 形)]: 第 4 レバーの鍵管と丸棒、指板。"""
    from build123d import Align, Cylinder, Pos

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import fittings as FT
    import key_tube as K
    import lever2 as L
    import lever4 as LV4

    w, info = l_curve()
    at = Pos(*map(float, info["H"]))
    n, al = FT.LEVER4_HOLDER_GAP, (Align.CENTER, Align.CENTER, Align.CENTER)
    kc = Pos(*map(float, FT.lever4_holder_axis()))  # 鍵管の長さの中央は溝の中央
    key = kc * (Cylinder(L.HOLE_D / 2, n, align=al) - Cylinder(K.ID / 2, n, align=al))
    tc, ta = _tip_cut()
    rod = _pipe(w) - at * Cylinder(L.HOLE_D / 2, 100, align=al) - tc
    rod = rod.solids()[0] if len(rod.solids()) == 1 else rod
    fp, _ = LV4.finger_plate(finger_plate_line())
    print(f"lever 4 rod: phi {2 * ROD_R:g}, cut by the key tube (OD {L.HOLE_D:g}, length {n:g}), tip cut {ta:.2f} deg / {L_TIP_T:g}; {len(rod.solids())} solid(s), {len(rod.faces())} faces, "
          f"valid {rod.is_valid}, volume {rod.volume:.2f}; finger plate valid {fp.is_valid}")
    return [("lever4_key_tube", key), ("lever4_rod", rod), ("lever4_finger_plate", fp)]
