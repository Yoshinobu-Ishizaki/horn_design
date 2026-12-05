"""ベルと 1番管の継ぎ目(bell03 のベルの芯線の終わり、L = 840.635)の桂(ferrule_bell_branch1、2026-12-05)。

- 長さ L = 14、両側飾り(飾り線は共通の桂と同じ断面、中心は端から 2)。
- 内径・外径とも単一のテーパ(直線)。厚さ T = 0.4(外径 = 内径 + 0.8。共通の桂と同じ厚さ)。
- 継ぎ目の芯線は曲がっている(ベルの渦巻き)ので、まっすぐな桂と管の間には隙間ができる。隙間は許すが体積の干渉はなし。
- 置き方: 軸はベル平面(設計の座標の z = 0)の中。桂の中央は継ぎ目の芯線の点(軸方向)。軸の向き(継ぎ目の接線からの角 θ)と、
  面内で軸に垂直なずれ d を、桂の内側の体積(= 管との隙間の総量 + 管の体積。管の体積はほぼ変わらない)が最小になるよう探す。
  θ・d ごとに、内径のテーパ(半径 a + b·z)は、管の外面(メンズール + 板厚 0.4 × 2 の円を芯線に垂直に掃引した面)の点がすべて内側に
  入る条件で、内側の体積が最小の直線(線形計画)。さらに半径に CLEAR だけ余裕を足す(点で調べているため)。

    表示は管体組立(main_slide_fit の hook)。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

L, T = 14.0, 0.4
CLEAR = 0.003  # 内径の半径に足す余裕(点で調べた条件の取りこぼし分)
WALL = 0.4  # ベル・1番管の板厚(bell_place.WALL と同じ)


def _solve():
    """設計の座標(2D)で (θ, d, a, b, 中央の点 c, 接線 t0, 隙間の表)。"""
    from scipy.optimize import linprog, minimize

    import bell03_surface as BS
    from make_centerline import build_branch_wire
    from make_mensur import X_END, diameter

    cl, bw = BS.centerline(), build_branch_wire()
    l0, ds = cl.length, 0.05

    def sample(w, ss, length0):
        p = [w.position_at(s / w.length) for s in ss]
        t = [w.tangent_at(s / w.length) for s in ss]
        return np.array([(v.X, v.Y) for v in p]), np.array([(v.X, v.Y) for v in t]), length0 + np.asarray(ss)

    P1, T1, L1 = sample(cl, np.arange(l0 - 15, l0, ds), 0.0)
    P2, T2, L2 = sample(bw, np.arange(0, 15 + ds, ds), l0)
    P, Tg, Ls = np.vstack([P1, P2]), np.vstack([T1, T2]), np.concatenate([L1, L2])
    rho = (diameter(np.minimum(Ls, X_END)) + 2 * WALL) / 2
    N = np.column_stack([-Tg[:, 1], Tg[:, 0]])
    phi = np.linspace(0, np.pi, 61)  # ベル平面について対称なので半周
    pts = P[:, None, :] + rho[:, None, None] * np.cos(phi)[None, :, None] * N[:, None, :]
    zz = rho[:, None] * np.sin(phi)[None, :]
    c0 = np.array(list(cl.position_at(1)))[:2]
    t0 = np.array(list(cl.tangent_at(1)))[:2]
    n0 = np.array([-t0[1], t0[0]])

    def env(th, d):
        t = np.array([np.cos(th) * t0[0] - np.sin(th) * t0[1], np.sin(th) * t0[0] + np.cos(th) * t0[1]])
        n = np.array([-t[1], t[0]])
        p = c0 + d * n0 - L / 2 * t
        rel = pts - p
        z, x = rel @ t, rel @ n
        r = np.sqrt(x**2 + zz**2)
        m = (z >= 0) & (z <= L)
        return z[m], r[m], p, t

    def fit(v):
        z, r, p, t = env(*v)
        a, b = linprog([1, L / 2], A_ub=np.column_stack([-np.ones_like(z), -z]), b_ub=-r, bounds=[(None, None)] * 2).x
        return a, b, np.pi * L * (a * a + a * b * L + b * b * L * L / 3), z, r, p, t

    th, d = minimize(lambda v: fit(v)[2], [0.0, 0.0], method="Nelder-Mead", options=dict(xatol=1e-7, fatol=1e-9)).x
    a, b, _, z, r, p, t = fit((th, d))
    a += CLEAR
    rows = []
    for zq in np.linspace(0, L, 8):
        sel = np.abs(z - zq) < 0.06
        rows.append((float(zq), float(a + b * zq - r[sel].max())))
    return dict(th=float(th), d=float(d), a=float(a), b=float(b), p=p, t=t, c0=c0, t0=t0, gaps=rows)


def solve():
    from shape_cache import memo_value

    return memo_value("ferrule_bell_branch1", [L, T, CLEAR, WALL], Path(__file__), _solve)


def ferrule_bell_branch1(id_a, id_b):
    """単品(管軸 Z、z = 0〜L)。内径 id_a → id_b、外径は内径 + 2T の直線テーパ。飾り線は外面の上(底辺はその z の外径の上)。"""
    from build123d import Axis, Plane, Polyline, make_face, revolve
    from ferrule import BEAD_H, BEAD_OFFSET_BOTH, BEAD_W

    ra, rb, w = id_a / 2 + T, id_b / 2 + T, BEAD_W / 2

    def ro(z):
        return ra + (rb - ra) * z / L

    pts = [(id_a / 2, 0), (ra, 0)]
    for zc in (BEAD_OFFSET_BOTH, L - BEAD_OFFSET_BOTH):
        pts += [(ro(zc - w), zc - w), (ro(zc) + BEAD_H, zc), (ro(zc + w), zc + w)]
    pts += [(rb, L), (id_b / 2, L)]
    return revolve(make_face(Plane.XZ * Polyline(*pts, close=True)), Axis.Z)


def parts(M):
    """[(名前, 形)] と情報。M はベルの置き方(hook の M、設計の座標 → 組立)。"""
    from build123d import Location, Plane, Vector

    import bell_place as BP

    s = solve()
    id_a, id_b = 2 * s["a"], 2 * (s["a"] + s["b"] * L)
    p, t = s["p"], s["t"]
    loc = Location(Plane(origin=Vector(p[0], p[1], 0.0), z_dir=Vector(t[0], t[1], 0.0)))
    f = BP.apply(loc * ferrule_bell_branch1(id_a, id_b), M)
    return [("ferrule_bell_branch1", f)], dict(s, ids=(id_a, id_b))


def report(fs, info):
    print(f"ferrule_bell_branch1: L {L:g}, both beads, thickness {T:g}; ID taper {info['ids'][0]:.4f} -> {info['ids'][1]:.4f}, "
          f"OD {info['ids'][0] + 2 * T:.4f} -> {info['ids'][1] + 2 * T:.4f}; axis in the bell plane, {np.degrees(info['th']):.4f} deg from the joint tangent, "
          f"offset {info['d']:.4f}; radial gap to the tube (z: gap) " + ", ".join(f"{z:.1f}: {g:.4f}" for z, g in info["gaps"]))
    for n, x in fs:
        print(f"{n}: valid {x.is_valid}, volume {x.volume:.4f}")
