"""Hop の F 管 3: 第 3 の 1 階左上 → 左を回って F 管抜差の中管 1。平面図は Pine の p_f3_tube と同じで、高さの上げ方だけが違う。

桂の中(IN_FERRULE)は枝管の軸のまま進み、そこから一定の傾きで早く上げて、B♭ の戻りの抜差(h_bb_return)がこの下を抜けるようにする(2026-12-30 ユーザー指摘)。
"""

from __future__ import annotations

import model202702  # noqa: F401
import p_f3_tube as P
from shape_cache import memo, part

IN_FERRULE = 5.0  # 桂の中の直線(桂の半分 4 + 1)
EASE_Z = 14.0  # 傾きが 0 から一定になるまでの長さ
STEADY = 80.0  # 傾きが一定の所の終わり(枝管からの道のり)。この先は、中管 1 の高さへなだらかに寝かせる


@memo("hop_f3_curve")
def curve():
    import numpy as np
    import p_route as R
    import p_slides

    x1, y1, z1 = p_slides.tube_end("f_slide", 1)[0]
    h = P._plan(y1)
    xy, s, th = R.join(h, [x1 - float(h[0][-1, 0])])
    up = float(h[1][-1]) + 10.0  # ここまでに中管 1 の高さへ上げる
    v = np.linspace(0, up, 2001)
    r = np.clip((v - IN_FERRULE) / EASE_Z, 0, 1)
    w = r * np.clip((up - v) / (up - STEADY), 0, 1) ** 2
    f = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2)]
    u = np.r_[0, IN_FERRULE, np.linspace(IN_FERRULE, s[-1], int(s[-1] / 5) + 1)[1:]]
    z = P.PORT[2] + (z1 - P.PORT[2]) * np.interp(u, v, f / f[-1])
    pts = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1]), z]
    return {"points": [tuple(float(c) for c in q) for q in pts], "t0": (-P.D45, P.D45, 0.0), "t1": (1.0, 0.0, 0.0),
            "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()), "slope_deg": float(np.degrees(np.arctan((np.diff(z) / np.diff(u)).max())))}


def wire():
    """芯線。第 3 の枝管 → 桂の中の直線 → F 管抜差。"""
    import p_route as R
    from build123d import Line, Vector, Wire

    c = curve()
    a, b = (Vector(*q) for q in c["points"][:2])
    rest = R.wire(c | {"points": c["points"][1:]}, 20.0)
    return Wire([Line(a, b), *rest.edges()])


@part("hop_f3_tube")
def parts():
    import p_route as R

    return {"f3_tube": R.tube(wire())}
