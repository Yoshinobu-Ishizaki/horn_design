"""第 4 レバー(芯線・丸棒・鍵管・指板)。

形(2026-12-23、2026-12-22 ユーザー指示「ストロークをなるべく dahlia に近づけること、レバーが周囲の管にどの状態でも干渉しないこと、リンク機構の力伝達の効率性を考慮して、
1. 鍵管の軸の位置 2. 4 レバーの形状(ベアリング接続部の枝の出し位置)3. ローター回転子の基本の向き を同時に検討」):
- 鍵管の軸 P(fittings.lever4_holder_axis)= (40, 54)、レバー側の玉 B の XY = L_B (75, 61)、回転子側の玉 A は第 4 の軸 V から 9 で、静止 −45° → 押し切り +45°
  (levers.ROTOR4_FLAT_CW)。ローター 90° でレバー約 21°、指板の中央のストローク約 11(Dahlia 11.1)、2 つの伝達角の sin の積の最小 0.67(Dahlia 0.41)。
- 芯線(1 本、枝なし。2026-12-23 ユーザー指示「分岐を止めて XY から見て L 字に曲がる部分の芯線が φ5 に接するように」): 親指板の直線(z 40)→ 8 次ベジェ(l_spline)
  → 点 E → 鍵管の外面(φ5)に芯線が外から接する水平な円弧(z は溝の中央。Dahlia の円弧と同じつなぎ方)→ 直線 → 鉛直面の円弧(R L_BV)で真下へ → 玉の座(z BRANCH_END_Z)。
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

L_B = (75.0, 61.0)  # レバー側の玉の中心の XY
BRANCH_END_Z = -3.5  # 玉の座(枝の末端の面)の z(2026-12-22 ユーザー指示「z = −3.5 にベアリングを乗せる」)
L_BV = 8.0  # 玉の座へ真下に曲げる円弧の芯線の R

L_DEG = 8
L_NT = 300
L_SPLINE_RMIN = 8.0  # スプラインの最小曲げ半径
L_FP_GAP, L_FP_RAMP = 1.0, 8.0  # 指板の面と丸棒の面の間(S からの長さ L_FP_RAMP までは 0 から 2 乗で増やす。S では指板に接する)
L_TUBE_GAP = 2.5  # 補助管・フェルール・1番管の面と丸棒の面の間の下限(静止から押し切りまでの L_PRESS_N 個の姿勢で)
L_PRESS_N = 5
L_PLATE_RANGE = (8.0, 12.0)  # 指板と接する親指板の直線の長さの範囲(2026-12-22 ユーザー指示「指板と接触する直線部はさらに短くしても良い」。短いほど曲げは楽になるが、接合の長さに 8 は残す)
L_ARC_R = (8.0, 14.0)  # 鍵管に接する水平な円弧の芯線の R の範囲
L_ARC_DIR = (0.0, 90.0)  # 鍵管の軸から円弧の中心への向き(+X から、度)の範囲。Dahlia は 30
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
    """(tip, u, H): 親指板の直線の先端と向き(先端 → 曲がりの側)、ホルダの軸の点 H(溝の中央)。"""
    import fittings as FT

    tip, s = (np.array(q, float) + np.array(FT.LEVER1_SHIFT_DAHLIA) for q in FT.LEVER4_LINE_DAHLIA)
    return tip, (s - tip) / np.linalg.norm(s - tip), np.array(FT.lever4_holder_axis(), float)


def finger_plate_line():
    """指板を置く仮の直線(先端 → 先端 + FP_LINE·u)の Wire。"""
    from build123d import Line, Wire

    tip, u, _ = _l_frame()
    return Wire([Line(tuple(map(float, tip)), tuple(map(float, tip + FP_LINE * u)))])


def _l_ctrl(x, s, u, e, w):
    a, b = x[0], x[1]
    mid = np.asarray(x[2:]).reshape(L_DEG - 5, 3)
    return np.vstack([s, s + a * u, s + 2 * a * u, mid, e + 2 * b * w, e + b * w, e])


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


def l_arc(h, r, dr, a0):
    """鍵管に接する円弧と、その先の玉の座への線。h: ホルダの軸の点 H、r: 円弧の R、dr: 軸 → 円弧の中心の向き、a0: 円弧の始まり E の角(中心から見て。どちらも rad)。
    中心は軸から r + 鍵管の半径。+Z から見て反時計回りに進み、角 dr + π の点で鍵管の外面に接し、接線が B の真上を通る角 a1 で終わる。
    戻り値: 点の辞書(e, arc_mid, t, f, bend_mid, d, end)、E での進む向き、a1、T からの直線の長さ。"""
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
    pts = dict(e=at(a0), arc_mid=at((a0 + a1) / 2), t=t, f=f, bend_mid=f - L_BV * z + L_BV * k * (g + z), d=c - L_BV * z, end=np.array([*b, BRANCH_END_Z]))
    return pts, np.array([-math.sin(a0), math.cos(a0), 0.0]), a1, n - L_BV


@memo("horner_lever4_spline3")
def l_spline():
    """(制御点 9 × 3, 情報)。親指板の直線の端 S → 円弧の始まり E の 8 次ベジェ(両端は曲率 0)と、鍵管に接する円弧(l_arc)。
    変数: 親指板の直線の長さ、円弧の R・中心の向き・始まりの角、a・b・中の 3 点。(S から玉の座の上までの長さ)× ∫κ² ds が最小になるよう SLSQP で探す。
    条件: 最小 R、指板との間、補助管・フェルール・1番管との間(静止から押し切り(levers.lever4_press)までの L_PRESS_N 個の姿勢)、接点が円弧の中。"""
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    import levers as LVS

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import lever4 as LV4

    tip, u, h = _l_frame()
    fp, _ = LV4.finger_plate(finger_plate_line())
    g = np.linspace(0, 1, 30)
    kp = cKDTree(np.array([list(v) for v in fp.tessellate(0.02, 0.05)[0]] + [list(q.position_at(a, b)) for q in fp.faces() for a in g for b in g]))
    he = he_points()
    he = np.vstack([he, np.linspace(he[-1], he[-1] + np.array([-30.0, 0.0, 0.0]), 60)])[::3]
    hr = np.where(he[:, 0] < FERRULE_X, FERRULE_R, 6.4)
    ph = LVS.lever4_press()[0]

    def ctrl(x):
        pts, w, _, _ = l_arc(h, x[1], x[2], x[3])
        return _l_ctrl(x[4:], tip + x[0] * u, u, pts["e"], -w)

    def tube(c):
        return (np.linalg.norm(c[:, None] - he[None], axis=2) - hr).min(axis=1) - ROD_R

    def cons(x):
        c, k, _, sl = _l_eval(ctrl(x))
        _, _, a1, line = l_arc(h, x[1], x[2], x[3])
        touch, m = x[2] + math.pi, math.radians(L_ARC_MARGIN)
        q, sq = c[::3], sl[::3]
        return np.concatenate([[touch - m - x[3], a1 - m - touch, line - 1.0],
                               kp.query(q)[0] - ROD_R - L_FP_GAP * np.clip(sq / L_FP_RAMP, 0, 1) ** 2]
                              + [tube(_rot_z(q, h, a)) - L_TUBE_GAP for a in np.linspace(0, ph, L_PRESS_N)] + [1 / L_SPLINE_RMIN - k[::2]])

    def energy(x):
        _, k, ds, _ = _l_eval(ctrl(x))
        _, _, a1, line = l_arc(h, x[1], x[2], x[3])
        turn = a1 - x[3]
        return float((np.sum(k**2 * ds) + turn / x[1]) * (ds.sum() + turn * x[1] + line))

    best = None
    for dr0, a00 in ((45.0, 170.0), (60.0, 190.0)):
        x0 = [L_PLATE_RANGE[0], 10.0, math.radians(dr0), math.radians(a00), 6.0, 6.0]
        s, e = tip + x0[0] * u, l_arc(h, *x0[1:4])[0]["e"]
        x0 += list(np.concatenate([s + (e - s) * f + np.array([-6.0, 3.0, 0.0]) * math.sin(math.pi * f) for f in (0.25, 0.5, 0.75)]))
        lo, hi = np.minimum(s, e) - [25, 15, 8], np.maximum(s, e) + [20, 18, 8]
        bnd = [L_PLATE_RANGE, L_ARC_R, tuple(math.radians(v) for v in L_ARC_DIR), (math.radians(110), math.radians(240)), (1, 15), (1, 15)]
        bnd += [(float(lo[i % 3]), float(hi[i % 3])) for i in range(3 * (L_DEG - 5))]
        r = minimize(energy, x0, method="SLSQP", constraints=[{"type": "ineq", "fun": cons}], bounds=bnd, options={"maxiter": 500, "ftol": 1e-8})
        print(f"  lever 4 spline from {dr0:g}/{a00:g}: {r.fun:.4f}, margin {cons(r.x).min():.4f}, {r.message}", flush=True)
        if cons(r.x).min() > -2e-3 and (best is None or r.fun < best.fun):
            best = r
    assert best is not None, "no feasible spline"
    x = best.x
    P = ctrl(x)
    c, k, ds, sl = _l_eval(P)
    _, _, a1, line = l_arc(h, x[1], x[2], x[3])
    return P, dict(energy=float(best.fun), min_r=float(1 / k.max()), length=float(ds.sum()), plate=float(x[0]), arc=(float(x[1]), float(x[2]), float(x[3])),
                   turn=math.degrees(a1 - x[3]), line=line, plate_gap=float((kp.query(c[sl > L_FP_RAMP])[0] - ROD_R).min()),
                   tube_gap=[float(tube(_rot_z(c, h, a)).min()) for a in np.linspace(0, ph, L_PRESS_N)], press_deg=float(ph), message=str(best.message))


def l_curve():
    """(Wire, 情報): 第 4 レバーの芯線。親指板の直線(先端 → S)、スプライン(S → E)、鍵管に接する円弧、直線、真下への円弧、玉の座までの直線。"""
    from build123d import Bezier, Line, ThreePointArc, Wire

    tip, _, h = _l_frame()
    P, info = l_spline()
    q = l_arc(h, *info["arc"])[0]

    def T(v):
        return tuple(map(float, v))

    w = Wire([Line(T(tip), T(P[0])), Bezier(*[T(p) for p in P]), ThreePointArc(T(q["e"]), T(q["arc_mid"]), T(q["t"])), Line(T(q["t"]), T(q["f"])),
              ThreePointArc(T(q["f"]), T(q["bend_mid"]), T(q["d"])), Line(T(q["d"]), T(q["end"]))])
    return w, dict(info, S=P[0], E=P[-1], T=q["t"], H=h, b1=q["end"], total=w.length)


def l_parts():
    """[(名前, 芯線)]: 第 4 レバーの芯線。"""
    w, i = l_curve()
    r = lambda v: np.round(v, 3).tolist()  # noqa: E731
    R, dr, a0 = i["arc"]
    print(f"lever 4: thumb plate straight {i['plate']:.3f}, S {r(i['S'])} -> spline (length {i['length']:.3f}, min R {i['min_r']:.2f}) -> E {r(i['E'])} -> arc R{R:.3f} "
          f"touching the key tube (centre at {math.degrees(dr):.2f} deg, from {math.degrees(a0):.2f} deg, turn {i['turn']:.2f} deg) -> T {r(i['T'])} -> straight {i['line']:.3f}, "
          f"down R{L_BV:g}, end {r(i['b1'])}; total {i['total']:.3f}; finger plate gap {i['plate_gap']:.3f}, tube gap from rest to pressed ({i['press_deg']:.3f} deg) "
          f"{np.round(i['tube_gap'], 2).tolist()}; {i['message']}")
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


# 鍵管と丸棒(2026-12-22 ユーザー指示「レバー 4 の鍵管を配置。分岐してるカーブに沿って φ4。鍵管で φ4 のホルダ軸側は切り取られる」。分岐は 2026-12-23 にやめた):
# 鍵管は cad/lever の key_tube(外径 lever2.HOLE_D 5・内径 3)を、長さはホルダの溝の内のり(fittings.LEVER4_HOLDER_GAP。2026-12-23 に 18 → 13)で、軸をホルダの軸(Z)に、長さの中央を溝の中央(H)に置く。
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
    key = at * (Cylinder(L.HOLE_D / 2, n, align=al) - Cylinder(K.ID / 2, n, align=al))
    rod = _pipe(w) - at * Cylinder(L.HOLE_D / 2, 100, align=al)
    rod = rod.solids()[0] if len(rod.solids()) == 1 else rod
    fp, _ = LV4.finger_plate(finger_plate_line())
    print(f"lever 4 rod: phi {2 * ROD_R:g}, cut by the key tube (OD {L.HOLE_D:g}, length {n:g}); {len(rod.solids())} solid(s), {len(rod.faces())} faces, "
          f"valid {rod.is_valid}, volume {rod.volume:.2f}; finger plate valid {fp.is_valid}")
    return [("lever4_key_tube", key), ("lever4_rod", rod), ("lever4_finger_plate", fp)]
