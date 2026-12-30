"""Hop の第 4 植込のケースと枝管、第 1 の右上の枝管(2026-12-30 ユーザー指示)。位置と大きさは Pine と同じで、口の使い方が違う。

- 2 階: 左下(225°)= 主管補助管から(Pine と同じ枝管)、左上(135°)= 第 1 へ直結、右下(315°)= F 管へ(+X 向きで斜め上げ)。
- 1 階: 左上(135°)= 第 1 から直結、右下(315°)= B♭ 管の戻り(斜めに −Z へ下げる。軸が、横切る直線と交わる)、右上(45°)= 2番管へ(+X 向き)。
"""

from __future__ import annotations

import model202702  # noqa: F401
from shape_cache import part

HOLES = {17.0: (45.0, 135.0, 315.0), 34.0: (135.0, 225.0, 315.0)}  # 階の高さ z → 孔の角度
OUT_PULL = 1.95  # 1 階右下の枝管を孔軸に沿って抜く量(Pine の p_valve4.PULL と同じ)
F_TILT, F_PULL = 24.0, 1.2  # 2 階右下の枝管の仰角と、孔軸に沿って抜く量


def bb_knuckle():
    """1 階右下(B♭ 管の戻り)の枝管。軸の XY 投影は −Y で、横切る直線(h_bb_return の LINE_Y・LINE_Z)と交わる。"""
    import math

    import h_bb_return as B
    import valve4_knuckle as V
    from build123d import Plane
    from knuckle import D1

    s = (OUT_PULL + D1) / math.sqrt(2)
    tilt = math.degrees(math.atan2(V.Z_F1 - B.LINE_Z, -B.LINE_Y - s))  # −Z へ下がる角
    th, ps = V.solve_for_tilt(tilt)
    return V.twisted_knuckle(th, -ps, OUT_PULL, V.Z_F1).mirror(Plane.YZ.offset(V.X_VALVE4))


def branch_knuckle():
    """1 階右上(2番管へ)の枝管。+X 向きで水平の 45°(2番管の U 字を 1 つの平面に入れるため。2026-12-30。前は仰角 41.5°)。"""
    import valve4_knuckle as V
    from build123d import Pos

    return Pos(0, 0, V.Z_F1 - V.Z_F2) * V.knuckle_2f_upper_right()


def f_knuckle():
    """2 階右下(F 管へ)の枝管。+X 向きで、仰角 F_TILT の斜め上げ(2番管の上(+Z)を越えて外へ出る)。"""
    import valve4_knuckle as V
    from build123d import Plane

    return V.twisted_knuckle_2f_upper_right(V.solve_for_tilt(F_TILT)[0], F_PULL).mirror(Plane.XZ)


def link_knuckle(z):
    """第 1 へ直結する 45° の枝管。"""
    import p_valve4 as P
    import valve4_knuckle as V
    from build123d import Pos

    return Pos(0, 0, z - V.Z_F2) * P.v1_knuckle()


@part("hop_valve4")
def parts():
    import bore_cut
    import p_valve4 as P
    import valve4_knuckle as V
    import valve_row as VR
    from build123d import Pos, Rot
    from valve_case import valve_case

    x = VR.VALVES["valve4"]
    case = valve_case(openings={VR.Z_TOP - z: [(180.0 - a) % 360.0 for a in angles] for z, angles in HOLES.items()})
    ks = bore_cut.cut([bb_knuckle(), branch_knuckle(), link_knuckle(V.Z_F1), P.main_knuckle(), f_knuckle(), link_knuckle(V.Z_F2)], x)
    return {"valve4_case": Pos(x, 0, VR.Z_TOP) * Rot(0, 180, 0) * case,
            **dict(zip(("valve4_knuckle_F1_315_down", "valve4_knuckle_F1_45_45deg_plusx", "valve4_knuckle_F1_135_45deg", "valve4_knuckle_F2_225_twisted",
                       "valve4_knuckle_F2_315_twisted", "valve4_knuckle_F2_135_45deg"), ks))}


@part("hop_valve1_upper_right")
def valve1_upper_right():
    """{名前: 形}: 第 1 の右上の枝管。2 階とも第 4 へ向く 45° の枝管。"""
    import bore_cut
    import valve_row as VR
    from build123d import Pos, Rot
    from knuckle import knuckle

    x = VR.VALVES["valve1"]
    ks = bore_cut.cut([Pos(x, 0, z) * Rot(0, 0, 45) * Rot(180, 0, 0) * knuckle(45.0) for z in (17.0, 34.0)], x)
    return dict(zip(("valve1_knuckle_F1_45_plusx", "valve1_knuckle_F2_45_plusx"), ks))


def port(name):
    """枝管("bb"・"branch"・"f")の、端面の中心と外向きの軸。"""
    import math

    import numpy as np

    k = {"bb": bb_knuckle, "branch": branch_knuckle, "f": f_knuckle}[name]()
    ring = math.pi / 4 * (12.8**2 - 12.0**2)
    fs = [f for f in k.faces() if f.geom_type.name == "PLANE" and abs(f.area - ring) < 0.5]
    f = min(fs, key=lambda f: f.center().Y) if name == "bb" else max(fs, key=lambda f: f.center().X)
    return np.array(list(f.center())), np.array(list(f.normal_at()))
