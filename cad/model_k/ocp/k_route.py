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


def rise(s, xy, z0, z1):
    """道のり s の点 xy に、両端の (高さ, 傾き, 曲がり) z0・z1 をそろえた 5 次式の高さを付ける。返り値は (点 N×3, 最小曲げ半径)。"""
    import numpy as np
    from scipy.interpolate import BPoly, CubicSpline

    pts = np.c_[xy, BPoly.from_derivatives([0, s[-1]], [z0, z1])(s)]
    sp = CubicSpline(s, pts)
    d1, d2 = sp(s, 1), sp(s, 2)
    return pts, float((np.linalg.norm(d1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(d1, d2), axis=1), 1e-9)).min())


def heights(s, xy, z0, z1, first, obstacles, n=12, step=3, follow=None):
    """道のり s の点 xy の高さを、5 次 B スプラインで解く。両端の (高さ, 傾き, 曲がり) は z0・z1、途中は曲がりの変化を小さく、下がらず、
    障害物 [(点, 半径, 隙間)] から離す。first: 初期の高さ。
    follow: (始まりの隙間 → 寄せたあとの隙間, 寄せ終わる t, 沿うのをやめる t, 重み)。最初の障害物との隙間を、なだらかに詰めて一定に保つ(t は道のりの割合)。
    返り値は (点 N×3, 最小曲げ半径, [(隙間の列)])。"""
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import least_squares

    u = np.linspace(0, s[-1], len(s))
    xy = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1])]
    b0, b1, b2, b3 = (basis(n, len(u), i) / u[-1] ** i for i in range(4))
    fix = np.vstack([b0[0], b1[0], b2[0], b0[-1], b1[-1], b2[-1]])
    base = np.linalg.lstsq(fix, [*z0, *z1], rcond=None)[0]
    null = np.linalg.svd(fix)[2][6:].T

    def gaps(z, k=1):
        t = np.c_[xy, z][::k]
        return [(np.sqrt(((t[:, None] - q[None]) ** 2).sum(2)) - rq).min(1) - OD / 2 for q, rq, _ in obstacles]

    def resid(y):
        g = base + null @ y
        gv = gaps(b0 @ g, step)
        out = [b2 @ g * 30, b3 @ g * 300, np.maximum(-(b1 @ g), 0) * 100] + [np.maximum(o[2] - v, 0) * 6 for o, v in zip(obstacles, gv)]
        if follow:
            out.append((gv[0] - want)[on] * follow[3])
        return np.concatenate(out)

    if follow:
        t = u[::step] / u[-1]
        v = np.clip(t / follow[1], 0, 1)
        g0 = gaps(first, step)[0][0]
        want, on = g0 + (follow[0] - g0) * v**3 * (10 - 15 * v + 6 * v * v), t <= follow[2]
    y0 = np.linalg.lstsq(b0 @ null, np.interp(u, s, first) - b0 @ base, rcond=None)[0]
    pts = np.c_[xy, b0 @ (base + null @ least_squares(resid, y0, max_nfev=60).x)]
    sp = CubicSpline(u, pts)
    d1, d2 = sp(u, 1), sp(u, 2)
    rmin = float((np.linalg.norm(d1, axis=1) ** 3 / np.maximum(np.linalg.norm(np.cross(d1, d2), axis=1), 1e-9)).min())
    return pts, rmin, gaps(pts[:, 2])


