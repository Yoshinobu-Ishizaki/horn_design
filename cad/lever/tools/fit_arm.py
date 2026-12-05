"""2レバーの腕の S 字(5 次ベジェ)の ARM_B・ARM_Q3 を探す(2026-12-06)。
決め方は前と同じ: 左へ曲がる山と右へ曲がる山の曲率の大きさがそろい、その最大が最小になるように。
始点側の 3 点(付け根の直線の先から t0 の向きに ARM_A 間隔)と、終点(lever2.arm_curve の p5、向き +Y)は lever2 の値を使う。

    uv run python cad/lever/tools/fit_arm.py
"""

import sys
from math import comb
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocp"))
import lever2 as L  # noqa: E402

US = np.linspace(0, 1, 801)


def curv(q):
    def der(k):
        D = np.array(q, float)
        for _ in range(k):
            D = (len(D) - 1) * (D[1:] - D[:-1])
        m = len(D) - 1
        B = np.array([[comb(m, i) * t**i * (1 - t) ** (m - i) for i in range(m + 1)] for t in US])
        return B @ D

    d1, d2 = der(1), der(2)
    return (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3


def ctrl(x):
    q = L.arm_curve()
    b, qx, qy = x
    p5 = q[-1]
    return [q[0], q[1], q[2], q[0] + np.array([qx, qy]), p5 - b * np.array([0.0, 1.0]), p5]


def cost(x):
    k = curv(ctrl(x))
    a, c = k.max(), -k.min()
    return max(a, c) + 10 * (a - c) ** 2


best = None
for x0 in ([L.ARM_B, *L.ARM_Q3], [20, 30, 25], [15, 40, 30], [25, 35, 20]):
    r = minimize(cost, x0, method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-10, maxiter=20000))
    if best is None or r.fun < best.fun:
        best = r
x = best.x
k = curv(ctrl(x))
print(f"ARM_B = {x[0]:.4f}, ARM_Q3 = ({x[1]:.4f}, {x[2]:.4f})")
print(f"曲率 左の山 {k.max():.5f}(R {1 / k.max():.2f})、右の山 {-k.min():.5f}(R {1 / -k.min():.2f})、終点 {k[-1]:.4f}")
