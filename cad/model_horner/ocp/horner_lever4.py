"""第 4 レバーの芯線(2026-12-21 ユーザー指示「ピンクの線上から G2 連続で Z を上がって 4 ホルダ軸との最近接距離が 2.5 になり、軸の右上を通って、
(70, 10) の位置に至る曲線。最後の位置での Z は V4 に回転子が乗ったとしてその足の上にベアリングを載せて連絡棒を繋げられる位置」、
終わりは (70, 10) のまま(連絡棒の側を短くする))。

- 親指板の直線(fittings.lever4_centerline、先端 → 円弧の側の端 S、z 40)の先に、9 次のベジェ曲線を 1 本つなぐ。
- 始まり: S で直線と G2(P1 = S + a·u、P2 = S + 2a·u、u は直線の向き。曲率 0)。
- 終わり: E = (70, 10, 回転子側の玉 A の高さ − 玉の高さ)= レバー側の玉の下面(Dahlia の lever4 と同じく、玉へは真下から +Z の向きで入る)。
  P8 = E − b·Z、P7 = E − 2b·Z(曲率 0)。
- ホルダの軸(鉛直の線 (35, 33.941)、fittings.LEVER4_HOLDER_X と v3_v4_straight)の右上(XY で +X・+Y の側、角 θ ∈ [0°, 90°])を、
  XY で軸から PASS = 2.5 の点 Q で通る(Q で接線が半径に直交 = そこが最も近い点)。Q の z は溝の中央。曲線のほかの点は軸から PASS 以上。
- ホルダ(コの字の外形の範囲)の中では、φ4 の丸棒が 2 枚の足の間(溝)に入る高さ。
- 残りの制御点 P3〜P6・a・b・Q の曲線の上の位置 t*・θ を、曲げのエネルギー ∫κ² ds が最小になるよう SLSQP で探す(結果は @memo で覚える)。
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
DEG = 9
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
    a = LVS.v4_ball_a()
    e = np.array([END_XY[0], END_XY[1], a[2] - BR.BALL_H])
    p = np.array(VL.c_knuckle_exit(-VL.PITCH, 0.0, 34.0), float)
    z_bot = p[2] + OD / 2 + FT.LEVER4_HOLDER_LIFT
    zc = z_bot + L4H.T + FT.LEVER4_HOLDER_GAP / 2
    c = np.array([FT.LEVER4_HOLDER_X, p[1] - FT.LEVER4_HOLDER_BACK + L4H.HEIGHT])
    groove = (zc - FT.LEVER4_HOLDER_GAP / 2 + ROD_R, zc + FT.LEVER4_HOLDER_GAP / 2 - ROD_R)
    box = (FT.LEVER4_HOLDER_X - L4H.DEPTH / 2 - ROD_R, FT.LEVER4_HOLDER_X + L4H.DEPTH / 2 + ROD_R,
           p[1] - FT.LEVER4_HOLDER_BACK - ROD_R, c[1] + L4H.TOP_R + ROD_R)
    return s, u, e, c, zc, groove, box


def _bern(t, n=DEG):
    from math import comb

    t = np.atleast_1d(np.asarray(t, float))[:, None]
    k = np.arange(n + 1)[None, :]
    return np.array([comb(n, i) for i in range(n + 1)])[None, :] * t**k * (1 - t) ** (n - k)


def _ctrl(x, s, u, e):
    a, b = x[0], x[1]
    mid = x[2:14].reshape(4, 3)
    z = np.array([0.0, 0.0, 1.0])
    return np.vstack([s, s + a * u, s + 2 * a * u, mid, e - 2 * b * z, e - b * z, e])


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

    s, u, e, c, zq, groove, box = ends()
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
        P = _ctrl(x[:14], s, u, e)
        t, th = x[14], x[15]
        p = (_bern(t) @ P)[0]
        d = _deriv(P, t, 1)[0]
        r = np.array([np.cos(th), np.sin(th)])
        return np.r_[p - q_of(th), d[:2] @ r]

    def ineqs(x):
        P = _ctrl(x[:14], s, u, e)
        pts = B0 @ P
        dxy = np.linalg.norm(pts[:, :2] - c, axis=1) - PASS
        inb = (pts[:, 0] > box[0]) & (pts[:, 0] < box[1]) & (pts[:, 1] > box[2]) & (pts[:, 1] < box[3])
        g = np.where(inb, np.minimum(pts[:, 2] - groove[0], groove[1] - pts[:, 2]), 1.0)
        return np.r_[dxy + 1e-6, g]

    # 初期値: S → Q(45°)→ E の折れ線の上に等間隔
    q0 = q_of(np.pi / 4)
    path = [s + 15 * u, q0 + np.array([0, 8, 0]), q0 - np.array([-3, 8, -5]), e - np.array([0, 0, 15])]
    x0 = np.r_[8.0, 8.0, np.array(path).ravel(), 0.45, np.pi / 4]
    bounds = [(1.0, 60.0), (1.0, 60.0)] + [(None, None)] * 12 + [(0.05, 0.95), (0.0, np.pi / 2)]
    it = {"n": 0}

    def obj(x):
        it["n"] += 1
        v = energy(_ctrl(x[:14], s, u, e))
        if it["n"] % 500 == 0:
            print(f"  lever 4 curve: {it['n']} evals, energy {v:.6f}", flush=True)
        return v

    r = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=[{"type": "eq", "fun": eqs}, {"type": "ineq", "fun": ineqs}],
                 options={"maxiter": 2000, "ftol": 1e-12})
    P = _ctrl(r.x[:14], s, u, e)
    pts = B0 @ P
    info = {"success": bool(r.success), "message": str(r.message), "energy": energy(P), "t_q": float(r.x[14]), "theta_deg": float(np.degrees(r.x[15])),
            "a": float(r.x[0]), "b": float(r.x[1]), "min_pass": float((np.linalg.norm(pts[:, :2] - c, axis=1)).min()), "eq": eqs(r.x).tolist()}
    return P, info


def centerline():
    """第 4 レバーの芯線(親指板の直線 + ベジェ)の Wire と情報。"""
    from build123d import Bezier, Line, Wire

    import fittings as FT

    P, info = solve()
    line = FT.lever4_centerline()[0][1].edges()[0]
    a, b = line.position_at(0), line.position_at(1)
    w = Wire([Line(a, b), Bezier(*[tuple(map(float, p)) for p in P])])
    return w, info


def parts():
    """[(名前, 芯線)]: 親指板の直線の先のベジェ(直線は fittings.lever4_centerline が出す)。"""
    w, info = centerline()
    print(f"lever 4 curve: energy {info['energy']:.5f}, pass {info['min_pass']:.3f} at theta {info['theta_deg']:.2f} deg (t {info['t_q']:.3f}), "
          f"a {info['a']:.3f}, b {info['b']:.3f}, {info['message']}")
    return [("lever4_curve", w.edges()[1])]
