"""Hop の 1番管と 2番管。ベルの細い端 → 下の円弧 → 左の C → ベルの平面の直線(+X へ)→ U 字 → 第 4 の 1 階右上(2026-12-30 ユーザー指示。形は model_a103 に似る)。

- 直線の終わりまでは Pine の p_branch1 と同じ解き方で、直線の y も同じ。ベルに沿う長さ(ALONG)だけ短くする(値は model202702)。
- U 字は、直線と第 4 の枝管の軸(どちらも X に平行)を通る 1 つの平面の中。F 管の内側(+Z から見て)を回り、F 管はこの上(+Z)を越えて外へ出る
  (2026-12-30 ユーザー指示「2番管を F 管より内側で巻いて、F 管をベルに寄り添わせる」)。
"""

from __future__ import annotations

import json

import model202702  # noqa: F401
import p_branch1 as P
from shape_cache import memo, part

X_U = 119.3  # U 字の +X の端の、−Y へ下りる直線の x
L_TOP, L_LOW = (90.0, 22.0, 10.0), (90.0, 34.0, 12.0)  # U 字の右上・右下の角


@memo("hop_branch_end")
def tail():
    """直線の始まり → 第 4 の枝管の口の芯線(h_route.chain の値)。"""
    import h_route as R
    import h_valve4
    import numpy as np
    import p_returns

    q, _ = h_valve4.port("branch")
    start = np.array(P.centerline()["points"][-1])
    v = np.array([0.0, *(q - start)[1:]])
    n = float(np.linalg.norm(v))
    (f1, w1), (f2, w2) = p_returns._span(L_LOW), p_returns._span(L_TOP)
    ln = [X_U - start[0] - f1, n - w1 - f2, X_U - w2 - q[0]]
    r = R.chain(start, (1, 0, 0), [float(ln[0]), (*L_LOW, tuple(v)), float(ln[1]), (*L_TOP, (-1, 0, 0)), float(ln[2])])
    if np.linalg.norm(np.array(r["end"]) - q) > 1e-3:
        raise ValueError(f"2番管: 端が合わない({r['end']}, {q})")
    return r | {"straights": [float(c) for c in ln]}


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
