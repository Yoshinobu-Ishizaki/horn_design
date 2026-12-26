"""芯線を解く関数。"""

from __future__ import annotations


def loop(a, t, k0, b, tb, length, rmin, keep, n=14, m=401):
    """平面の中で、点 a(向き t、曲率 k0)から点 b へ向き tb・曲率 0 で入る、道のり length の曲線(反時計回り、逆向きに曲がらない)。
    曲率を 3 次 B スプラインで表し、曲率 1/rmin 以下・keep(点, 道のり) >= 0 の条件で、曲率の変化がいちばん少ない物を解く。
    返り値は (道のり s, 点 xy, 曲率 k)。"""
    import numpy as np
    from scipy.interpolate import BSpline
    from scipy.optimize import minimize

    a, b = np.asarray(a, float), np.asarray(b, float)
    th0, th1 = np.arctan2(t[1], t[0]), np.arctan2(tb[1], tb[0])
    turn = (th1 - th0) % (2 * np.pi)
    b0 = BSpline(np.r_[[0.0] * 3, np.linspace(0, 1, n - 2), [1.0] * 3], np.eye(n), 3)(np.linspace(0, 1, m))
    s = np.linspace(0, length, m)
    ds = s[1]

    def shape(x):  # x: 曲率の制御点 × 100
        k = b0 @ np.r_[k0 * 100, x, 0.0] / 100
        th = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * ds
        d = np.c_[np.cos(th0 + th), np.sin(th0 + th)]
        return a + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)] * ds, th, k

    def miss(x):
        xy, th, _ = shape(x)
        return np.r_[(xy[-1] - b) / 10, (th[-1] - turn) * 10]

    def cost(x):
        g = np.r_[k0 * 100, x, 0.0]
        return np.sum(np.diff(g) ** 2) + np.sum(np.diff(g, 2) ** 2)

    cons = [{"type": "eq", "fun": miss}, {"type": "ineq", "fun": lambda x: keep(shape(x)[0], s)}]
    sol = minimize(cost, np.full(n - 2, turn / length * 100), method="SLSQP", bounds=[(0.0, 100 / rmin)] * (n - 2), constraints=cons, options={"maxiter": 200})
    xy, _, k = shape(sol.x)
    if np.abs(miss(sol.x)).max() > 1e-5 or keep(xy, s).min() < -1e-3:
        raise ValueError(f"loop: 条件を満たす形がない({sol.message}、端のずれ {np.abs(miss(sol.x)).max():.2g}、keep の最小 {keep(xy, s).min():.3f})")
    return s, xy, k
