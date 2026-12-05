"""レバーとローターをつなぐ連絡棒の動き(2026-12-06)。

- ローター(回転子の足、球の中心 A)は植込の軸(Z)のまわりに、足が 45° の位置(今の組立)から時計回りに 90° 回る(-45° でもう 1 つのストッパーゴム)。
- レバー(突起の球の中心 B)は鍵管の軸(組立の X に平行)のまわりに回る。B の x は変わらない。
- 連絡棒(球の中心どうしの距離 L)は一定。

  solve: ローターが 45° 回ったとき(足が 0°)に連絡棒が Z の平面に平行(A と B の z が同じ)になる、突起の軸の z(静止のとき)を求め、
         2レバーの ARM_DROP をいくつにすればよいかを出す。
  table: 今の形で、ローターの角度ごとのレバーの角度と連絡棒の傾き。

    uv run python cad/lever_bearing/tools/link_motion.py [solve|table]
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ocp"))
import bearing_on_valve2 as BV  # noqa: E402


def geometry():
    """A0(ローター側の球の中心)、B0(レバー側)、P(レバーの回転軸の YZ)。"""
    import lever_assy as LA
    import valve12_ferrules as VF
    from build123d import Location

    hloc, _ = VF.holder_location()
    piv = (LA.lever_location(hloc) * Location((0, 0, 0))).position  # 単品の孔の軸(Z)の上の点
    a0 = np.array(list(BV.location().position))
    b0 = np.array(list(BV.lever_location().position))
    return a0, b0, np.array([piv.Y, piv.Z])


def rotor_point(a0, turn_deg):
    """足が今の位置から時計回りに turn_deg 回ったときの A。"""
    r, ang = math.hypot(a0[0], a0[1]), math.atan2(a0[1], a0[0]) - math.radians(turn_deg)
    return np.array([r * math.cos(ang), r * math.sin(ang), a0[2]])


def lever_point(b0, P, phi_deg):
    """レバーが phi_deg 回ったときの B(+ で B が -Y へ動く向き)。"""
    dy, dz = b0[1] - P[0], b0[2] - P[1]
    c, s = math.cos(math.radians(phi_deg)), math.sin(math.radians(phi_deg))
    return np.array([b0[0], P[0] + c * dy - s * dz, P[1] + s * dy + c * dz])


def lever_angle(a, b0, P, L):
    """|A - B(phi)| = L になるレバーの角度(0 から小さい方)。"""
    g = lambda phi: np.linalg.norm(a - lever_point(b0, P, phi)) - L  # noqa: E731
    phis = np.arange(0, 60, 0.05)
    v = [g(p) for p in phis]
    i = next(k for k in range(len(v) - 1) if v[k] * v[k + 1] <= 0)
    return brentq(g, phis[i], phis[i + 1])


def solve():
    a0, b0, P = geometry()
    a1 = rotor_point(a0, 45.0)

    def resid(z0):
        b = b0.copy()
        b[2] = z0
        L = np.linalg.norm(a0 - b)
        r = math.hypot(b[1] - P[0], b[2] - P[1])
        if r < a1[2] - P[1]:
            return None
        y1 = P[0] + math.sqrt(r * r - (a1[2] - P[1]) ** 2)
        return np.linalg.norm(a1 - np.array([b[0], y1, a1[2]])) - L

    zs = [z for z in np.arange(b0[2] - 5, b0[2] + 5, 0.01) if resid(z) is not None]
    vals = [resid(z) for z in zs]
    i = next(k for k in range(len(vals) - 1) if vals[k] * vals[k + 1] <= 0)
    z0 = brentq(resid, zs[i], zs[i + 1])
    import lever2 as LV

    print(f"突起の軸の z: 今 {b0[2]:.6f} → {z0:.6f}({z0 - b0[2]:+.6f})。ARM_DROP {LV.ARM_DROP:g} → {LV.ARM_DROP + z0 - b0[2]:.6f}")


def table():
    a0, b0, P = geometry()
    L = np.linalg.norm(a0 - b0)
    print(f"A0 {np.round(a0, 4).tolist()}、B0 {np.round(b0, 4).tolist()}、レバーの軸 (y, z) {np.round(P, 4).tolist()}、L {L:.4f}")
    for t in (0, 15, 30, 45, 60, 75, 90):
        a = rotor_point(a0, t)
        phi = lever_angle(a, b0, P, L)
        b = lever_point(b0, P, phi)
        d = b - a
        tilt = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
        print(f"ローター {t:3d}°: レバー {phi:7.3f}°、A {np.round(a, 3).tolist()}、B {np.round(b, 3).tolist()}、連絡棒の傾き(水平から){tilt:+.4f}°")


if __name__ == "__main__":
    {"solve": solve, "table": table}[sys.argv[1] if len(sys.argv) > 1 else "table"]()
