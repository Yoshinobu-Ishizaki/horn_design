"""2 つの口を、周りの部品をよけてなめらかにつなぐ管の芯線を解く(model_k の主管補助管・F 管 1・F 管 2 が使う)。

芯線は、両端の直線(straight。始め・終わりで別の長さにもできる)と、その間の 5 次 B スプライン 1 本。両端は制御点 3 つが直線の上にあるので曲率 0 でつながる(G2)。
解く条件(least_squares): 曲率とその変化を小さく、最小曲げ半径 rmin 以上、障害物(芯線の点・半径・必要な隙間)から離す、
guide(沿わせたい曲線の点)があれば、その区間を近づける。長さを指定することもできる。
"""

from __future__ import annotations

DEG = 5
OD = 12.8


def basis(n, m, deriv=0):
    """制御点 n 個の 5 次 B スプライン(節点は等間隔、両端は重ねる)の、t = 0〜1 の m 点での基底の値(deriv 階微分)。"""
    import numpy as np
    from scipy.interpolate import BSpline

    kn = np.r_[[0.0] * DEG, np.linspace(0, 1, n - DEG + 1), [1.0] * DEG]
    b = BSpline(kn, np.eye(n), DEG)
    return (b.derivative(deriv) if deriv else b)(np.linspace(0, 1, m))


def curve(ctrl, m=200):
    """(点, 曲率ベクトル, 弧長)。"""
    import numpy as np

    c = np.asarray(ctrl)
    p, d, a = (basis(len(c), m, k) @ c for k in range(3))
    v = np.linalg.norm(d, axis=1)
    return p, np.cross(d, a) / v[:, None] ** 3, np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)] / (m - 1)


def solve(start, d0, end, d1, via, obstacles, n=12, rmin=25.0, straight=5.0, guide=None, w_guide=0.3, length=None, w_smooth=400.0, m=160, nfev=80, k1=None):
    """start から向き d0 に出て、end へ向き d1 で入る芯線。via: 初期の形の通過点。obstacles: [(点 N×3, 半径(数か N), 隙間)]。
    guide: (点 M×3, t の範囲)。length: 両端の直線を含む長さ。k1: 終わりの曲率ベクトル(曲線の途中へつなぐとき。既定は 0)。返り値は dict(ctrl・rmin・length・gaps)。"""
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree

    start, d0, end, d1 = (np.asarray(v, float) for v in (start, d0, end, d1))
    l0, l1 = straight if isinstance(straight, tuple) else (straight, straight)
    a, b = start + l0 * d0, end - l1 * d1
    bb = [basis(n, m, k) for k in range(3)]
    bend = np.zeros(3) if k1 is None else np.asarray(k1, float) * 2 * DEG / (DEG - 1)  # 端から 3 つ目の制御点のずれ = 曲率·h²·2p/(p−1)
    obs = [(np.asarray(q, float), np.broadcast_to(np.asarray(r, float), len(q)), g) for q, r, g in obstacles]

    def ctrl(x):
        h = np.abs(x[:4])
        return np.vstack([a, a + h[0] * d0, a + (h[0] + h[1]) * d0, x[4:].reshape(-1, 3), b - (h[2] + h[3]) * d1 + bend * h[2] ** 2, b - h[2] * d1, b])

    def ev(c):
        p, d, e = (q @ c for q in bb)
        v = np.linalg.norm(d, axis=1)
        return p, np.cross(d, e) / v[:, None] ** 3, np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)] / (m - 1)

    def gaps(p):
        return [(np.sqrt(((p[:, None] - q[None]) ** 2).sum(2)) - r[None]).min(1) - OD / 2 for q, r, _ in obs]

    tree = cKDTree(guide[0]) if guide else None
    gt = slice(*(int(v * m) for v in guide[1])) if guide else None
    via = np.vstack([a, *np.reshape(via, (-1, 3)), b])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(via, axis=0), axis=1))]
    dense = CubicSpline(s / s[-1], via, bc_type=((1, d0 * s[-1]), (1, d1 * s[-1])))(np.linspace(0, 1, m))
    c0 = np.linalg.lstsq(bb[0], dense, rcond=None)[0]
    h0 = np.maximum(3.0, [np.linalg.norm(c0[1] - a), np.linalg.norm(c0[2] - c0[1]), np.linalg.norm(b - c0[-2]), np.linalg.norm(c0[-2] - c0[-3])])

    def over(v):
        return np.maximum(v, 0)

    def resid(x):
        c = ctrl(x)
        p, k, s = ev(c)
        r = [(k * np.sqrt(np.gradient(s))[:, None]).ravel() * 6, (np.diff(k, axis=0) / np.sqrt(np.diff(s))[:, None]).ravel() * w_smooth,
             over(np.linalg.norm(k, axis=1) - 1 / rmin) * 1500, over(2 - np.abs(x[:4])) * 3]
        r += [over(g - v) * 6 for v, (_, _, g) in zip(gaps(p), obs)]
        if guide:
            r.append(tree.query(p[gt])[0] * w_guide)
        if length:
            r.append([(s[-1] + l0 + l1 - length) * 2])
        return np.concatenate(r)

    sol = least_squares(resid, np.r_[h0, c0[3:-3].ravel()], x_scale=np.r_[np.full(4, 5.0), np.full(3 * (n - 6), 10.0)], max_nfev=nfev)
    c = ctrl(sol.x)
    p, k, s = ev(c)
    g = gaps(p)
    return {"ctrl": c.tolist(), "start": start.tolist(), "end": end.tolist(), "rmin": float(1 / np.linalg.norm(k, axis=1).max()), "length": float(s[-1] + l0 + l1),
            "gaps": [(float(v.min()), p[int(v.argmin())].round(1).tolist()) for v in g], "cost": float(sol.cost), "nfev": int(sol.nfev)}


