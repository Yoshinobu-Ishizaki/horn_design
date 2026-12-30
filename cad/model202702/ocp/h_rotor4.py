"""Hop の第 4 ローター。形は第 1〜3 と同じ(cad/rotor)。口の割り当てが 1 階と 2 階で同じ向きの通路になるので、Pine や K のような専用品は要らない。

  階(Z)     | B♭ 管の状態(基本姿勢)          | F 管の状態(90° 回す)
  2 階(34) | 225° 吹込管 – 135° 第 1 へ       | 225° 吹込管 – 315° F 管へ
  1 階(17) | 315° B♭ の戻り – 45° 2番管へ     | 135° 第 1 から – 45° 2番管へ
"""

from __future__ import annotations

import model202702
from shape_cache import part

TURN = {"Bb": 0.0, "F": 90.0}


@part("hop_rotor4")
def rotor4():
    """ローター(軸が原点、基本姿勢)。軸のカットの向きは Pine の第 4 と同じ。"""
    import sys

    sys.path.append(str(model202702.ROOT / "cad/rotor/ocp"))
    import rotor as R
    from build123d import Rot

    return Rot(0, 0, 90) * R.rotor(R.FLAT_ROT_V4 - 90.0)


def parts(state="Bb"):
    import valve_row as VR
    from build123d import Pos, Rot

    return {"valve4_rotor": Pos(VR.VALVES["valve4"], 0, 0) * Rot(0, 0, TURN[state]) * rotor4()}
