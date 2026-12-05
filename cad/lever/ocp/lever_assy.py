"""2レバーの組(2レバー・レバー指板・鍵管)をレバーホルダに置く(2026-12-03)。

- 鍵管(長さ 18)を、レバーホルダの溝 SLOT(幅 18)の中に、孔(φ3)の軸と同軸に置く。鍵管の中央(レバーの厚さの中央)が溝の中央。
- 向き: 単品のレバーの Z(孔の軸)→ ホルダの X(取付けの孔 1 → 2 の向き)、Y(腕を下ろす向き)→ ホルダの -Y(足の向き、
  相手から離れる側)、X → ホルダの Z。そこから孔の軸まわりに ANGLE 回す(暫定 0)。
- FLIP(2026-12-05): 腕を -Z に向けたまま、腕の向き(単品の Y)のまわりに 180° 回す(指板・U が組立の +Y 側へ)。
- 2026-12-05: さらに組立の Y 軸まわりに反転して腕を +Z へ。腕の向きまわり 180° と Y まわり 180° を合わせると孔の軸まわり 180° なので、
  ANGLE = 180、FLIP = False と同じ。

    表示は管体組立(valve12_ferrules の hook)で。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SLOT = 2  # レバーホルダの溝(1〜3)
ANGLE = 180.0  # 孔の軸まわりの回転(度)。2026-12-05: 腕を +Z へ(下の FLIP と組立の Y まわりの反転を合わせたもの)
FLIP = False  # 腕の向きのまわりに 180° 回す(2026-12-05 に一度 True、そのあと Y まわりの反転で ANGLE = 180 に置き換え)


def lever_location(holder_loc):
    from build123d import Location, Plane, Pos, Rot, Vector

    import lever2 as L
    import lever_holder as LH

    c = LH.slot_pivot(SLOT)
    pivot = Location(Plane(origin=Vector(*c), x_dir=Vector(0, 0, 1), z_dir=Vector(1, 0, 0)))  # 単品の y = 0 → ホルダの -Y
    flip = Rot(0, 180, 0) if FLIP else Rot(0, 0, 0)  # 単品の Y(腕の向き)まわり、厚さの中央で
    return holder_loc * pivot * Rot(0, 0, ANGLE) * flip * Pos(0, 0, -L.THICK / 2)


def parts(holder_loc):
    """[(名前, 形)]: 組立の位置に置いた 2レバー・レバー指板・鍵管。"""
    import finger_plate as F
    import key_tube as K
    import lever2 as L

    loc = lever_location(holder_loc)
    return [("lever2", loc * L.lever2()), ("lever2_finger_plate", loc * F.finger_plate()), ("lever2_key_tube", loc * K.key_tube())]
