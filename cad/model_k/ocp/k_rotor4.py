"""model_k の第 4 ローター(90° 回転。一度 120° 回転にしたが、2026-12-23 ユーザー指示で戻した)。

外形(本体・軸・肉の逃し・軸のカット)と通路の断面・曲がりは第 1〜3 と同じ(cad/rotor の rotor.py)。違うのは通路の向きだけで、
上下の階で 90° ずらす。口は 0°(+X)・180°(−X)・270°(−Y)、90° は止めてある。組立での基本姿勢は B♭ 管の状態(model_k.V4_ROTOR_BASE)。

  階(Z)     | F 管の状態(ここで作る向き)       | B♭ 管の状態(Z まわりに 90° 回す)
  2 階(34) | 270° 吹込管 – 180° F 管のループへ | 270° 吹込管 – 0° 第 3 の B♭
  1 階(17) | 0° 第 3 の F から – 270° ベル     | 180° 第 1 の B♭ から – 270° ベル

各階とも、向かい側にもう 1 本の通路がある(第 1〜3 と同じ。止めた 90° と残りの口をつなぐ)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "cad/valves/ocp", ROOT / "cad/rotor/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

# rotor.passage は 45°–135° の口をつなぐ(真ん中が 90°)。それを Z まわりに回す角度(階の Z → 度)
PASS_ROT = {34.0: 135.0, 17.0: -135.0}  # 真ん中が 225°(180°–270°)、315°(270°–0°)
FLAT_ROT = -90.0  # 軸のカットの向き。組立の基本姿勢(+90°)で第 2・3 植込と同じ向きになり、回転子も同じ向きで付く(2026-12-25)


@part("k_rotor4")
def rotor4():
    """第 4 ローター(軸が原点、組立の Z。F 管の状態)。"""
    import rotor as R
    from build123d import Align, Cone, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z2 = R.shaft_end()
    r2a, r2b = R.shaft2_r()

    def ring(od, z):
        return Pos(0, 0, z) * (Cylinder(od / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))

    body = Pos(0, 0, R.Z0) * Cone(R.bore_r(R.Z0), R.bore_r(R.Z1), R.Z1 - R.Z0, align=al)
    body += Pos(0, 0, R.Z1) * Cone(R.shaft_r(R.Z1), R.shaft_r(z2), z2 - R.Z1, align=al)
    body += Pos(0, 0, R.Z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=al)
    body = body - ring(R.RELIEF_OD, R.Z0) - ring(R.RELIEF2_OD, R.Z1 - R.RELIEF_DEPTH) - R.flats(rot=FLAT_ROT)
    for z, a in PASS_ROT.items():
        pa = R.passage(z)
        body = body - Rot(0, 0, a) * pa - Rot(0, 0, a + 180.0) * pa
    return body.solids()[0] if len(body.solids()) == 1 else body
