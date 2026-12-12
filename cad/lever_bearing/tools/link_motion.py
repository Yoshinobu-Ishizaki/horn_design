"""レバーとローターをつなぐ連絡棒の動き(2026-12-06)。

- ローター(回転子の足、球の中心 A)は植込の軸(Z)のまわりに、足が 45° の位置(今の組立)から時計回りに 90° 回る(-45° でもう 1 つのストッパーゴム)。
- レバー(突起の球の中心 B)は鍵管の軸(組立の X に平行)のまわりに回る。B の x は変わらない。
- 連絡棒(球の中心どうしの距離 L)は一定。

  solve: 回転の両端(ローター 0° と 90°)の連絡棒の傾き(水平から)の平均が 0 になる、突起の軸の z(静止のとき)を求め、
         0.1 刻みに丸めて、2レバーの ARM_DROP をいくつにすればよいかを出す(2026-12-06。最初は「45° で水平」だったが指示の修正)。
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


def tilt(a, b):
    d = b - a
    return math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))


def end_tilts(a0, b0, P):
    """ローター 0° と 90° の連絡棒の傾き。"""
    L = np.linalg.norm(a0 - b0)
    a1 = rotor_point(a0, 90.0)
    b1 = lever_point(b0, P, lever_angle(a1, b0, P, L))
    return tilt(a0, b0), tilt(a1, b1)


def solve():
    import lever2 as LV

    a0, b0, P = geometry()

    def mean(z0):
        b = b0.copy()
        b[2] = z0
        return sum(end_tilts(a0, b, P)) / 2

    z_exact = brentq(mean, b0[2] - 5, b0[2] + 5)
    z0 = round(z_exact, 1)
    b = b0.copy()
    b[2] = z0
    t0, t1 = end_tilts(a0, b, P)
    print(f"平均 0 の z {z_exact:.6f} → 0.1 刻み {z0:.1f}(両端の傾き {t0:+.4f}°・{t1:+.4f}°、平均 {(t0 + t1) / 2:+.4f}°)")
    print(f"突起の軸の z: 今 {b0[2]:.6f} → {z0:.1f}({z0 - b0[2]:+.6f})。ARM_DROP {LV.ARM_DROP:.6f} → {LV.ARM_DROP + z0 - b0[2]:.6f}")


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
