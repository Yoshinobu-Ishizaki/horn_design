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

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/valves/ocp", ROOT / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shape_cache import memo  # noqa: E402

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
