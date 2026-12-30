"""平面図の「直線と曲げ」と、高さの道のりから、空間の管の芯線を作る(Pine の F 管・B♭ 管の戻り)。まわりの部品との隙間は計算しない。"""

from __future__ import annotations

BORE, WALL = 12.0, 0.4


def bend(turn_deg, r, ease):
    """平面図の曲げ 1 つ(始まりは +X 向き): (道のり s, 点 xy, 向き th)。曲率は両端の ease で 0 からなだらかに変わる。r は一番きつい所の半径。"""
    import numpy as np

    turn = np.radians(abs(turn_deg))
    arc = turn * r - ease
    if arc < 0:
        raise ValueError("ease が長すぎる")
    s = np.linspace(0, arc + 2 * ease, 401)
    u = np.clip(np.minimum(s, s[-1] - s) / ease, 0, 1)
    th = np.r_[0, np.cumsum(((k := u * u * (3 - 2 * u) / r)[1:] + k[:-1]) / 2)] * s[1]
    th *= np.sign(turn_deg) * turn / th[-1]
    c = np.c_[np.cos(th), np.sin(th)]
    return s, np.r_[[[0, 0]], np.cumsum((c[1:] + c[:-1]) / 2, axis=0) * s[1]], th


def plan(start, heading_deg, items):
    """items: 直線は数(長さ)、曲げは (角度, R, ease)。平面図の点・道のり・向き(rad)を返す。"""
    import numpy as np

    p, th, s = np.array(start, float), np.radians(heading_deg), 0.0
    out = [(s, *p, th)]
    for it in items:
        if isinstance(it, tuple):
            ss, xy, dth = bend(*it)
            r = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
            q = p + xy @ r.T
            out += [(s + a, *b, th + c) for a, b, c in zip(ss[1:], q[1:], dth[1:])]
            p, th, s = q[-1], th + dth[-1], s + ss[-1]
        else:
            n = max(2, int(it / 2) + 1)
            d = np.array([np.cos(th), np.sin(th)])
            out += [(s + v, *(p + v * d), th) for v in np.linspace(0, it, n)[1:]]
            p, s = p + it * d, s + it
    a = np.array(out)
    return a[:, 1:3], a[:, 0], a[:, 3]


def hug(start, heading_deg, s0, turn, center, r, r2, y_end, end_deg, ease=14.0):
    """平面図の曲線: 点 start から向き heading_deg へ直線 s0 → 曲げ → center を中心とする半径 r の円(ベルの内円に平行)に沿う → 半径 r2 で離れる → y = y_end で向き end_deg。
    turn は +1(反時計回り)か −1。曲率は一定の所を ease でつなぎ、向きは一度も逆にならない。初めの曲げの半径と、それぞれの長さを解く。点・道のり・向き(rad)と、解(初めの R・曲げの長さ・沿う長さ・離れる曲げの長さ)を返す。"""
    import numpy as np
    from scipy.optimize import least_squares

    h, e1 = np.radians(heading_deg), np.radians(end_deg)
    a = np.array(start, float) + s0 * np.array([np.cos(h), np.sin(h)])

    def curve(x, n):
        r1, l1, lc, l2 = x
        at = np.cumsum([0, ease, l1, ease, lc, ease, l2, ease])
        s = np.linspace(0, at[-1], n)
        k = turn * np.interp(s, at, [0, 1 / r1, 1 / r1, 1 / r, 1 / r, 1 / r2, 1 / r2, 0])
        th = h + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2)] * s[1]
        c = np.c_[np.cos(th), np.sin(th)]
        return s, a + np.r_[[[0, 0]], np.cumsum((c[1:] + c[:-1]) / 2, axis=0) * s[1]], th, (at[3] + at[4]) / 2

    def miss(x):
        s, xy, th, m = curve(x, 1201)
        i = int(np.argmin(np.abs(s - m)))
        return np.r_[xy[i] + turn * r * np.array([-np.sin(th[i]), np.cos(th[i])]) - center, (th[-1] - e1) * 100, xy[-1, 1] - y_end] / 10

    sol = min((least_squares(miss, [r0, 60, l0, 60], bounds=([12, 0, 1, 0], [140, 300, 400, 300])) for r0 in (25, 40) for l0 in (40, 120)), key=lambda v: v.cost)
    if sol.cost > 1e-8:
        raise ValueError(f"hug: 条件を満たす形がない(残り {sol.cost:.2g})")
    s, xy, th, _ = curve(sol.x, 1201)
    n = max(2, int(s0 / 2) + 1)
    u = np.linspace(0, s0, n)[:-1]
    pre = np.array(start, float) + u[:, None] * np.array([np.cos(h), np.sin(h)])
    return np.vstack([pre, xy]), np.r_[u, s + s0], np.r_[np.full(n - 1, h), th], sol.x


