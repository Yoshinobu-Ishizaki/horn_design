"""Hop の管の継ぎ目の桂。作り方は Pine の p_ferrules と同じ(長さ 8、幅の中央を継ぎ目に合わせる)で、継ぎ目の位置だけが違う。
長い F 管 1 は、U 字の両脇の直線の所(U の端から JOINT_IN)に継ぎ目を置く。位置は仮。"""

from __future__ import annotations

import model202702  # noqa: F401
import p_ferrules as PF
from shape_cache import part

JOINT_IN = 6.0


def joints():
    """{名前: (継ぎ目の中心, 管軸)}。"""
    import h_bb_return
    import h_f_tubes
    import h_valve4
    import p_f3_tube
    import p_valve4

    x, t = (1.0, 0.0, 0.0), lambda v: tuple(tuple(float(c) for c in q) for q in v)
    d = p_f3_tube.D45
    c = h_f_tubes.curves()
    right, left, back = c["tube1"]["segs"][1][1][-1], c["tube1"]["segs"][3][1][0], c["tube1"]["segs"][3][1][-1]
    up = c["tube2"]["segs"][1][1][0]
    at = lambda p, dx: ((p[0] + dx, p[1], p[2]), x)  # noqa: E731
    return {"v4_v1_F": ((52.5, 10.0, 17.0), x), "v4_v1_B": ((52.5, 10.0, 34.0), x), "v4_bb_return": t(h_valve4.port("bb")), "v4_branch2": t(h_valve4.port("branch")),
            "v4_main_aux": t(p_valve4.port("F2_225")), "v4_f_tube": (h_f_tubes.start(), x), "v3_f3": (p_f3_tube.PORT, (-d, d, 0.0)),
            "f_tube_1_right": at(right, -JOINT_IN), "f_tube_1_left_a": at(left, JOINT_IN), "f_tube_1_left_b": at(back, JOINT_IN), "f_tube_2": at(up, JOINT_IN),
            "bb_return": ((h_bb_return.line()["segs"][1][1][0][0] - JOINT_IN, h_bb_return.LINE_Y, h_bb_return.LINE_Z), x)}


@part("hop_ferrules")
def ferrules():
    import bell_place as BP
    import h_branch1
    from build123d import Cylinder, Plane, Pos
    from ferrule import ferrule
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    f = Pos(0, 0, -PF.L / 2) * ferrule(PF.L)
    wide = f - Cylinder(float(diameter(min(TOTAL + h_branch1.wire().length, X_END))) / 2 + BP.WALL, 2 * PF.L)
    return {f"ferrule_{n}": Plane(origin=p, z_dir=t) * (wide if n == "v4_branch2" else f) for n, (p, t) in joints().items()}


@part("hop_ferrule_branch12")
def branch12_ferrule():
    import bell_place as BP
    import ferrule_branch12 as F12
    import numpy as np
    import p_branch1 as P
    from build123d import Plane, Pos
    from h_branch1 import wire
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    s = wire().edges()[0].length + P.JOINT_X - P.centerline()["points"][-1][0]  # ベルの細い端から
    a, b = (float(diameter(np.minimum(TOTAL + s + d, X_END))) + 2 * BP.WALL for d in (-F12.L / 2, F12.L / 2))
    return {"ferrule_branch12": Plane(origin=(P.JOINT_X, P.LINE_Y, P.plane_z(P.LINE_Y)), z_dir=(1, 0, 0)) * Pos(0, 0, -F12.L / 2) * F12.ferrule_branch12(a, b)}


def parts():
    return ferrules() | PF.bell_ferrule() | branch12_ferrule()
