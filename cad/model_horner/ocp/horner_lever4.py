"""第 4 レバーの芯線(2026-12-21 ユーザー指示「ピンクの線上から G2 連続で Z を上がって 4 ホルダ軸との最近接距離が 2.5 になり、軸の右上を通って、
(70, 10) の位置に至る曲線。最後の位置での Z は V4 に回転子が乗ったとしてその足の上にベアリングを載せて連絡棒を繋げられる位置」、
終わりは (70, 10) のまま(連絡棒の側を短くする))。

- 親指板の直線(fittings.lever4_centerline、先端 → 円弧の側の端 S、z 40)の先に、9 次のベジェ曲線を 1 本つなぐ。
- 始まり: S で直線と G2(P1 = S + a·u、P2 = S + 2a·u、u は直線の向き。曲率 0)。
- 終わり: E = (70, 10, 回転子側の玉 A の高さ − 玉の高さ)= レバー側の玉の下面。接線は XY 平面の中の向き φ(2026-12-21 ユーザー指示
  「末端の接線方向を XY 平面内にするよう軸を通り過ぎたら急激に上げる」。前は Dahlia と同じく真下から +Z)。P8 = E − b·v、P7 = E − 2b·v(曲率 0)。
- 1番管の補助管(への字の管)の外面と丸棒の外面の間を HE_GAP 以上(芯線の点どうしの距離。「1番補助管を避けるように」)。
- ホルダの軸(鉛直の線 (35, 33.941)、fittings.LEVER4_HOLDER_X と v3_v4_straight)の右上(XY で +X・+Y の側、角 θ ∈ [0°, 90°])を、
  XY で軸から PASS = 2.5 の点 Q で通る(Q で接線が半径に直交 = そこが最も近い点)。Q の z は溝の中央。曲線のほかの点は軸から PASS 以上。
- ホルダ(コの字の外形の範囲)の中では、φ4 の丸棒が 2 枚の足の間(溝)に入る高さ。
- Q で接線は水平(2026-12-21 ユーザー指示「指側の Z 字状に立ち上がり、軸部の先も Z 字状」: 横から見て、指側は z 40 → 溝の高さ、
  軸の先は溝の高さ → 終わりへ、どちらも横 → 立ち上がり → 横)。z は上がるだけ。
- 残りの制御点・a・b・Q の曲線の上の位置 t*・θ を、曲げのエネルギー ∫κ² ds が最小になるよう SLSQP で探す(結果は @memo で覚える)。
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

END_XY = (70.0, 10.0)  # 曲線の終わりの XY(レバー側の玉の中心の真下)
PASS = 2.5  # ホルダの軸からの最近接距離(XY)
ROD_R = 2.0  # レバーの丸棒の半径(φ4)
LINE_L = (5.0, 18.0)  # 親指板の直線の長さの範囲(先端はそのまま、−Y 側の端を +Y 側へ縮めてよい。2026-12-21 ユーザー指示「指側の直線は −Y 側の末端を
# +Y 側に変更して短くして良い」。Dahlia は 18)
HE_GAP = 2.0  # 1番管の補助管(への字の管、外径 12.8)の外面と丸棒の外面の間の下限(2026-12-21 ユーザー指示「1番補助管を避けるように」)
DEG = 11  # 9 → 11(Z 字が 2 つ。2026-12-21)
NM = DEG - 5  # 中の自由な制御点の数
N = 400  # 曲げのエネルギーを測る点の数


def ends():
    """(S, u, E, C, zq, 溝の z の範囲, ホルダの XY の範囲)。"""
    import fittings as FT
    import levers as LVS
    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import bearing as BR
    import lever4_holder as L4H
    from knuckle import OD

    tip, s = (np.array(q, float) for q in FT.LEVER4_LINE_DAHLIA)
    tip, s = tip + FT.LEVER1_SHIFT_DAHLIA, s + FT.LEVER1_SHIFT_DAHLIA  # 親指板の直線(先端 → 円弧の側の端 S)
    u = (s - tip) / np.linalg.norm(s - tip)
    s = tip  # 返す s は先端(直線の長さ LINE_L は探す値。S = 先端 + L·u)
    a = LVS.v4_ball_a()
    e = np.array([END_XY[0], END_XY[1], a[2] - BR.BALL_H])
    p = np.array(VL.c_knuckle_exit(-VL.PITCH, 0.0, 34.0), float)
    z_bot = p[2] + OD / 2 + FT.LEVER4_HOLDER_LIFT
    zc = z_bot + L4H.T + FT.LEVER4_HOLDER_GAP / 2
    y_back = p[1] - FT.LEVER4_HOLDER_BACK + FT.LEVER4_HOLDER_DY  # ホルダの背面の y
    c = np.array([FT.LEVER4_HOLDER_X, y_back + L4H.HEIGHT])
    groove = (zc - FT.LEVER4_HOLDER_GAP / 2 + ROD_R, zc + FT.LEVER4_HOLDER_GAP / 2 - ROD_R)
    box = (FT.LEVER4_HOLDER_X - L4H.DEPTH / 2 - ROD_R, FT.LEVER4_HOLDER_X + L4H.DEPTH / 2 + ROD_R,
           y_back - ROD_R, c[1] + L4H.TOP_R + ROD_R)
    return s, u, e, c, zc, groove, box


def _bern(t, n=DEG):
    from math import comb

    t = np.atleast_1d(np.asarray(t, float))[:, None]
    k = np.arange(n + 1)[None, :]
    return np.array([comb(n, i) for i in range(n + 1)])[None, :] * t**k * (1 - t) ** (n - k)


def _ctrl(x, tip, u, e):
    """x = (a, b, P3〜P6, t*, θ, φ, L)。S = tip + L·u(直線の終わり)。終わりの接線は XY 平面の中の向き (cos φ, sin φ, 0)(2026-12-21 ユーザー指示「末端の接線方向を XY 平面内に」)。"""
    a, b = x[0], x[1]
    s = tip + x[NM * 3 + 5] * u
    mid = x[2:2 + NM * 3].reshape(NM, 3)
    v = np.array([np.cos(x[NM * 3 + 4]), np.sin(x[NM * 3 + 4]), 0.0])
    return np.vstack([s, s + a * u, s + 2 * a * u, mid, e - 2 * b * v, e - b * v, e])


def he_points(n=200):
    """1番管の補助管(valve_layout.he_tube_path: 直線 5、R 10 の 45°、直線 5)の芯線の点。"""
    import math

    import valve_layout as VL

    (p0, p1, p2, p3), _ = VL.he_tube_path()
    a0 = math.radians(135.0)
    cx, cy = p1[0] - VL.HE_R * math.sin(a0), p1[1] + VL.HE_R * math.cos(a0)
    ang = np.linspace(a0, a0 + math.radians(VL.HE_TURN), n)
    arc = np.c_[cx + VL.HE_R * np.sin(ang), cy - VL.HE_R * np.cos(ang), np.full(n, p0[2])]
    seg = lambda a, b: np.linspace(a, b, n // 4)  # noqa: E731
    return np.vstack([seg(np.array(p0), np.array(p1)), arc, seg(np.array(p2), np.array(p3))])


def _deriv(P, t, k):
    """k 階の導関数(ベジェの差分)。"""
    n = len(P) - 1
    Q = P.copy()
    f = 1.0
    for j in range(k):
        Q = Q[1:] - Q[:-1]
        f *= n - j
    return f * (_bern(t, n - k) @ Q)


@memo("horner_lever4_curve")
def solve():
    """(制御点 10 × 3, 情報)。"""
    from scipy.optimize import minimize

    from knuckle import OD

    tip, u, e, c, zq, groove, box = ends()
    s = tip
    he, he_r = he_points(), OD / 2
    ts = np.linspace(0, 1, N)
    B0 = _bern(ts)

    def energy(P):
        d1, d2 = _deriv(P, ts, 1), _deriv(P, ts, 2)
        sp = np.linalg.norm(d1, axis=1)
        k = np.linalg.norm(np.cross(d1, d2), axis=1) / sp**3
        return float(np.trapezoid(k**2 * sp, ts))

    def q_of(th):
        return np.array([c[0] + PASS * np.cos(th), c[1] + PASS * np.sin(th), zq])

    def eqs(x):
        P = _ctrl(x, tip, u, e)
        t, th = x[NM * 3 + 2], x[NM * 3 + 3]
        p = (_bern(t) @ P)[0]
        d = _deriv(P, t, 1)[0]
        r = np.array([np.cos(th), np.sin(th)])
        return np.r_[p - q_of(th), d[:2] @ r, d[2]]  # Q で接線が水平(両側が Z 字。2026-12-21)

    def ineqs(x):
        P = _ctrl(x, tip, u, e)
        pts = B0 @ P
        dxy = np.linalg.norm(pts[:, :2] - c, axis=1) - PASS
        inb = (pts[:, 0] > box[0]) & (pts[:, 0] < box[1]) & (pts[:, 1] > box[2]) & (pts[:, 1] < box[3])
        g = np.where(inb, np.minimum(pts[:, 2] - groove[0], groove[1] - pts[:, 2]), 1.0)
        dh = np.sqrt(((pts[:, None, :] - he[None, :, :]) ** 2).sum(-1)).min(axis=1) - (he_r + ROD_R + HE_GAP)
        dz = _deriv(P, ts, 1)[:, 2]  # z は上がるだけ
        return np.r_[dxy + 1e-6, g, dh, dz]

    # 初期値: S → Q(45°)→ E の折れ線の上に等間隔
    q0 = q_of(np.pi / 4)
    phi0 = np.arctan2(e[1] - q0[1], e[0] - q0[0])
    s1 = s + LINE_L[1] * u
    path = np.linspace(s1 + 6 * u, e - 6 * np.array([np.cos(phi0), np.sin(phi0), 0]), NM)
    path[: NM // 2, :2] = np.linspace(s1[:2] + 6 * u[:2], q0[:2] + [0, 6], NM // 2)
    x0 = np.r_[4.0, 4.0, path.ravel(), 0.45, np.pi / 4, phi0, LINE_L[1]]
    bounds = [(1.0, 60.0), (1.0, 60.0)] + [(None, None)] * (NM * 3) + [(0.05, 0.95), (0.0, np.pi / 2), (-np.pi, np.pi), LINE_L]
    it = {"n": 0}

    def obj(x):
        it["n"] += 1
        v = energy(_ctrl(x, tip, u, e))
        if it["n"] % 500 == 0:
            print(f"  lever 4 curve: {it['n']} evals, energy {v:.6f}", flush=True)
        return v

    r = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=[{"type": "eq", "fun": eqs}, {"type": "ineq", "fun": ineqs}],
                 options={"maxiter": 2000, "ftol": 1e-12})
    P = _ctrl(r.x, tip, u, e)
    pts = B0 @ P
    info = {"success": bool(r.success), "message": str(r.message), "energy": energy(P), "t_q": float(r.x[NM * 3 + 2]), "theta_deg": float(np.degrees(r.x[NM * 3 + 3])),
            "a": float(r.x[0]), "b": float(r.x[1]), "end_dir_deg": float(np.degrees(r.x[NM * 3 + 4])), "line_l": float(r.x[NM * 3 + 5]),
            "he_gap": float(np.sqrt(((pts[:, None, :] - he[None, :, :]) ** 2).sum(-1)).min() - he_r - ROD_R), "min_pass": float((np.linalg.norm(pts[:, :2] - c, axis=1)).min()), "eq": eqs(r.x).tolist()}
    return P, info


def centerline():
    """第 4 レバーの芯線(親指板の直線 + ベジェ)の Wire と情報。"""
    from build123d import Bezier, Line, Wire


    P, info = solve()
    w = Wire([Line(tuple(map(float, P[0] - info["line_l"] * _u())), tuple(map(float, P[0]))), Bezier(*[tuple(map(float, p)) for p in P])])
    return w, info


def _u():
    import fittings as FT

    tip, s = (np.array(q, float) for q in FT.LEVER4_LINE_DAHLIA)
    return (s - tip) / np.linalg.norm(s - tip)


def parts():
    """[(名前, 芯線)]: 第 4 レバーの芯線(親指板の直線 + ベジェ)。"""
    w, info = centerline()
    print(f"lever 4 curve: energy {info['energy']:.5f}, pass {info['min_pass']:.3f} at theta {info['theta_deg']:.2f} deg (t {info['t_q']:.3f}), "
          f"a {info['a']:.3f}, b {info['b']:.3f}, straight {info['line_l']:.3f}, end dir {info['end_dir_deg']:.2f} deg, aux tube gap {info['he_gap']:.3f}, {info['message']}")
    return [("lever4_centerline", w)]


# L 字の曲線(2026-12-22 ユーザー指示「4 ホルダの中間の高さから 4 レバー指板の部分まで +X 側から見て L 字に下がる曲線でつないでみて」):
# 親指板の直線の端 S(z 40)から、直線の向き u の鉛直面で半径 L_R の円弧で真下へ曲げ、鉛直の直線で下がり、半径 L_R の円弧で水平に戻して
# ホルダの軸(fittings.lever4_holder_axis)の、溝の中央の高さの点 H へ水平の直線。+X から見ると、鉛直の線と水平の線の L 字(角は R L_R)。
# 下の円弧と水平の直線は、鉛直の直線の下端から H へ向かう鉛直面の中。上の SLSQP の曲線(solve)とは別で、表示の計算は軽い。
L_R = 8.0  # 2 つの曲げの半径(芯線)。Bezier 1 本で L 字にすると角の最小 R が 2〜3 になるため、円弧でつなぐ
L_PLATE = 10.0  # 親指板の直線の長さ(先端はそのまま、S を +Y 側へ)。18 → 10(2026-12-22 ユーザー指示「曲がっている部分が 1 番管補助管に刺さっているので
# Y を + 側に動かす。指板直線が短くなって良い」: 補助管は y 60.173・z 34 を −X へ、外径 12.8 で面は y 66.573 まで。鉛直の直線の y は S の y − 8·0.906 = 70.82、
# 丸棒(φ4)の面は y 68.82 で、補助管の面から約 2.2。18 のときは鉛直の直線が y 63.57 で補助管を貫いていた)


# スプラインの曲がり(2026-12-22 ユーザー指示「−Z に分岐する部分は別として、4 レバーの曲がり部を一旦スプライン化。指板がベルに干渉したので、位置を −Y 側に
# レバー直線部の斜めに沿って下げ Dahlia と同じ位置へ。スプライン化したカーブを修正して、直線から曲がるところで指板に干渉しないように一旦 −X 側に張り出して
# から S 字に戻すようにする」): 親指板の直線の端 S から、ホルダへの直線の上の点 E(y L_SPLINE_END_Y)まで 8 次ベジェ 1 本。両端は G2(両端の 2 点ずつは直線の
# 延長、間隔 a・b。曲率 0)、中の 3 点は自由。長さ × ∫κ² ds が最小になるよう SLSQP で探す(l_spline、@memo)。条件: 最小曲げ半径 ≥ L_SPLINE_RMIN、
# 指板(Dahlia と同じ位置、FP_LINE)の面の点と芯線の間 ≥ 丸棒の半径 + L_FP_GAP(S からの芯線の長さ L_FP_RAMP までは 0 から 2 乗で増やす。S では指板に接する)、
# 補助管(への字の管と、その先の 1番管の直線 25)の芯線との間 ≥ 6.4 + 丸棒の半径 + L_HE_GAP。結果は S から −X 側へ張り出して S 字で戻る。
# それまでの倒した L 字(上の円弧・倒した直線・下の円弧、L_R 8)はやめた
L_THROUGH = (48.5, 58.5)  # ホルダから出る直線が通る点(XY)
L_SPLINE_END_Y = 60.0  # スプラインの終わり(ホルダへの直線の始まり)の y。直線の上に分岐(y 58.5)がある
L_SPLINE_RMIN = 5.0
L_FP_GAP, L_FP_RAMP = 1.0, 8.0
L_HE_GAP = 1.5
FP_LINE = 18.0  # 指板の位置を決める仮の直線の長さ(Dahlia の親指板の直線と同じ 18): 指板は先端から 18 − FP_GAP 1 の所から先端の先 8 まで(Dahlia と同じ位置)


def _l_frame():
    """(tip, u, S, H, w): 親指板の直線の先端と向き、直線の終わり S、ホルダの軸の点 H(溝の中央)、ホルダから L_THROUGH への水平な向き w。"""
    import fittings as FT

    tip, s = (np.array(q, float) + np.array(FT.LEVER1_SHIFT_DAHLIA) for q in FT.LEVER4_LINE_DAHLIA)
    u = (s - tip) / np.linalg.norm(s - tip)
    h = np.array(FT.lever4_holder_axis(), float)
    w = np.array([L_THROUGH[0] - h[0], L_THROUGH[1] - h[1], 0.0])
    return tip, u, tip + L_PLATE * u, h, w / np.linalg.norm(w)


def _l_end():
    """スプラインの終わり E(ホルダから L_THROUGH を通る直線の上、y L_SPLINE_END_Y、z は溝の中央)。"""
    _, _, _, h, w = _l_frame()
    return h + (L_SPLINE_END_Y - h[1]) / w[1] * w


def finger_plate_line():
    """指板を置く仮の直線(先端 → 先端 + FP_LINE·u)の Wire。"""
    from build123d import Line, Wire

    tip, u, _, _, _ = _l_frame()
    return Wire([Line(tuple(map(float, tip)), tuple(map(float, tip + FP_LINE * u)))])


L_DEG = 8
L_NT = 300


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


@memo("horner_lever4_spline")
def l_spline():
    """(制御点 9 × 3, 情報)。指板・補助管との間を条件にする(2026-12-22 ユーザー指示「指板に干渉しないように」)。"""
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import lever4 as LV4

    _, u, s, _, w = _l_frame()
    e = _l_end()
    fp, face = LV4.finger_plate(finger_plate_line())
    vs, _ = fp.tessellate(0.05)
    grid = [face.position_at(a, b) for a in np.linspace(0, 1, 40) for b in np.linspace(0, 1, 20)]
    kp = cKDTree(np.array([list(v) for v in list(vs) + grid]))
    he = he_points()
    he = np.vstack([he, np.linspace(he[-1], he[-1] + np.array([-25.0, 0.0, 0.0]), 30)])
    kh = cKDTree(he)

    def cons(x):
        c, k, ds, sl = _l_eval(_l_ctrl(x, s, u, e, w))
        dp, _ = kp.query(c)
        dh, _ = kh.query(c)
        need = ROD_R + L_FP_GAP * np.clip(sl / L_FP_RAMP, 0, 1) ** 2
        return np.concatenate([dp - need, dh - (6.4 + ROD_R + L_HE_GAP), 1 / L_SPLINE_RMIN - k])

    def energy(x):
        _, k, ds, _ = _l_eval(_l_ctrl(x, s, u, e, w))
        return float(np.sum(k**2 * ds) * ds.sum())

    lo, hi = np.minimum(s, e) - [15, 15, 5], np.maximum(s, e) + [15, 15, 5]
    bnd = [(1, 15), (1, 15)] + [(float(lo[i % 3]), float(hi[i % 3])) for i in range(3 * (L_DEG - 5))]
    m = np.array([-1.0, 0.0, 0.0])
    best = None
    for amp in (4.0, 8.0):  # 初めの形: S から E への直線を −X へ amp だけふくらませる
        x0 = [6.0, 6.0] + list(np.concatenate([s + (e - s) * f + m * amp * math.sin(math.pi * f) for f in (0.25, 0.5, 0.75)]))
        r = minimize(energy, x0, method="SLSQP", constraints=[{"type": "ineq", "fun": cons}], bounds=bnd, options={"maxiter": 600, "ftol": 1e-9})
        if cons(r.x).min() > -1e-4 and (best is None or r.fun < best.fun):
            best = r
    assert best is not None, "no feasible spline"
    P = _l_ctrl(best.x, s, u, e, w)
    c, k, ds, _ = _l_eval(P)
    dp, _ = kp.query(c)
    dh, _ = kh.query(c)
    return P, dict(energy=float(best.fun), min_r=float(1 / k.max()), length=float(ds.sum()), a=float(best.x[0]), b=float(best.x[1]),
                   plate_gap=float((dp - ROD_R).min()), he_gap=float((dh - 6.4 - ROD_R).min()), x_min=float(c[:, 0].min()), message=str(best.message))


# 分岐(2026-12-22 ユーザー指示「L 字で −Z に出したカーブはやめる。代わりに 1 つめのカーブの根本の直線部から直接 −Z 側に分岐した直線を生やす。y = 60 から」):
# ホルダへ向かう水平な直線(z は溝の中央)の上の y = BRANCH_Y の点から、真下(−Z)へ z BRANCH_END_Z まで。末端の z は前の線と同じ −3.5。
# 倒した L 字のときに水平な直線が y 58.623 から始まったので、直線の上の L_THROUGH の点(y 58.5)に移した(そのまま)
BRANCH_Y = L_THROUGH[1]
BRANCH_END_Z = -3.5


def l_curve():
    """(Wire, 分岐の Wire, 情報): 親指板の直線(先端 → S)、スプライン(S → E)、ホルダの軸 H への水平な直線と、水平な直線の y = BRANCH_Y から −Z への分岐。"""
    from build123d import Bezier, Line, Wire

    tip, u, s, h, w = _l_frame()
    P, info = l_spline()
    e = P[-1]

    def T(v):
        return tuple(map(float, v))

    w_ = Wire([Line(T(tip), T(s)), Bezier(*[T(p) for p in P]), Line(T(e), T(h))])
    assert h[1] < BRANCH_Y < e[1], (h, e)  # 分岐の点は水平な直線の上
    b0 = e + (BRANCH_Y - e[1]) / (h[1] - e[1]) * (h - e)
    b1 = np.array([b0[0], b0[1], BRANCH_END_Z])
    branch = Wire([Line(T(b0), T(b1))])
    info = dict(info, plate=L_PLATE, S=s, E=e, H=h, horizontal=float(np.linalg.norm(h - e)), total=w_.length, b0=b0, b1=b1)
    return w_, branch, info


def l_parts():
    """[(名前, 芯線)]: 第 4 レバーの芯線(親指板の直線 + スプライン + ホルダへの直線)と、−Z への分岐の直線。"""
    w, branch, info = l_curve()
    print(f"lever 4 spline: S {np.round(info['S'], 3).tolist()} -> E {np.round(info['E'], 3).tolist()}, length {info['length']:.3f}, "
          f"min R {info['min_r']:.2f}, a {info['a']:.3f}, b {info['b']:.3f}, x min {info['x_min']:.2f}, finger plate gap {info['plate_gap']:.3f} "
          f"(0 at S), aux tube surface gap {info['he_gap']:.3f}, {info['message']}; straight {info['horizontal']:.3f} through {L_THROUGH} to H "
          f"{np.round(info['H'], 3).tolist()}; total {info['total']:.3f}; branch {np.round(info['b0'], 3).tolist()} -> {np.round(info['b1'], 3).tolist()}")
    return [("lever4_centerline", w), ("lever4_branch", branch)]


# 鍵管と丸棒(2026-12-22 ユーザー指示「レバー 4 の鍵管を配置。分岐してるカーブに沿って φ4。鍵管で φ4 のホルダ軸側は切り取られる」):
# 鍵管は cad/lever の key_tube(外径 lever2.HOLE_D 5・内径 3・長さ 18)を、軸をホルダの軸(Z)に、長さの中央を溝の中央(H)に置く
# (model202611 の valve12_ferrules と同じ置き方)。丸棒は芯線(親指板の直線 + スプライン + ホルダへの直線)と分岐の直線に沿う φ ROD_R·2 を 1 つにし、鍵管の外面で切る。
@part("horner_lever4_rod")
def l_solids():
    """[(名前, 形)]: 第 4 レバーの鍵管と丸棒、指板。"""
    from build123d import Align, Circle, Cylinder, GeomType, Plane, Pos, Solid, Wire, sweep

    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import key_tube as K
    import lever2 as L

    w, branch, info = l_curve()
    h = info["H"]
    key = Pos(*map(float, h)) * Pos(0, 0, -L.THICK / 2) * K.key_tube()
    # 直線は掃引、ベジェは曲線に直交する円 41 枚のロフト(ベジェの掃引は、ふつうは失敗し、Frenet だと S 字の変曲点で面がねじれて足し引きが壊れる)
    rod = None
    for ed in w.edges():
        if ed.geom_type == GeomType.LINE:
            se = sweep(Plane(origin=ed.position_at(0), z_dir=ed.tangent_at(0)) * Circle(ROD_R), path=ed)
        else:
            se = Solid.make_loft([Wire.make_circle(ROD_R, Plane(origin=ed.position_at(t), z_dir=ed.tangent_at(t))) for t in np.linspace(0, 1, 41)])
        rod = se if rod is None else rod + se
    bprof = Plane(origin=branch.position_at(0), z_dir=branch.tangent_at(0)) * Circle(ROD_R)
    rod = rod + sweep(bprof, path=branch)
    rod = rod - Pos(*map(float, h)) * Cylinder(L.HOLE_D / 2, 100, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    rod = rod.solids()[0] if len(rod.solids()) == 1 else rod
    # 指板(2026-12-22 ユーザー指示「指板を face0 に接触させて配置。直線部のみに乗せる」): cad/lever の lever4.finger_plate(Dahlia と同じ形:
    # ⌀30 の円筒面の長円、長さ FP_L 25・幅 FP_W 14・厚さ FP_T 1.5、丸棒の +X 側の面(face0、親指板の直線の円筒)に線で接する)。
    # 同日「指板がベルに干渉したので、位置を −Y 側にレバー直線部の斜めに沿って下げ Dahlia と同じ位置へ」: 仮の直線 FP_LINE 18(Dahlia の直線)を渡し、
    # 先端から 17 の所から先端の先 8 まで(それまでは直線 10 の端から 1 の所から先端の先 16 まで)。直線 10 の先はスプラインが −X へ離れる
    import lever4 as LV4

    fp, _ = LV4.finger_plate(finger_plate_line())
    print(f"lever 4 rod: phi {2 * ROD_R:g} along the centreline and the branch, cut by the key tube (OD {L.HOLE_D:g}, ID {K.ID:g}, length {K.LENGTH:g}, "
          f"axis ({h[0]:.3f}, {h[1]:.3f}), centre z {h[2]:.3f}); {len(rod.solids())} solid(s), valid {rod.is_valid}, volume {rod.volume:.2f}")
    print(f"lever 4 finger plate: L {LV4.FP_L:g}, W {LV4.FP_W:g}, cylinder D {LV4.FP_CYL_D:g}, T {LV4.FP_T:g}, from {LV4.FP_GAP:g} past the end of the "
          f"virtual straight {FP_LINE:g} (Dahlia position) toward the tip; valid {fp.is_valid}")
    return [("lever4_key_tube", key), ("lever4_rod", rod), ("lever4_finger_plate", fp)]