def join(first, items):
    """hug の結果 first に、直線と曲げ items(plan と同じ)をつなぐ。"""
    import numpy as np

    xy, s, th = first[:3]
    q = plan(xy[-1], np.degrees(th[-1]), items)
    return np.vstack([xy, q[0][1:]]), np.r_[s, s[-1] + q[1][1:]], np.r_[th, q[2][1:]]


def spatial(xy, s, th, knots, slope0, slope1):
    """高さ z(s) を knots [(s, z), ...] を通る単調な曲線(両端の傾きは slope0・slope1)にして、点と端の向き・長さ・最小半径・最も急な傾きを返す。"""
    import numpy as np
    from scipy.interpolate import CubicHermiteSpline, PchipInterpolator

    ks, kz = np.array(knots, float).T
    d = PchipInterpolator(ks, kz).derivative()(ks)
    d[0], d[-1] = slope0, slope1
    f = CubicHermiteSpline(ks, kz, d)
    n = int(s[-1] / 5) + 1
    u = np.linspace(0, s[-1], n)
    p = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1]), f(u)]

    def way(i, dz):
        v = np.array([np.cos(th[i]), np.sin(th[i]), dz])
        return tuple(v / np.linalg.norm(v))

    return {"points": [tuple(q) for q in p], "t0": way(0, slope0), "t1": way(-1, slope1), "length": float(np.sum(np.hypot(np.diff(s), np.diff(f(s))))),
            "steepest_deg": float(np.degrees(np.arctan(np.abs(f.derivative()(s)).max())))}


def wire(r, tail=0.0):
    """芯線。tail: 終わりの直線の長さ(まっすぐな線にして、継ぎ手の中で芯がずれないようにする)。"""
    from build123d import Edge, Line, Vector, Wire

    pts, t0, t1 = [Vector(*p) for p in r["points"]], Vector(*r["t0"]), Vector(*r["t1"])
    if not tail:
        return Wire([Edge.make_spline(pts, tangents=[t0, t1], scale=False)])
    end = pts[-1]
    a = end - t1 * tail
    return Wire([Edge.make_spline([p for p in pts if (end - p).length > tail + 1.0] + [a], tangents=[t0, t1], scale=False), Line(a, end)])


def tube(w):
    """内径 12・板厚 0.4 の管。"""
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    s = np.linspace(0, w.length, 101)
    return variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]


def rmin(w):
    """芯線の最小の曲げ半径(空間)と、その位置。"""
    import numpy as np

    p = np.array([list(w.position_at(v)) for v in np.linspace(0, 1, 1201)])
    d1 = np.gradient(p, axis=0)
    d2 = np.gradient(d1, axis=0)
    k = np.linalg.norm(np.cross(d1, d2), axis=1)[5:-5] / np.linalg.norm(d1, axis=1)[5:-5] ** 3
    i = int(k.argmax())
    return float(1 / k[i]), p[i + 5].round(1).tolist()
