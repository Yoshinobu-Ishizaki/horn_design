"""Hop の 1番管と 2番管。ベルの細い端 → 下の円弧 → 左の C → ベルの平面の直線(+X へ)→ U 字 → 第 4 の 1 階右上(2026-12-30 ユーザー指示。形は model_a103 に似る)。

- 直線の終わりまでは Pine の p_branch1 と同じ解き方で、直線の y も同じ。ベルに沿う長さ(ALONG)だけ短くする(値は model202702)。
- U 字は 2 つの L 字。右下の L 字はベルの平面の中、右上の L 字は、枝管の軸(+X 向きで斜め上げ)と −Y を含む平面の中。
  枝管の軸がベルの平面と交わる点 T の x が、U 字の −Y へ下りる直線の位置になる。
"""

from __future__ import annotations

import json

import model202702  # noqa: F401
import p_branch1 as P
from shape_cache import memo, part

L_TOP, L_LOW = (90.0, 35.0, 12.0), (90.0, 36.0, 12.0)  # 右上・右下の L 字(角度は、面の傾きに合わせて解き直す)


@memo("hop_branch_end")
def tail():
    """直線の始まり → 第 4 の枝管の口の芯線(h_route.chain の値)。"""
    import h_route as R
    import h_valve4
    import numpy as np
    from scipy.optimize import brentq

    q, a = h_valve4.port("branch")
    t = brentq(lambda s: (q + s * a)[2] - P.plane_z((q + s * a)[1]), 0, 100)
    top = q + t * a  # 枝管の軸とベルの平面の交点
    low = np.array([top[0], P.LINE_Y, P.plane_z(P.LINE_Y)])
    up = (top - low) / np.linalg.norm(top - low)
    start = np.array(P.centerline()["points"][-1])
    x = np.array([1.0, 0.0, 0.0])

    def corner(b, d0, d1):
        """d0 から d1 へ曲がる L 字と、角からの長さ(手前、先)。"""
        import p_returns

        ang = float(np.degrees(np.arccos(np.clip(d0 @ d1, -1, 1))))
        f, w = p_returns._span((ang, *b[1:]))
        s = w / np.sin(np.radians(ang))
        return (ang, *b[1:]), f - w / np.tan(np.radians(ang)), s

    b1, i1, o1 = corner(L_LOW, x, up)
    b2, i2, o2 = corner(L_TOP, up, -a)
    r = R.chain(start, x, [float(low[0] - start[0]) - i1, (*b1, tuple(up)), float(np.linalg.norm(top - low)) - o1 - i2, (*b2, tuple(-a)), t - o2])
    if np.linalg.norm(np.array(r["end"]) - q) > 1e-3:
        raise ValueError(f"2番管: 端が合わない({r['end']}, {q})")
    return r | {"top": top.tolist(), "low": low.tolist(), "straights": [float(low[0] - start[0]) - i1, float(np.linalg.norm(top - low)) - o1 - i2, t - o2]}


def wire():
    """ベルの細い端 → 第 4 の枝管の口。"""
    import h_route as R
    from build123d import Edge, Vector, Wire

    c = P.centerline()
    pts = [Vector(*v) for v in c["points"]]
    return Wire([Edge.make_spline(pts, tangents=[Vector(*c["t0"]), Vector(1, 0, 0)], scale=False), *R.wire(tail()).edges()])


@part("hop_branch12_wall")
def branches():
    """{名前: 形}: 1番管・2番管の壁。直線の上の x = JOINT_X で分ける。"""
    import bell_place as BP
    import numpy as np
    from build123d import Keep, Plane, split
    from claude_cad.vss import variable_pipe_wall
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    path = wire()
    s = np.linspace(0, path.length, 401)
    wall = variable_pipe_wall(path, s, diameter(np.minimum(TOTAL + s, X_END)), BP.WALL, method="sweep", binormal="discrete")[0]
    ps = split(wall, bisect_by=Plane(origin=(P.JOINT_X, 0, 0), z_dir=(1, 0, 0)), keep=Keep.TOP).solids()
    b2 = max(ps, key=lambda v: v.bounding_box().max.Y)
    return {"branch1_wall": (wall - b2).solids()[0], "branch2_wall": b2}


if __name__ == "__main__":  # 1番管を解き直す
    P.SOLVED.write_text(json.dumps({"inputs": P.inputs(), "value": P.solve()}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(P.centerline()["info"])