def planned(a, th0, k0, z0, b, th1, zb, length, prof, z_first, obstacles, rmin=22.0, nk=20, nz=16, m=181, targets=(), w=(1.0, 1.0), nfev=150, ring=None, kband=None, own=None, hold=0.0, pre=None):
    """道のり(Z から見た長さ)を決めて、平面の曲率と高さを同時に解く(途中で曲がる向きが変わる、大きな迂回)。
    a・th0・k0: 始まりの点(xy)・向き(rad)・曲率(反時計回りが +)、z0: (高さ, 傾き, 曲がり)。b・th1: 終わりの点・向き(まわった分を含む rad)、zb: 高さ(水平に入る)。
    prof: 曲率の初期の形 [(t, 曲率)]、z_first: 高さの初期の形 [(t, z)]。obstacles: [(点, 半径, 隙間)]。
    targets: ("z", t0, t1, 値, 重み) か ("plane", t0, t1, (法線, 定数), 重み) か ("gap", 障害物の番号, t0, t1, 値, 重み)。w: 曲率の変化・高さの曲がりの重み。
    ring: (中心 xy, [(t, 半径)])。Z から見て、この円の外へ出さない(反対側へ張り出す別の解に落ちないように)。
    hold: 曲率を初期の形 prof の近くに保つ重み(別の巻き方の解に落ちないように)。
    own: (道のりの差, 隙間)。道のりがこれより離れた自分自身との隙間(1 周以上まわるとき)。
    pre: この経路の手前につながる自分自身の点列(始まりに近い順)。own と同じ条件で見る。
    kband: [(t, 曲率の下限, 上限)]。区間ごとの曲がる向きと最小半径(なければ ±1/rmin)。
    dict: pts・k・rmin・length・gaps(障害物ごとの隙間の列)。"""
    import numpy as np
    from scipy.interpolate import BSpline, CubicSpline
    from scipy.optimize import least_squares

    a, b, k0 = np.asarray(a, float), np.asarray(b, float), float(k0)
    fine = 8 * (m - 1) + 1
    u = np.linspace(0, 1, fine)
    t = u[::8]
    kn = np.r_[[0.0] * 3, np.linspace(0, 1, nk - 2), [1.0] * 3]
    bk = BSpline(kn, np.eye(nk), 3)
    k_all, dk, ddk = bk(u), bk.derivative(1)(t), bk.derivative(2)(t)
    zb_ = [basis(nz, m, i) / length**i for i in range(4)]
    fix = np.vstack([zb_[0][0], zb_[1][0], zb_[2][0], zb_[0][-1], zb_[1][-1], zb_[2][-1]])
    base = np.linalg.lstsq(fix, [*z0, zb, 0, 0], rcond=None)[0]
    null = np.linalg.svd(fix)[2][6:].T
    ds = length / (fine - 1)
    obs = [(np.asarray(q, float), np.broadcast_to(np.asarray(r, float), len(q)), g) for q, r, g in obstacles]

    klo, khi = (np.full(m, -1 / rmin), np.full(m, 1 / rmin)) if kband is None else (np.interp(t, [q[0] for q in kband], [q[i] for q in kband]) for i in (1, 2))
    rr = None if ring is None else np.interp(t, *zip(*ring[1]))

    kp = np.interp(t, *zip(*prof))
    ts = t[::2]
    far = None if own is None else np.triu(np.abs(ts[:, None] - ts[None]) * length > own[0])

    if pre is not None:
        pre = np.asarray(pre, float)
        back = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pre, axis=0), axis=1))]
        pfar = ts[:, None] * length + back[None] > own[0]

    def shape(x):
        c = np.r_[k0, x[: nk - 2] / 100, 0.0]
        k = k_all @ c
        th = th0 + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * ds
        d = np.c_[np.cos(th), np.sin(th)]
        xy = a + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0)] * ds
        g = base + null @ x[nk - 2 :]
        return c, k, th, xy, g

    def gaps(p):
        return [(np.sqrt(((p[:, None] - q[None]) ** 2).sum(2)) - r).min(1) - OD / 2 for q, r, _ in obs]

    def resid(x):
        c, k, th, xy, g = shape(x)
        z = zb_[0] @ g
        gv = gaps(np.c_[xy[::8], z])
        out = [(xy[-1] - b) * 20, [(th[-1] - th1) * 1000], dk @ c * 1.5 * w[0], ddk @ c * 0.05 * w[0], np.maximum(k[::8] - khi, 0) * 1500, np.maximum(klo - k[::8], 0) * 1500,
               zb_[2] @ g * 30 * w[1], zb_[3] @ g * 300 * w[1]]
        out += [np.maximum(o[2] - v, 0) * 6 for o, v in zip(obs, gv)]
        if hold:
            out.append((k[::8] - kp) * hold)
        if own is not None:
            ps = np.c_[xy[::16], z[::2]]
            out.append(np.maximum(own[1] + OD - np.sqrt(((ps[:, None] - ps[None]) ** 2).sum(2))[far], 0) * 3)
            if pre is not None:
                out.append(np.maximum(own[1] + OD - np.sqrt(((ps[:, None] - pre[None]) ** 2).sum(2))[pfar], 0) * 3)
        if ring is not None:
            out.append(np.maximum(np.linalg.norm(xy[::8] - np.asarray(ring[0]), axis=1) - rr, 0) * 6)
        for q in targets:
            on = (t >= q[-4]) & (t <= q[-3])
            if q[0] == "plane":  # 値 (法線, 定数) の平面 n·p = c に乗せる
                (n, cc) = q[-2]
                out.append((z - (cc - xy[::8] @ np.asarray(n)[:2]) / n[2])[on] * q[-1])
                continue
            out.append(((z if q[0] == "z" else gv[q[1]])[on] - q[-2]) * q[-1])
        return np.concatenate(out)

    c0 = np.linalg.lstsq(k_all, np.interp(u, *zip(*prof)), rcond=None)[0][1:-1] * 100
    y0 = np.linalg.lstsq(zb_[0] @ null, np.interp(t, *zip(*z_first)) - zb_[0] @ base, rcond=None)[0]
    sol = least_squares(resid, np.r_[c0, y0], x_scale=np.r_[np.full(nk - 2, 0.5), np.full(nz - 6, 5.0)], max_nfev=nfev)
    c, k, th, xy, g = shape(sol.x)
    p = np.c_[xy[::8], zb_[0] @ g]
    sp = CubicSpline(t * length, p)
    d1, d2 = sp(t * length, 1), sp(t * length, 2)
    kk = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    return {"pts": p.tolist(), "k": k[::8].tolist(), "rmin": float(1 / kk.max()), "length": float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()),
            "gaps": [v.tolist() for v in gaps(p)], "miss": [float(np.linalg.norm(xy[-1] - b)), float(np.degrees(th[-1] - th1))], "cost": float(sol.cost), "nfev": int(sol.nfev)}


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
