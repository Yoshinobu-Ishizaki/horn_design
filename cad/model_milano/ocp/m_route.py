"""芯線を解く関数(model_k の k_route の写し。model_milano で使う ease だけ)。"""

from __future__ import annotations


def ease(a, t, r1, b, tb, n=9, m=601, length=None, inward=False):
    """Z から見て、半径 r1 の円(反時計回り、点 a で向き t)を離れ、点 b へ向き tb でまっすぐ入る曲線。
    曲率を 3 次 B スプライン(1/r1 から始まり 0 で終わる)で表し、変化がいちばん少なく、逆向きに曲がらない物を解く。
    length: 道のりを決める(大きく巻き込むとき)。そのときは、終わりの直線へ移る所のほかは曲率を 1/r1 以上にして、円の外へ出さない。
    inward: 道のりを決めずに、同じ条件(曲率を 1/r1 以上に保ち、円の外へ出さない)で解く。返り値は (道のり s, 点 xy, 曲率 k)。"""
    import numpy as np
    from scipy.interpolate import BSpline
    from scipy.optimize import minimize

    a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    th0, th1 = np.arctan2(t[1], t[0]), np.arctan2(tb[1], tb[0])
    turn = (th1 - th0) % (2 * np.pi)
    kn = np.r_[[0.0] * 3, np.linspace(0, 1, n - 2), [1.0] * 3]
    u = np.linspace(0, 1, m)
    bs = BSpline(kn, np.eye(n), 3)
    b0, b1, b2 = bs(u), bs.derivative(1)(u), bs.derivative(2)(u)
    size = np.linalg.norm(b - a)

    def shape(x):  # x: 道のり / size、内側の制御点 × r1
        ds = x[0] * size / (m - 1)
        k = b0 @ np.r_[1, x[1:], 0] / r1
        th = np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * ds
        d = np.c_[np.cos(th0 + th), np.sin(th0 + th)]
        return a + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)] * ds, th, k

    def miss(x):
        xy, th, _ = shape(x)
        return np.r_[(xy[-1] - b) / 10, (th[-1] - turn) * 10]

    def cost(x):
        g = np.r_[1, x[1:], 0]
        return np.mean((b1 @ g) ** 2) + 0.02 * np.mean((b2 @ g) ** 2)

    x0 = (length or 1.1 * size) / size
    first = np.full(n - 2, turn / (x0 * size) * r1)
    low = np.where(np.arange(n - 2) < n - 4, 1.0, 0.0) if length or inward else np.zeros(n - 2)
    bounds = [(x0, x0) if length else (0.5, 5.0), *((v, None) for v in low)]
    sol = minimize(cost, np.r_[x0, first], method="SLSQP", bounds=bounds, constraints=[{"type": "eq", "fun": miss}], options={"maxiter": 300})
    assert sol.success and np.abs(miss(sol.x)).max() < 1e-5, sol.message
    xy, _, k = shape(sol.x)
    return u * sol.x[0] * size, xy, k
