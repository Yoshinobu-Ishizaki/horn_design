"""第 4 レバー(芯線・丸棒・鍵管・指板)。

形(2026-12-23、2026-12-22 ユーザー指示「ストロークをなるべく dahlia に近づけること、レバーが周囲の管にどの状態でも干渉しないこと、リンク機構の力伝達の効率性を考慮して、
1. 鍵管の軸の位置 2. 4 レバーの形状(ベアリング接続部の枝の出し位置)3. ローター回転子の基本の向き を同時に検討」):
- 鍵管の軸 P(fittings.lever4_holder_axis)= (40, 54)、レバー側の玉 B の XY = L_B (75, 61)、回転子側の玉 A は第 4 の軸 V から 9 で、静止 −45° → 押し切り +45°
  (levers.ROTOR4_FLAT_CW)。ローター 90° でレバー約 21°、指板の中央のストローク約 11(Dahlia 11.1)、2 つの伝達角の sin の積の最小 0.67(Dahlia 0.41)。
  B を P から親指板へ向かう直線の上に置く(枝を真下に出すだけの)形では、ストロークと伝達角の両方は満たせない(連絡棒の引く向きが P–B に直交しない)ので、
  枝は根元の直線から +X 側へ出す。
- 芯線: 親指板の直線(z 40)→ 8 次ベジェ(l_spline)→ 点 E → 根元の直線 → 鍵管の軸 H(E と H は溝の中央の高さ)。
- 枝: E で芯線から接線方向に分かれ、水平な円弧(R L_BR)で B の側へ曲がり、直線、鉛直面の円弧(R L_BV)で真下へ曲がって玉の座(z BRANCH_END_Z)まで。
  親指 → 玉 B は折れ目のない 1 本の棒の流れで、根元の直線は鍵管につなぐ支え。
これまでの形(ホルダの軸を (2.5) で回り込む SLSQP の曲線、L 字、(48.5, 58.5) を通る直線)は git の履歴(180868f)と worklog。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/valves/ocp", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shape_cache import memo, part  # noqa: E402

ROD_R = 2.0  # レバーの丸棒の半径(φ4)
FP_LINE = 18.0  # 指板の位置を決める仮の直線の長さ(Dahlia の親指板の直線と同じ 18): 指板は先端から 17 の所から先端の先 8 まで(Dahlia と同じ位置)
PLATE_C = (46.66, 83.06)  # 指板の中央(XY)。ストロークを測る点(levers.lever4_press)

L_B = (75.0, 61.0)  # レバー側の玉の中心の XY
BRANCH_END_Z = -3.5  # 玉の座(枝の末端の面)の z(2026-12-22 ユーザー指示「z = −3.5 にベアリングを乗せる」)
L_BR = 8.0  # 枝の水平な円弧の芯線の R
L_BV = 8.0  # 枝を真下へ曲げる円弧の芯線の R

L_DEG = 8
L_NT = 300
L_SPLINE_RMIN = 8.0  # スプラインの最小曲げ半径
L_FP_GAP, L_FP_RAMP = 1.0, 8.0  # 指板の面と丸棒の面の間(S からの長さ L_FP_RAMP までは 0 から 2 乗で増やす。S では指板に接する)
L_TUBE_GAP = 1.5  # 補助管・フェルール・1番管の面と丸棒の面の間の下限(静止から押し切りまでの L_PRESS_N 個の姿勢で)
L_PRESS_N = 5
L_PLATE_RANGE = (8.0, 12.0)  # 指板と接する親指板の直線の長さの範囲(2026-12-22 ユーザー指示「指板と接触する直線部はさらに短くしても良い」。短いほど曲げは楽になるが、接合の長さに 8 は残す)
L_ROOT_RANGE = (12.0, 20.0)  # 根元の直線(E → H)の長さの範囲。12 より短いと、枝の円弧が鍵管に近づきすぎる
L_ROOT_DIR = (60.0, 95.0)  # 根元の直線の向き(H → E、+X から、度)の範囲。95 を超えると、押し切ったときに根元が第 1 レバーの指板(x 28.5 まで)の側へ寄る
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


@memo("horner_lever4_spline2")
def l_spline():
    """(制御点 9 × 3, 情報)。親指板の直線の端 S → 根元の直線の端 E の 8 次ベジェ(両端は G2、曲率 0)。長さ × ∫κ² ds が最小になるよう SLSQP で探す。
    変数: 親指板の直線の長さ・根元の直線の XY の向きと長さ・a・b・中の 3 点。条件: 最小 R、指板との間、補助管・フェルール・1番管との間
    (静止から押し切り(levers.lever4_press)までの L_PRESS_N 個の姿勢)。"""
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

    def ends(x):
        w = np.array([math.cos(x[1]), math.sin(x[1]), 0.0])
        return tip + x[0] * u, w, h + x[2] * w

    def ctrl(x):
        s, w, e = ends(x)
        return _l_ctrl(x[3:], s, u, e, w)

    def tube(c):
        return (np.linalg.norm(c[:, None] - he[None], axis=2) - hr).min(axis=1) - ROD_R

    def cons(x):
        c, k, _, sl = _l_eval(ctrl(x))
        q, sq = c[::3], sl[::3]
        return np.concatenate([kp.query(q)[0] - ROD_R - L_FP_GAP * np.clip(sq / L_FP_RAMP, 0, 1) ** 2]
                              + [tube(_rot_z(q, h, a)) - L_TUBE_GAP for a in np.linspace(0, ph, L_PRESS_N)] + [1 / L_SPLINE_RMIN - k[::2]])

    def energy(x):
        _, k, ds, _ = _l_eval(ctrl(x))
        return float(np.sum(k**2 * ds) * ds.sum())

    x0 = [L_PLATE_RANGE[0], 1.35, 15.0, 6.0, 6.0]
    s, _, e = ends(x0)
    x0 += list(np.concatenate([s + (e - s) * f + np.array([-6.0, 3.0, 0.0]) * math.sin(math.pi * f) for f in (0.25, 0.5, 0.75)]))
    lo, hi = np.minimum(s, e) - [25, 15, 8], np.maximum(s, e) + [20, 18, 8]
    bnd = [L_PLATE_RANGE, tuple(math.radians(v) for v in L_ROOT_DIR), L_ROOT_RANGE, (1, 15), (1, 15)] + [(float(lo[i % 3]), float(hi[i % 3])) for i in range(3 * (L_DEG - 5))]
    r = minimize(energy, x0, method="SLSQP", constraints=[{"type": "ineq", "fun": cons}], bounds=bnd, options={"maxiter": 500, "ftol": 1e-8})
    assert cons(r.x).min() > -2e-3, f"no feasible spline: {r.message}"
    P = ctrl(r.x)
    c, k, ds, sl = _l_eval(P)
    return P, dict(energy=float(r.fun), min_r=float(1 / k.max()), length=float(ds.sum()), plate=float(r.x[0]), root_dir=float(np.degrees(r.x[1])), root=float(r.x[2]),
                   plate_gap=float((kp.query(c[sl > L_FP_RAMP])[0] - ROD_R).min()), tube_gap=[float(tube(_rot_z(c, h, a)).min()) for a in np.linspace(0, ph, L_PRESS_N)],
                   press_deg=float(ph), message=str(r.message))


def l_branch(e, w):
    """枝の芯線の点: (E, 円弧の中点, 円弧の終わり T, 鉛直の曲げの始まり F, 曲げの中点, 曲げの終わり D, 末端)。w は H → E の向き。
    E での向きは −w(根元の直線と同じ、親指の側から来る向き)。+Z から見て反時計回りに R L_BR で曲がり、T から B の真上へ向かう。"""
    d = -w[:2]
    n = np.array([-d[1], d[0]])  # 進む向きの左
    o = e[:2] + L_BR * n
    b = np.array(L_B)
    v = b - o
    dist = float(np.linalg.norm(v))
    # 反時計回りの円で、T の接線が B を通る点: 中心から見た T の角 = (B の角) − acos(R / 距離)
    at = math.atan2(v[1], v[0]) - math.acos(L_BR / dist)
    a0 = math.atan2(-n[1], -n[0])
    turn = (at - a0) % (2 * math.pi)
    P = lambda a: np.array([o[0] + L_BR * math.cos(a), o[1] + L_BR * math.sin(a), e[2]])  # noqa: E731
    t = P(a0 + turn)
    g = np.array([*(b - t[:2]), 0.0]) / np.linalg.norm(b - t[:2])
    c = np.array([*b, e[2]])
    z = np.array([0.0, 0.0, 1.0])
    f, dn = c - L_BV * g, c - L_BV * z
    m = f - L_BV * z + L_BV * (g * math.sin(math.pi / 4) + z * math.cos(math.pi / 4))
    return e, P(a0 + turn / 2), t, f, m, dn, np.array([*b, BRANCH_END_Z]), math.degrees(turn)


def l_curve():
    """(Wire, 枝の Wire, 情報): 親指板の直線(先端 → S)、スプライン(S → E)、根元の直線(E → H)と、E から玉の座への枝。"""
    from build123d import Bezier, Line, ThreePointArc, Wire

    tip, _, h = _l_frame()
    P, info = l_spline()
    s, e = P[0], P[-1]
    w = (e - h) / np.linalg.norm(e - h)

    def T(v):
        return tuple(map(float, v))

    thumb = [Line(T(tip), T(s)), Bezier(*[T(p) for p in P])]
    root = Line(T(h), T(e))
    main = Wire(thumb + [Line(T(e), T(h))])
    e0, m1, t, f, m2, dn, end, turn = l_branch(e, w)
    arm = [ThreePointArc(T(e0), T(m1), T(t)), Line(T(t), T(f)), ThreePointArc(T(f), T(m2), T(dn)), Line(T(dn), T(end))]
    branch = Wire(arm)
    return main, branch, dict(info, through=Wire(thumb + arm), root_wire=Wire([root]), S=s, E=e, H=h, b1=end, turn=turn, main_len=main.length, branch_len=branch.length)


def l_parts():
    """[(名前, 芯線)]: 第 4 レバーの芯線と、玉の座への枝。"""
    w, branch, i = l_curve()
    r = lambda v: np.round(v, 3).tolist()  # noqa: E731
    print(f"lever 4: thumb plate straight {i['plate']:.3f}, S {r(i['S'])} -> spline (length {i['length']:.3f}, min R {i['min_r']:.2f}) -> E {r(i['E'])} -> root straight "
          f"{i['root']:.3f} at {i['root_dir']:.2f} deg -> H {r(i['H'])}; finger plate gap {i['plate_gap']:.3f}, tube gap from rest to pressed "
          f"({i['press_deg']:.3f} deg) {np.round(i['tube_gap'], 2).tolist()}; branch: arc R{L_BR:g} {i['turn']:.2f} deg, down R{L_BV:g}, end {r(i['b1'])}, length {i['branch_len']:.3f}; "
          f"main {i['main_len']:.3f}; {i['message']}")
    return [("lever4_centerline", w), ("lever4_branch", branch)]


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


# 鍵管と丸棒(2026-12-22 ユーザー指示「レバー 4 の鍵管を配置。分岐してるカーブに沿って φ4。鍵管で φ4 のホルダ軸側は切り取られる」):
# 鍵管は cad/lever の key_tube(外径 lever2.HOLE_D 5・内径 3・長さ 18)を、軸をホルダの軸(Z)に、長さの中央を溝の中央(H)に置く。
# 指板(同日「指板を face0 に接触させて配置」「Dahlia と同じ位置へ」): cad/lever の lever4.finger_plate に仮の直線 FP_LINE を渡す。
@part("horner_lever4_rod")
def l_solids():
    """[(名前, 形)]: 第 4 レバーの鍵管と丸棒、指板。"""
    from build123d import Align, Cylinder, Pos

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import key_tube as K
    import lever2 as L
    import lever4 as LV4

    _, _, info = l_curve()
    at = Pos(*map(float, info["H"]))
    key = at * Pos(0, 0, -L.THICK / 2) * K.key_tube()
    # 親指 → 玉の座の 1 本と、根元の直線を合わせる。根元の直線は E で接線方向に重なるので、足し算には許容誤差 1e-3 が要る(ないと形が壊れるか片方が消える)
    through, root = _pipe(info["through"]), _pipe(info["root_wire"])
    rod = through.fuse(root, tol=1e-3)
    assert max(through.volume, root.volume) < rod.volume < through.volume + root.volume, "rod fuse failed"
    rod = rod - at * Cylinder(L.HOLE_D / 2, 100, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    rod = rod.solids()[0] if len(rod.solids()) == 1 else rod
    fp, _ = LV4.finger_plate(finger_plate_line())
    print(f"lever 4 rod: phi {2 * ROD_R:g}, cut by the key tube (OD {L.HOLE_D:g}, length {K.LENGTH:g}); {len(rod.solids())} solid(s), {len(rod.faces())} faces, "
          f"valid {rod.is_valid}, volume {rod.volume:.2f}; finger plate valid {fp.is_valid}")
    return [("lever4_key_tube", key), ("lever4_rod", rod), ("lever4_finger_plate", fp)]
