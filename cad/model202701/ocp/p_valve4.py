"""Pine の第 4 植込のケースと枝管。軸の位置と大きさは Dahlia と同じで、口の使い方が違う(2026-12-27 ユーザー指示)。

- 吹込管からの経路は 2 階左下(225°)に入り、1番管への経路は 1 階右下(315°)から出る(Dahlia は 1 階左下に入り、2 階右下から出る)。
- 左下の枝管 2 本(1 階・2 階)は Dahlia と同じ、斜め上げの枝管。右下 1 階の枝管は、Dahlia の 2 階右下と同じ形・向き(1 階左下の鏡像)を 1 階に下ろしたもの。
- ローターの通路は隣り合う口(90°)をつなぐので、どちらの状態でも使う口が真ん中に来るよう、口は 2 階が 135°・225°・315°、1 階が 45°・225°・315° になる
  (Dahlia と 1 階・2 階が入れ替わる)。
- F 管のときは 2 階左下 → 2 階右下(+X 向きの枝管)→ F 管のループ(p_f_loop)、戻りは 1 階左下 → 1 階右下。
- B♭ 管のときは 2 階左下 → 2 階左上 → 第 1 の 2 階右上へ直結(F の口が決まったので、残る口からこうなる)、戻りは 1 階右上 → 1 階右下。
  1 階右上の枝管はまだ決めていないので、孔だけをあけてある。
角度はワールドの +X から反時計回り(+Z から見て、+X が右)。
"""

from __future__ import annotations

import model202701  # noqa: F401  (import のパスを足す)
from shape_cache import part

HOLES = {17.0: (45.0, 225.0, 315.0), 34.0: (135.0, 225.0, 315.0)}  # 階の高さ z → 孔の角度


@part("pine_valve4")
def parts():
    """{名前: 形}: ケースと、枝管 5 本(1 階右上はまだない)。"""
    import bore_cut
    import valve4_knuckle as V
    import valve_row as VR
    from build123d import Pos, Rot
    from valve_case import valve_case

    x = VR.VALVES["valve4"]
    case = valve_case(openings={VR.Z_TOP - z: [(180.0 - a) % 360.0 for a in angles] for z, angles in HOLES.items()})
    ks = bore_cut.cut([V.twisted_knuckle(), V.twisted_knuckle_2f(), V.mirrored_twisted_knuckle(), V.knuckle_2f_right(), V.connect_knuckle(V.Z_F2)], x)
    return {"valve4_case": Pos(x, 0, VR.Z_TOP) * Rot(0, 180, 0) * case,
            **dict(zip(("valve4_knuckle_F1_225_twisted", "valve4_knuckle_F2_225_twisted", "valve4_knuckle_F1_315_twisted_mirror",
                       "valve4_knuckle_F2_315_45deg_plusx", "valve4_knuckle_F2_135_45deg"), ks))}


@part("pine_valve1_upper_right")
def valve1_upper_right():
    """{名前: 形}: 第 1 の右上の枝管。1 階は斜め 45° を向くまっすぐな管(F 管のループが入る。2026-12-27 ユーザー指示)、2 階は第 4 へ向く 45° の枝管。"""
    import bore_cut
    import valve_row as VR
    from build123d import Pos, Rot
    from knuckle import S_START, knuckle, straight_tube

    at = lambda z: Pos(VR.VALVES["valve1"], 0, z) * Rot(0, 0, 45)  # noqa: E731
    ks = bore_cut.cut([at(17.0) * straight_tube(S_START, VR.STRAIGHT_TUBE_END), at(34.0) * Rot(180, 0, 0) * knuckle(45.0)], VR.VALVES["valve1"])
    return dict(zip(("valve1_tube_F1_45", "valve1_knuckle_F2_45_plusx"), ks))


def bell_port():
    """1番管への口(1 階右下)の、端面の中心と外向きの軸。1 階左下の枝管の端面を、第 4 の軸を通る YZ 平面で鏡映した値。"""
    import math

    import numpy as np
    import valve4_knuckle as V

    ring = math.pi / 4 * (12.8**2 - 12.0**2)
    f = max((f for f in V.mirrored_twisted_knuckle().faces() if f.geom_type.name == "PLANE" and abs(f.area - ring) < 0.5), key=lambda f: -f.normal_at().Y)
    return np.array(list(f.center())), np.array(list(f.normal_at()))
