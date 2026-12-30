"""直線と、平面の中の曲げをつないだ管の芯線。どの曲げも 1 つの平面に入る。"""

from __future__ import annotations

import model202702  # noqa: F401  (import のパスを足す)


def u_radius(pitch, ease):
    """ピッチ pitch の 180° の曲げの R(p_route.bend の形)。"""
    import p_returns

    return p_returns._u(pitch, ease)


def reach(b):
    """曲げ (角度, R, ease) の、進む向きの張り出しの最大。"""
    import p_route

    return float(p_route.bend(*b)[1][:, 0].max())


def chain(start, d, items):
    """start から向き d へ。items: 数 = 直線の長さ、(角度, R, ease, v) = 曲げ(v は曲がっていく側の、d に直角な向き)。
    dict: segs [(種類, 点の並び, 始めの向き, 終わりの向き)]、length、end、dir。"""
    import numpy as np
    import p_route

    p, d = np.array(start, float), np.array(d, float) / np.linalg.norm(d)
    segs, total = [], 0.0
    for it in items:
        if isinstance(it, tuple):
            s, xy, th = p_route.bend(*it[:3])
            v = np.array(it[3], float)
            v = (v - (v @ d) * d) / np.linalg.norm(v - (v @ d) * d)
            q = p + xy[:, :1] * d + np.abs(xy[:, 1:]) * v
            e = np.cos(th[-1]) * d + abs(np.sin(th[-1])) * v
            segs.append(("bend", q[::20].tolist(), d.tolist(), e.tolist()))
            p, d, total = q[-1], e / np.linalg.norm(e), total + float(s[-1])
        else:
            if it <= 0:
                raise ValueError(f"直線の長さが {it:.3f}")
            segs.append(("line", [p.tolist(), (p + it * d).tolist()], d.tolist(), d.tolist()))
            p, total = p + it * d, total + float(it)
    return {"segs": segs, "length": total, "end": p.tolist(), "dir": d.tolist()}


def wire(r):
    from build123d import Edge, Line, Vector, Wire

    out = []
    for kind, pts, d0, d1 in r["segs"]:
        q = [Vector(*p) for p in pts]
        out.append(Line(*q) if kind == "line" else Edge.make_spline(q, tangents=[Vector(*d0), Vector(*d1)], scale=False))
    return Wire(out)