def points(route, step=2.0):
    """芯線全体(直線を含む)の点列(ほかの管の障害物に使う)。"""
    import numpy as np

    p = curve(route["ctrl"], 400)[0]
    a, b = np.array(route["start"]), np.array(route["end"])
    f = np.linspace(0, 1, 4)[:, None]
    n = max(2, int(route["length"] / step))
    return np.r_[a + (p[0] - a) * f[:-1], p[np.linspace(0, 399, n).astype(int)], p[-1] + (b - p[-1]) * f[1:]]


def wire(route):
    """芯線の Wire(直線・B スプライン・直線)。"""
    from build123d import Edge, Line, Vector, Wire
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int
    from OCP.Geom import Geom_BSplineCurve
    from OCP.gp import gp_Pnt

    c = route["ctrl"]
    n, k = len(c), len(c) - DEG + 1  # 制御点・節点の数
    pol, kn, mu = Array1_gp_Pnt(1, n), Array1_double(1, k), Array1_int(1, k)
    for i, q in enumerate(c, start=1):
        pol.SetValue(i, gp_Pnt(*q))
    for i in range(k):
        kn.SetValue(i + 1, i / (k - 1))
        mu.SetValue(i + 1, DEG + 1 if i in (0, k - 1) else 1)
    e = Edge(BRepBuilderAPI_MakeEdge(Geom_BSplineCurve(pol, kn, mu, DEG)).Edge())
    lines = [Line(Vector(*p), Vector(*q)) if (Vector(*q) - Vector(*p)).length > 1e-6 else None for p, q in ((route["start"], c[0]), (c[-1], route["end"]))]
    return Wire([v for v in (lines[0], e, lines[1]) if v is not None])


def tube(route):
    return sweep(wire(route).edges())


def sweep(edges):
    """芯線の辺ごとの管(外径 12.8 / 内径 12.0)。輪の断面を MakePipe(DiscreteTrihedron)で掃引する(model_horner の tubes._sweep_tube と同じ)。"""
    from build123d import Circle, Compound, Plane, Solid, Wire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from OCP.GeomFill import GeomFill_Trihedron

    out = []
    for e in edges:
        path = Wire([e])
        sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * (Circle(OD / 2) - Circle(6.0))).face()
        mp = BRepOffsetAPI_MakePipe(path.wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
        mp.Build()
        out.append(Solid.cast(mp.Shape()))
    return Compound(out)
