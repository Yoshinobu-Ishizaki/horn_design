"""Pine の第 4 ローター。軸のまわり・大きさ・通路の断面と曲がりは第 1〜3 と同じ(cad/rotor の rotor.py)で、通路の向きが 1 階と 2 階で 90° ずれる(model_k の第 4 と同じ考え方)。

90° 回すと 2 つの階が同時に切り替わる。角度は、ワールドの +X から反時計回り(+Z から見て)。

  階(Z)     | B♭ 管の状態(基本姿勢)         | F 管の状態(90° 回す)
  2 階(34) | 225° 吹込管 – 135° 第 1 の B♭ へ | 225° 吹込管 – 315° F 管のループへ
  1 階(17) | 225° B♭ の戻り – 315° 1番管へ   | 45° F の戻り – 315° 1番管へ

どの階にも、向かい側にもう 1 本の通路がある(第 1〜3 と同じ)。通路は 180° で重なるので、回す向きはどちらでもよい。
基本姿勢を B♭ 管にしたのは model_k に合わせた仮の決め。軸のカットの向きは Dahlia の第 4 と同じ。
"""

from __future__ import annotations

import model202701
from shape_cache import part

PASS_ROT = {34.0: 90.0, 17.0: 0.0}  # 基本姿勢での、通路(rotor.passage は 45°–135° の口をつなぐ)を Z まわりに回す角度
LINKS = {"Bb": {34.0: (225.0, 135.0), 17.0: (225.0, 315.0)}, "F": {34.0: (225.0, 315.0), 17.0: (45.0, 315.0)}}  # 状態 → 階 → つながる口
TURN = {"Bb": 0.0, "F": 90.0}  # 状態 → 基本姿勢からの回転


@part("pine_rotor4")
def rotor4():
    """ローター(軸が原点、組立の Z。基本姿勢)。"""
    import sys

    sys.path.append(str(model202701.ROOT / "cad/rotor/ocp"))
    import rotor as R
    from build123d import Align, Cone, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z2 = R.shaft_end()
    r2a, r2b = R.shaft2_r()

    def ring(od, z):  # 端面の肉の逃し
        return Pos(0, 0, z) * (Cylinder(od / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))

    body = Pos(0, 0, R.Z0) * Cone(R.bore_r(R.Z0), R.bore_r(R.Z1), R.Z1 - R.Z0, align=al)
    body += Pos(0, 0, R.Z1) * Cone(R.shaft_r(R.Z1), R.shaft_r(z2), z2 - R.Z1, align=al)
    body += Pos(0, 0, R.Z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=al)
    body = body - ring(R.RELIEF_OD, R.Z0) - ring(R.RELIEF2_OD, R.Z1 - R.RELIEF_DEPTH) - R.flats(rot=R.FLAT_ROT_V4)
    for z, a in PASS_ROT.items():
        pa = R.passage(z)
        body = body - Rot(0, 0, a) * pa - Rot(0, 0, a + 180.0) * pa
    return body.solids()[0]


def parts(state="Bb"):
    """{名前: 形}: 組立の位置。state は "Bb"(基本姿勢)か "F"。"""
    import valve_row as VR
    from build123d import Pos, Rot

    return {"valve4_rotor": Pos(VR.VALVES["valve4"], 0, 0) * Rot(0, 0, TURN[state]) * rotor4()}
