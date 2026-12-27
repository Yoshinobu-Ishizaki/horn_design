"""model_milano の F/B♭ 切替の単弁(両翼に 1 つずつ、V4・V5。1 階建て、90° 回転)。

model202611 の第 1〜3 植込(2 階建て)から F 管の階を省き、開口側を CUT = 17 だけ短くしたもの。残すのは B♭ の階(Z 34)。
軸・肉の逃し・通路の断面と曲がり・内径のテーパの角度は cad/valves の valve_case・cad/rotor の rotor と同じ。
内径のテーパは、短くした開口側の端で第 1〜3 と同じ太い径から始める(中ブタとバルブキャップを第 1〜3 と共通にするため。2026-12-27 ユーザー指示)。座標は組立と同じ(軸は Z、x = y = 0)。

口は 3 つ使う(角度は Z まわり、+X から。+Z から見て +X が右、+Y が上)。4 つ目の口は開けない。
  V4(ベルの側)    共通 315°(右下、+Z から見て +X 向きで、+Z へ 29.46° 上がる。1番管へ)  B♭ 225°(左下、−Y 向き。第 1 の右上へ直結)  F 45°(右上、+X 向き。F 延長管へ)
  V5(吹込管の側)  ケースは V4 の左右対称。共通 225°(左下、+Z から見て −Y 向きで、+Z へ 33.77° 上がる。折れ角 54°。吹込管から)  B♭ 315°(右下、−Y 向き。第 3 の左上へ直結)  F 135°(左上、−X 向き。第 3 の F から)
どちらも反転して置く(FLIP): 回転子の付く側(ボスの側)が −Z、キャップの側が +Z。口の高さは変わらない。
通路は向かい合わせに 2 本。+90° 回すと、共通の口のつながる先が B♭ から F に替わる。180° 回すと元と同じ。
軸のカットは共通の 3 面(かまぼこ型。付け間違い防止)のまま。回転子の穴は、丸い側の逃げを 90° 離れた 2 方向に持ち、
ローターは 2 通りにだけ入る: 印 1 つ = 「離すと B♭、押すと F」、印 2 つ = 「離すと F、押すと B♭」(open F。2026-12-27 ユーザー指示)。逆向き(180°・−90°)には入らない。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/rotor/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

import m_levers  # noqa: E402  回転子の高さなど、共通のモジュールの値もここで決まる
from shape_cache import part  # noqa: E402

CUT = 17.0  # 省く F 管の階の高さ(階の間隔と同じ)
Z = 34.0  # 口の階(B♭ の階)
PORTS = {"valve4": {"common": 315.0, "bb": 225.0, "f": 45.0}, "valve5": {"common": 225.0, "bb": 315.0, "f": 135.0}}
TURN = {"valve4": {"common": 1, "bb": 1, "f": -1}, "valve5": {"common": 1, "bb": -1, "f": 1}}  # 枝管の折れる向き(+1 反時計回り)
V4_BEND = 50.5  # V4 の 1番管の側の枝管の折れ角。2番管が、F のループの L 字管(m_f2_tube)の上を 0.2 の隙間で越えるように決める(2026-12-27 ユーザー指示。52° から)
RAISED = {"valve4": ("common",), "valve5": ("common",)}  # set にしない(shape_cache が値の変化を見落とす)。ねじった枝管(折れ角・ねじりは raise_angles。孔の軸に沿って √2 抜く)
FLIP = {"valve4": True, "valve5": True}  # ボスの側を −Z へ向ける。X 軸まわりに 180° 回す: (x, y, z) → (x, −y, 2·Z − z)
ARM_REST = 225.0  # B♭ の状態での、回転子の足の向き(+X から、+Z から見て反時計回り)。F で 315°。足は X 方向に動く(m_linkage)
BAR_UP = 2.0  # 足の先のボスを、共通の形より高く(−Z へ)する量。V4 への連絡棒が、第 4 レバーの先の管(m_linkage)と同じ高さになる
PASS_MID = {"valve4": 270.0, "valve5": 270.0}  # B♭ の状態での通路の真ん中の向き


def _ports(v):
    """{口: (角度, 折れる向き)}。反転する前の座標。"""
    s = -1 if FLIP[v] else 1
    return {p: (s * a % 360.0, s * TURN[v][p]) for p, a in PORTS[v].items()}


def _place(v, shape):
    from build123d import Pos, Rot

    return Pos(0, 0, 2 * Z) * Rot(180, 0, 0) * shape if FLIP[v] else shape


def _turn():
    """共通の回転子・ストッパー(足は 45°)を、反転した後に足 1 が ARM_REST を向くように回す角度(反転する前の座標)。"""
    return -ARM_REST - 45.0


def bore_r(z):
    """内径(= ローターの外面)の半径。反転する前の座標。開口側の端 Z = CUT で、第 1〜3 の開口側の端と同じ。"""
    import rotor as R

    return R.bore_r(z - CUT)


def _bore():
    """内径のテーパ面の内側(両端を 1 延ばした円錐台)。反転する前の座標。"""
    import valve_case as VC
    from build123d import Align, Cone, Pos

    z0, z1 = CUT - 1.0, VC.Z_TOP - VC.Z_BORE_END + 1.0
    return Pos(0, 0, z0) * Cone(bore_r(z0), bore_r(z1), z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def _trim(k):
    """枝管から、内径へ出た分を切る。"""
    c = k - _bore()
    return c.solids()[0] if len(c.solids()) == 1 else c


@part("milano_wing_revolver")
def revolver(v):
    """回転子(B♭ の状態)。第 1〜3 と同じ足 1 本の形で、V4・V5 とも同じ部品(V5 はストッパーなし)。違うのは、ボスの高さ、穴の逃げが 2 方向、組む向きの印。"""
    import revolver as RV
    from build123d import Align, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    x, y = RV.PIN_C
    s = m_levers.revolver() + Pos(x, y, RV.Z1) * Cylinder(RV.PIN_R, RV.PIN_RAISE + BAR_UP, align=al)
    s = s - Rot(0, 0, -90) * RV.hole()  # 反転する前の座標なので、+Z から見ると +90°
    for a in (45.0, -45.0 - 7.0, -45.0 + 7.0):  # 丸い側の向きの印: 1 つ = B♭、2 つ = F
        s -= Rot(0, 0, a) * Pos(4.8, 0, RV.Z1 - 0.4) * Cylinder(0.4, 1, align=al)
    return _place(v, Rot(0, 0, _turn()) * s)


@part("milano_wing_stoppers")
def stoppers():
    """{名前: 形}: V4 のストッパーとゴム 2 つ。"""
    import stopper as ST
    import stopper_rubber as SR
    from build123d import Rot

    return {n: _place("valve4", Rot(0, 0, _turn()) * s) for n, s in [("stopper", ST.stopper()), *SR.stopper_rubbers()]}


def raise_angles(v):
    """持ち上がる枝管の (折れ角, 孔の軸まわりのねじり) [deg]。どちらも +Z から見て真っすぐ(V4 は +X、V5 は −Y の向き)に出る。
    V4: V4_BEND(Dahlia の第 4 は 52°・+Z へ 29.46°。2番管が低く通るように寝かせた)。
    V5: m_slides.V5_BEND = 54°(+Z へ 33.77°)。主管 1 の y は、この枝管の軸の延長と交わるように m_slides で決めてある。"""
    import m_slides
    import valve4_knuckle as V4K

    return V4K.solve(V4_BEND if v == "valve4" else m_slides.V5_BEND)[:2]


def raised_end(v, port="common"):
    """持ち上がる枝管の (端面の中心, 外向き)。単弁の軸を x = y = 0 とした座標。"""
    import math

    import valve4_knuckle as V4K
    from knuckle import D1, L2

    a = PORTS[v][port]
    d = V4K.exit_axis_world(*raise_angles(v), a)
    s, a = D1 + V4K.PULL_OUT, math.radians(a)
    return (s * math.cos(a) + L2 * d[0], s * math.sin(a) + L2 * d[1], Z + L2 * d[2]), d


@part("milano_wing_case")
def case(v):
    """単弁のケース。開口側の端(Z = CUT)には、元のケースと同じ外径の段(R 12.65、長さ 4.5)を付ける。"""
    import valve_case as VC
    from build123d import Align, Cylinder, Pos, Rot
    from valve_row import Z_TOP

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    c = VC.valve_case(openings={Z_TOP - Z: [(180.0 - a) % 360.0 for a, _ in _ports(v).values()]})
    c = c + VC.stopper_holes()  # ストッパーの取付けの穴は、V4 だけ、向きを変えてあけ直す
    c = Pos(0, 0, Z_TOP) * Rot(0, 180, 0) * c
    if v == "valve4":
        c = c - Rot(0, 0, _turn()) * Pos(0, 0, Z_TOP) * Rot(0, 180, 0) * VC.stopper_holes()
    c = c - Pos(0, 0, -5) * Cylinder(40, CUT + 5, align=al)
    floor = Z_TOP - VC.Z_BORE_END  # 内側の底。真ん中のボスは残す
    c = c - (_bore() - Pos(0, 0, floor) * Cylinder(40, 5, align=al) - Pos(0, 0, Z_TOP - VC.BOSS_TOP) * Cylinder(5.5, 20, align=al))
    return _place(v, c - Pos(0, 0, CUT) * (Cylinder(20, 4.5, align=al) - Cylinder(12.65, 4.5, align=al)))


@part("milano_wing_caps")
def caps(v):
    """{名前: 形}: 中ブタとバルブキャップ(2026-12-27 ユーザー指示)。第 1〜3 と同じ部品を、短いケースの開口側の端(反転する前の Z = CUT)に付ける。
    内径の太い側の径が第 1〜3 と同じなので、中ブタも同じ物が入る。"""
    import inner_cap as IC
    import valve_cap as VC
    from build123d import Pos

    return {n: _place(v, Pos(0, 0, CUT) * s) for n, s in (("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()))}


@part("milano_wing_knuckles")
def knuckles(v):
    """{口: 枝管}(内径へ出た分は切ってある)。"""
    from build123d import Plane, Pos, Rot
    from knuckle import knuckle

    out = {}
    for port, (a, turn) in _ports(v).items():
        if port in RAISED[v]:  # +Z から見て反時計回りに 45° 折れて、+Z へ上がる
            import valve4_knuckle as V4K

            th, ps = raise_angles(v)
            k = Pos(0, 0, Z) * Rot(0, 0, PORTS[v][port]) * Pos(V4K.PULL_OUT, 0, 0) * Rot(ps, 0, 0) * knuckle(th)
            out[port] = _place(v, _trim(_place(v, k)))  # _place は 2 回かけると元に戻る
            continue
        k = knuckle(45.0)
        out[port] = _place(v, _trim(Pos(0, 0, Z) * Rot(0, 0, a) * (k if turn > 0 else k.mirror(Plane.XZ))))
    return out


@part("milano_wing_rotor")
def rotor(v, f=False):
    """単弁のローター。f: F 管の状態(+90°)。軸のカットは回転子の向きに合わせる。"""
    import rotor as R
    from build123d import Align, Cone, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z0, z1, z2 = R.Z0 + CUT, R.Z1, R.shaft_end()
    r2a, r2b = R.shaft2_r()

    def ring(od, z):
        return Pos(0, 0, z) * (Cylinder(od / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))

    b = Pos(0, 0, z0) * Cone(bore_r(z0), bore_r(z1), z1 - z0, align=al)
    b += Pos(0, 0, z1) * Cone(R.shaft_r(z1), R.shaft_r(z2), z2 - z1, align=al)
    b += Pos(0, 0, z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=al)
    b = b - ring(R.RELIEF_OD, z0) - ring(R.RELIEF2_OD, z1 - R.RELIEF_DEPTH) - R.flats(rot=_turn())
    pa = Rot(0, 0, PASS_MID[v] - 90.0) * R.passage(Z)  # rotor.passage の真ん中は 90°
    b = b - pa - Rot(0, 0, 180) * pa
    return Rot(0, 0, 90.0 if f else 0.0) * _place(v, b)  # 向かい合わせの 2 本なので、反転しても通路の向きは同じ
