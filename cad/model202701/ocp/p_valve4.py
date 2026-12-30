"""Pine の第 4 植込のケースと枝管。大きさは Dahlia と同じで、軸の x(model202701.V4_X)と口の使い方が違う(2026-12-27 ユーザー指示)。

- 吹込管からの経路は 2 階左下(225°)に入り、1番管への経路は 1 階右下(315°)から出る(Dahlia は 1 階左下に入り、2 階右下から出る)。
- 左下 2 階(主管補助管へ)の枝管は、仰角 MAIN_TILT の斜め上げ。桂と、下の B♭ 管の戻りの間を空けるため、Dahlia(34.2°)より上げる(main_knuckle。2026-12-29 ユーザー指示)。左下 1 階は、軸が B♭ 管の戻りの直線と交わる仰角にする(back_knuckle。2026-12-29。前は Dahlia と同じ 29.5°)。右下 1 階の枝管は、軸がベルの平面と 1番管の直線の y(p_branch1.LINE_Y)で交わる仰角にする(out_knuckle。2026-12-29。前は 1 階左下の鏡像で 29.5°)。
- ローターの通路は隣り合う口(90°)をつなぐので、どちらの状態でも使う口が真ん中に来るよう、口は 2 階が 135°・225°・315°、1 階が 45°・225°・315° になる
  (Dahlia と 1 階・2 階が入れ替わる)。
- F 管: 2 階左下 → 2 階右下(+X 向き)→ F 管のループ(p_f_loop)、戻りは 1 階右上(+X 向きで斜め上げ)→ 1 階右下。
- B♭ 管: 2 階左下 → 2 階左上 → 第 1 の 2 階右上へ直結、戻りは 1 階左下 → 1 階右下。
- だから F のとき 2 階は 225–315、1 階は 45–315、B♭ のとき 2 階は 225–135、1 階は 225–315 をつなぐ。通路の向きが 1 階と 2 階で 90° ずれたローターが要る
  (Dahlia のローターは上下で同じ向きなので使えない。model_k の第 4 と同じ考え方)。90° 回すと 2 つの階が同時に切り替わる。ローターはまだ作っていない。
角度はワールドの +X から反時計回り(+Z から見て、+X が右)。
"""

from __future__ import annotations

import model202701
from shape_cache import part

F_IN = (58.0, 2.35)  # 1 階右上(F 管の戻り)の枝管の折れ角 θ と、孔軸に沿って抜く量。仰角 41.5°(2026-12-29。下を横切る V1 からの F 管との隙間を 1.6 にする。前は θ 56・2.1 で 37.7°、その前は θ 52・√2 で 29.5°)。抜く量は、曲げの内側がケースに触れない限界 約 1.8 に 0.3 の余裕
PULL = 1.95  # 1 階右下(1番管へ)・左下(B♭ 管の戻り)の枝管を孔軸に沿って抜く量。折れ角 約 54° の 2 階左下(valve4_knuckle.PULL_OUT_2F)と同じ
MAIN_TILT, MAIN_PULL = 38.0, 2.3  # 2 階左下(主管補助管へ)の枝管の仰角と、孔軸に沿って抜く量(折れ角 56°。2.1 だと桂とケースの間が 0.11 になる)。前は Dahlia と同じ 34.2°・1.95
HOLES = {17.0: (45.0, 225.0, 315.0), 34.0: (135.0, 225.0, 315.0)}  # 階の高さ z → 孔の角度


def aimed_knuckle(y, z):
    """1 階左下の枝管。出口の軸の XY 投影は −Y、仰角は、軸が (y, z) を通る値。"""
    import math

    import valve4_knuckle as V
    from knuckle import D1

    s = (PULL + D1) / math.sqrt(2)  # 折れ点は、第 4 の中心から (−s, −s)
    return V.twisted_knuckle(*V.solve_for_tilt(math.degrees(math.atan2(z - V.Z_F1, -y - s))), PULL, V.Z_F1)


def out_knuckle():
    """1 階右下(1番管へ)の枝管。軸がベルの平面と y = p_branch1.LINE_Y で交わる(1番管の直線をベルの平面から外さないため)。"""
    import p_branch1
    import valve4_knuckle as V
    from build123d import Plane

    return aimed_knuckle(p_branch1.LINE_Y, p_branch1.plane_z(p_branch1.LINE_Y)).mirror(Plane.YZ.offset(V.X_VALVE4))


def main_knuckle():
    """2 階左下(主管補助管へ)の枝管。出口の軸の XY 投影は −Y、仰角 MAIN_TILT。"""
    import valve4_knuckle as V

    return V.twisted_knuckle(*V.solve_for_tilt(MAIN_TILT), MAIN_PULL, V.Z_F2)


def v1_knuckle():
    """2 階左上(第 1 へ直結)の 45° の枝管。第 4 をずらした分だけ 2 本目を伸ばし、第 1 の枝管と同じ所で突き合わせる。"""
    import valve4_knuckle as V
    from build123d import Pos, Rot
    from knuckle import L2, knuckle

    return Pos(V.X_VALVE4, 0, V.Z_F2) * Rot(0, 0, V.CONNECT_ANGLE) * knuckle(45.0, l2=L2 + model202701.V4_DX)


def back_knuckle():
    """1 階左下(B♭ 管の戻り)の枝管。軸が戻りの直線と交わる(L 字を平面の中の曲げにするため)。"""
    import p_returns

    return aimed_knuckle(p_returns.BB_Y, p_returns.BB_Z)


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
    ks = bore_cut.cut([back_knuckle(), main_knuckle(), out_knuckle(), V.knuckle_2f_right(), v1_knuckle(),
                      Pos(0, 0, V.Z_F1 - V.Z_F2) * V.twisted_knuckle_2f_upper_right(*F_IN)], x)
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

    k = {"F1_225": back_knuckle, "F1_315": out_knuckle, "F2_225": main_knuckle, "F1_45": lambda: Pos(0, 0, V.Z_F1 - V.Z_F2) * V.twisted_knuckle_2f_upper_right(*F_IN)}[name]()
    ring = math.pi / 4 * (12.8**2 - 12.0**2)
    f = max((f for f in k.faces() if f.geom_type.name == "PLANE" and abs(f.area - ring) < 0.5), key=lambda f: f.normal_at().Z)
    return np.array(list(f.center())), np.array(list(f.normal_at()))
