"""Pine の第 4 植込のケースと枝管。軸の位置と大きさは Dahlia と同じで、口の使い方が違う(2026-12-27 ユーザー指示)。

- 吹込管からの経路は 2 階左下(225°)に入り、1番管への経路は 1 階右下(315°)から出る(Dahlia は 1 階左下に入り、2 階右下から出る)。
- 左下の枝管 2 本(1 階・2 階)は Dahlia と同じ、斜め上げの枝管。右下 1 階の枝管は、Dahlia の 2 階右下と同じ形・向き(1 階左下の鏡像)を 1 階に下ろしたもの。
- ローターの通路は隣り合う口(90°)をつなぐので、どちらの状態でも使う口が真ん中に来るよう、口は 2 階が 135°・225°・315°、1 階が 45°・225°・315° になる
  (Dahlia と 1 階・2 階が入れ替わる)。
- F 管: 2 階左下 → 2 階右下(+X 向き)→ F 管のループ(p_f_loop)、戻りは 1 階右上(+X 向きで斜め上げ)→ 1 階右下。
- B♭ 管: 2 階左下 → 2 階左上 → 第 1 の 2 階右上へ直結、戻りは 1 階左下 → 1 階右下。
- だから F のとき 2 階は 225–315、1 階は 45–315、B♭ のとき 2 階は 225–135、1 階は 225–315 をつなぐ。通路の向きが 1 階と 2 階で 90° ずれたローターが要る
  (Dahlia のローターは上下で同じ向きなので使えない。model_k の第 4 と同じ考え方)。90° 回すと 2 つの階が同時に切り替わる。ローターはまだ作っていない。
角度はワールドの +X から反時計回り(+Z から見て、+X が右)。
"""

from __future__ import annotations

import model202701  # noqa: F401  (import のパスを足す)
from shape_cache import part

HOLES = {17.0: (45.0, 225.0, 315.0), 34.0: (135.0, 225.0, 315.0)}  # 階の高さ z → 孔の角度


@part("pine_valve4")
def parts():
    """{名前: 形}: ケースと、枝管 6 本。"""
    import bore_cut
    import valve4_knuckle as V
    import valve_row as VR
    from build123d import Pos, Rot
    from valve_case import valve_case

    x = VR.VALVES["valve4"]
    case = valve_case(openings={VR.Z_TOP - z: [(180.0 - a) % 360.0 for a in angles] for z, angles in HOLES.items()})
    ks = bore_cut.cut([V.twisted_knuckle(), V.twisted_knuckle_2f(), V.mirrored_twisted_knuckle(), V.knuckle_2f_right(), V.connect_knuckle(V.Z_F2),
                      Pos(0, 0, V.Z_F1 - V.Z_F2) * V.twisted_knuckle_2f_upper_right()], x)
    return {"valve4_case": Pos(x, 0, VR.Z_TOP) * Rot(0, 180, 0) * case,
            **dict(zip(("valve4_knuckle_F1_225_twisted", "valve4_knuckle_F2_225_twisted", "valve4_knuckle_F1_315_twisted_mirror",
                       "valve4_knuckle_F2_315_45deg_plusx", "valve4_knuckle_F2_135_45deg", "valve4_knuckle_F1_45_twisted"), ks))}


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


def port(name):
    """斜め上げの枝管("F1_225"・"F1_315"・"F1_45"・"F2_225")の、端面の中心と外向きの軸。"""
    import math

    import numpy as np
    import valve4_knuckle as V
    from build123d import Pos

    k = {"F1_225": V.twisted_knuckle, "F1_315": V.mirrored_twisted_knuckle, "F2_225": V.twisted_knuckle_2f, "F1_45": lambda: Pos(0, 0, V.Z_F1 - V.Z_F2) * V.twisted_knuckle_2f_upper_right()}[name]()
    ring = math.pi / 4 * (12.8**2 - 12.0**2)
    f = max((f for f in k.faces() if f.geom_type.name == "PLANE" and abs(f.area - ring) < 0.5), key=lambda f: f.normal_at().Z)
    return np.array(list(f.center())), np.array(list(f.normal_at()))


V3_BB = (-35.0 - 17.5 * 0.5**0.5, 17.5 * 0.5**0.5, 34.0)  # 第 3 の 2 階左上の、斜め 45° のまっすぐな枝管の端面(向きは 135°)


@part("pine_valve3_upper_left")
def valve3_upper_left():
    """{名前: 形}: 第 3 の 2 階左上。1 階と同じ、斜め 45° を向くまっすぐな管にする(B♭ 管の戻りを上から大きく回すため。Claude の案)。"""
    import bore_cut
    import valve_row as VR
    from build123d import Pos, Rot
    from knuckle import S_START, straight_tube

    x = VR.VALVES["valve3"]
    return {"valve3_tube_F2_135": bore_cut.cut([Pos(x, 0, 34) * Rot(0, 0, 135) * straight_tube(S_START, VR.STRAIGHT_TUBE_END)], x)[0]}
