"""model_milano の F/B♭ 切替の単弁(両翼に 1 つずつ。1 階建て、90° 回転)。

model202611 の第 1〜3 植込(2 階建て)から F 管の階を省き、開口側を CUT = 17 だけ短くしたもの。残すのは B♭ の階(Z 34)。
内径のテーパ・軸・肉の逃し・通路の断面と曲がりは cad/valves の valve_case・cad/rotor の rotor と同じ。座標は組立と同じ(軸は Z、x = y = 0)。

口は 3 つ使う(角度は Z まわり、+X から):
  右翼(x = +70、吹込管の側)  共通 225°(主管補助管から)  B♭ 135°(第 1 の B♭ へ直結)  F 315°(F 管のループへ)
  左翼(x = −70、ベルの側)    共通 315°(1番管へ)        B♭ 45°(第 3 の B♭ から直結)   F 225°(F 管のループから)
通路は向かい合わせに 2 本。どちらの翼も同じ向きに +90° 回すと、共通の口のつながる先が B♭ から F に替わる。
そのため、同じ向きの腕を 1 本の棒でつなげば、2 つを同時に切り替えられる。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/rotor/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

CUT = 17.0  # 省く F 管の階の高さ(階の間隔と同じ)
Z = 34.0  # 口の階(B♭ の階)
PORTS = {"right": {"common": 225.0, "bb": 135.0, "f": 315.0}, "left": {"common": 315.0, "bb": 45.0, "f": 225.0}}
TURN = {"right": {"common": 1, "bb": 1, "f": -1}, "left": {"common": -1, "bb": -1, "f": 1}}  # 枝管の折れる向き(+1 反時計回り)。共通・F は −Y、B♭ は第 1〜3 の側(±X)へ
PASS_MID = {"right": 180.0, "left": 0.0}  # B♭ の状態での通路の真ん中の向き


@part("milano_wing_case")
def case(side):
    """単弁のケース。開口側の端(Z = CUT)には、元のケースと同じ外径の段(R 12.65、長さ 4.5)を付ける。"""
    import valve_case as VC
    from build123d import Align, Cylinder, Pos, Rot
    from valve_row import Z_TOP

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    c = VC.valve_case(openings={Z_TOP - Z: [(180.0 - a) % 360.0 for a in PORTS[side].values()]})
    c = Pos(0, 0, Z_TOP) * Rot(0, 180, 0) * c - Pos(0, 0, -5) * Cylinder(40, CUT + 5, align=al)
    return c - Pos(0, 0, CUT) * (Cylinder(20, 4.5, align=al) - Cylinder(12.65, 4.5, align=al))


@part("milano_wing_knuckles")
def knuckles(side):
    """{口: 枝管}(内径へ出た分は切ってある)。"""
    import bore_cut
    from build123d import Plane, Pos, Rot
    from knuckle import knuckle

    out = {}
    for port, a in PORTS[side].items():
        k = knuckle(45.0)
        out[port] = bore_cut.cut([Pos(0, 0, Z) * Rot(0, 0, a) * (k if TURN[side][port] > 0 else k.mirror(Plane.XZ))], 0.0)[0]
    return out


@part("milano_wing_rotor")
def rotor(side, f=False):
    """単弁のローター。f: F 管の状態(+90°)。軸のカットの向きは第 1〜3 と同じで、仮(回転子を付けるときに決める)。"""
    import rotor as R
    from build123d import Align, Cone, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z0, z1, z2 = R.Z0 + CUT, R.Z1, R.shaft_end()
    r2a, r2b = R.shaft2_r()

    def ring(od, z):
        return Pos(0, 0, z) * (Cylinder(od / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))

    b = Pos(0, 0, z0) * Cone(R.bore_r(z0), R.bore_r(z1), z1 - z0, align=al)
    b += Pos(0, 0, z1) * Cone(R.shaft_r(z1), R.shaft_r(z2), z2 - z1, align=al)
    b += Pos(0, 0, z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=al)
    b = b - ring(R.RELIEF_OD, z0) - ring(R.RELIEF2_OD, z1 - R.RELIEF_DEPTH) - R.flats()
    pa = Rot(0, 0, PASS_MID[side] - 90.0) * R.passage(Z)  # rotor.passage の真ん中は 90°
    b = b - pa - Rot(0, 0, 180) * pa
    return Rot(0, 0, 90.0 if f else 0.0) * b
