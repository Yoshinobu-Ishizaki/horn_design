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


def cloud(shape, step=1.5):
    """形の表面の点(三角形を step 以下に割った点)。"""
    import numpy as np

    v, f = shape.tessellate(0.1, 0.2)
    v = np.array([(p.X, p.Y, p.Z) for p in v])
    t = v[np.array(f)]
    size = np.max([np.linalg.norm(t[:, i] - t[:, i - 1], axis=1) for i in range(3)], axis=0)
    n = np.maximum(1, np.ceil(size / step).astype(int))
    out = [v]
    for k in np.unique(n[n > 1]):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        w = np.c_[i[i + j <= k], j[i + j <= k]] / k
        q = t[n == k]
        out.append((q[:, None, 0] + w[None, :, :1] * (q[:, None, 1] - q[:, None, 0]) + w[None, :, 1:] * (q[:, None, 2] - q[:, None, 0])).reshape(-1, 3))
    p = np.vstack(out)
    return p[np.unique(np.round(p / (step / 2)).astype(int), axis=0, return_index=True)[1]]


def ring(p, r, n=24):
    """芯線の点 p のまわりの、半径 r の管の表面の点。"""
    import numpy as np

    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    a = np.cross(t, np.where(np.abs(t[:, 2:]) < 0.9, [[0.0, 0.0, 1.0]], [[1.0, 0.0, 0.0]]))
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(t, a)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return (p[:, None] + r * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None])).reshape(-1, 3)


def tube(start, d0, end, d1, legs, via, obstacle, extra, r=6.4, gap=1.4, rmin=25.0, n=18, m=201, skip=12.0, w=(1.0, 25.0), nfev=80):
    """空間の管の芯線: 端の直線 legs = (l0, l1) の間を 4 次の B スプライン 1 本で結ぶ。via: 初めの形の折れ線(途中の点)。
    obstacle: 障害物の表面の点。両端から skip までは見ない(つながる部品に触れているため)。extra(p, t): 足す残差。
    返り値は dict(points: 曲線の点、r_min、gap、length など)。"""
    import numpy as np
    from scipy.interpolate import BSpline
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree

    d0, d1 = np.asarray(d0, float), np.asarray(d1, float)
    a, b = np.asarray(start, float) + legs[0] * d0, np.asarray(end, float) - legs[1] * d1
    kn = np.r_[[0.0] * 4, np.linspace(0, 1, n - 3), [1.0] * 4]
    u = np.linspace(0, 1, m)
    bs = BSpline(kn, np.eye(n), 4)
    b0, b1, b2 = bs(u), bs.derivative(1)(u), bs.derivative(2)(u)
    tree = cKDTree(obstacle)

    def ctrl(x):  # 両端の 3 点ずつは端の直線の上(向きと曲率 0)
        s, e = np.cumsum(np.exp(x[:2])), np.cumsum(np.exp(x[2:4]))
        return np.r_[[a, a + s[0] * d0, a + s[1] * d0], x[4:].reshape(-1, 3), [b - e[1] * d1, b - e[0] * d1, b]]

    def curve(x):
        c = ctrl(x)
        p, v, acc = b0 @ c, b1 @ c, b2 @ c
        sp = np.linalg.norm(v, axis=1)
        return p, v / sp[:, None], sp, np.cross(v, acc) / sp[:, None] ** 3

    def near(p, sp):
        s = np.r_[0, np.cumsum((sp[1:] + sp[:-1]) / 2)] / (m - 1)
        g = tree.query(p)[0] - r
        return np.where((s + legs[0] > skip) & (s[-1] - s + legs[1] > skip), g, 99.0)

    def resid(x):
        p, t, sp, k = curve(x)
        ds = (sp[1:] + sp[:-1]) / 2 / (m - 1)
        kn_ = np.linalg.norm(k, axis=1)
        return np.r_[(k[1:] * np.sqrt(ds)[:, None] * w[0]).ravel(), (np.diff(np.cross(k, t), axis=0) / np.sqrt(ds)[:, None] * w[1]).ravel(),
                     np.maximum(gap + 0.05 - near(p, sp), 0) * 2, np.maximum(kn_ - 1 / rmin, 0) * 300, np.diff(sp) / sp.mean() * 0.2, extra(p, t)]

    line = np.vstack([a, *via, b]).astype(float)
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    at = np.linspace(0, sl[-1], n - 4)[1:-1]
    mid = np.c_[[np.interp(at, sl, line[:, i]) for i in range(3)]].T
    lo, hi = np.r_[np.full(4, -2.0), np.tile(line.min(0) - 25, n - 6)], np.r_[np.full(4, 3.5), np.tile(line.max(0) + 25, n - 6)]
    sol = least_squares(resid, np.r_[np.log([6.0, 8.0, 8.0, 6.0]), mid.ravel()], bounds=(lo, hi), max_nfev=nfev)
    p, t, sp, k = curve(sol.x)
    kn_, g, el = np.linalg.norm(k, axis=1), near(p, sp), np.degrees(np.arcsin(t[:, 2]))
    i, j, h = int(kn_.argmax()), int(g.argmin()), int(np.abs(el).argmax())
    return {"points": p[::4].round(6).tolist(), "info": {
        "cost": float(sol.cost), "nfev": int(sol.nfev), "length": float(((sp[1:] + sp[:-1]) / 2).sum() / (m - 1)) + sum(legs), "rmin": float(1 / kn_[i]), "rmin_at": p[i].round(1).tolist(),
        "gap": float(g[j]), "gap_at": p[j].round(1).tolist(), "steepest_deg": float(el[h]), "steepest_at": p[h].round(1).tolist(), "xmin": p[int(p[:, 0].argmin())].round(1).tolist()}}
