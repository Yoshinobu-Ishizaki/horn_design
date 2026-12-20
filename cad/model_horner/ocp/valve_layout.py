"""model_horner の植込の並び(2026-12-20、仮)。

第 1〜3: model202611 と同じ植込のユニット(cad/valves/ocp/valve_row.py)をそのまま置く。
  ワールドの座標は model202611 と同じ: 第 3 / 第 2 / 第 1 が x = -35 / 0 / +35、軸は Z、ケースの開口(蓋)の側が Z = 0 の面、
  枝管の階は F 管が Z 17・B♭ 管が Z 34。抜差は -Y 側へ伸びる。
第 4: 形は model202611 と同じ(ケースと枝管 6 本。cad/valves/ocp/valve_row.py・all_slides.valve4_knuckles)。
  ただし 2 階右下(315°)の枝管は +X を向く 45° 枝管(valve4_knuckle.knuckle_2f_right)にする(2026-12-20)。
  2 階の右上(45°)の孔はやめて左上(135°)に明け、枝管は 1 本目の先から右へ C 字に曲がって +X を向く
  円弧(R 9、135°)と直線 5 にする。1 本目の長さは、第 3 の出口の Y を第 4 の 1 階左下の出口の Y にそろえて決め、第 4 も同じ形(2026-12-20)。
  1 階左下(225°)の枝管は -X を向く 45° 枝管にする(2026-12-20)。
  1 階の右下(315°)の孔はやめて右上(45°)に明け、枝管は +X を向く 45° 枝管にする(2026-12-20)。
  1 階左上(135°、1番管へ)の枝管は、135° を向くまっすぐな管(端面は第 4 の中心から 17.5)にする(2026-12-20)。
  その先に「への字」の管(直線 5、円弧 R 10 で反時計回りに 45°、直線 5。出口は −X 向き)をつなぐ(2026-12-20)。
第 1 の 2 階右上(45°)のまっすぐな管は、+X を向く 45° 枝管にする(2026-12-20)。
第 4 の 2 階右下と第 1 の 2 階右上の枝管の出口を、J 字の曲管(R 12、第 4 側の直線 5)でつなぐ(2026-12-20)。
第 3 の C 字の出口と第 4 の 1 階左下の出口を、まっすぐな管でつなぐ(2026-12-20)。
第 3 の 2 階左上(135°)の枝管も、第 4 と同じ形の C 字の枝管にする(2026-12-20)。
  model202611 の第 4(x = 70、y = 0、階は Z 17 / 34)を平行移動して置く:
  - Z: +17。第 4 の 1 階(Z 17 → 34)を第 1〜3 の B♭ の階(Z 34)にそろえる。
  - X: 第 1 の右 35(x = 70。model202611 と同じ)。
  - Y: sqrt(24² − 17²) + 20 = 36.941(抜差と反対の +Y 側。+20 は 2026-12-20 ユーザー指示)。

    uv run python cad/model_horner/ocp/valve_layout.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
sys.path.insert(0, str(ROOT / "src"))

PITCH = 35.0
V1_X = PITCH
V4_X = V1_X + 35.0  # 第 1 の右 35
V4_Y = math.sqrt(24.0**2 - 17.0**2) + 20.0  # 36.941。√(24² − 17²) = 16.941 に +20(2026-12-20 ユーザー指示)
V4_DZ = 17.0  # 第 4 の 1 階を第 1〜3 の B♭ の階にそろえる
V4_X_202611 = 70.0  # model202611 の第 4 の x(valve_row.VALVE4_X)


V4_F1_135_TUBE_END = 17.5  # 第 4 の 1 階左上のまっすぐな管の出口の端面の、第 4 の中心からの距離(2026-12-20)


def v4_f1_135_exit():
    """第 4 の 1 階左上のまっすぐな管の出口の端面の中心(ワールド)と外向きの軸(135°)。"""
    a = math.radians(135.0)
    return (V4_X + V4_F1_135_TUBE_END * math.cos(a), V4_Y + V4_F1_135_TUBE_END * math.sin(a), 17.0 + V4_DZ), (math.cos(a), math.sin(a), 0.0)


HE_STRAIGHT, HE_R, HE_TURN = 5.0, 25.0, 45.0  # R 10 → 25(2026-12-20 ユーザー指示「1番管の水平位置を+Y側に4mm程度…への字管の円弧Rを大きくする。Rは切りよく」: 出口の y は R に 1 − cos45° = 0.2929 を掛けた分だけ上がる。R 24 で +4.10、25 で +4.39)。第 4 の 1 階左上のまっすぐな管の先の「への字」の管: 両端の直線、円弧の半径(芯線)、曲げ角(2026-12-20)


def he_tube_path():
    """への字の管の芯線の点: (始点, 直線の終わり, 円弧の終わり, 終点) と終点での向き(ワールド)。
    始点は第 4 の 1 階左上のまっすぐな管の出口。135° から反時計回りに 45° 曲がって −X(180°)を向く(1番管の +X 向きの直線へ向ける)。"""
    p0, d0 = v4_f1_135_exit()
    a0, a1 = math.radians(135.0), math.radians(135.0 + HE_TURN)
    p1 = (p0[0] + HE_STRAIGHT * math.cos(a0), p0[1] + HE_STRAIGHT * math.sin(a0), p0[2])
    cx, cy = p1[0] - HE_R * math.sin(a0), p1[1] + HE_R * math.cos(a0)  # 左(反時計回り)の中心
    p2 = (cx + HE_R * math.sin(a1), cy - HE_R * math.cos(a1), p0[2])
    p3 = (p2[0] + HE_STRAIGHT * math.cos(a1), p2[1] + HE_STRAIGHT * math.sin(a1), p0[2])
    return (p0, p1, p2, p3), (math.cos(a1), math.sin(a1), 0.0)


def he_tube():
    """への字の管(外径 12.8 / 内径 12.0): 直線 5、円弧 R 10(45°)、直線 5。ワールドの座標(第 4 を動かした後)。"""
    from build123d import Circle, JernArc, Line, Plane, Vector, Wire, sweep

    from knuckle import ID, OD

    (p0, p1, p2, p3), _ = he_tube_path()
    a0 = math.radians(135.0)
    arc = JernArc(start=Vector(*p1), tangent=Vector(math.cos(a0), math.sin(a0), 0), radius=HE_R, arc_size=HE_TURN)
    path = Wire([Line(Vector(*p0), Vector(*p1)), arc, Line(arc @ 1, Vector(*p3))])
    ring = Plane(origin=p0, z_dir=(math.cos(a0), math.sin(a0), 0)) * (Circle(OD / 2) - Circle(ID / 2))
    return sweep(ring, path)


def v4_move():
    """model202611 の第 4 の位置から model_horner の位置へ動かす変換。"""
    from build123d import Pos

    return Pos(V4_X - V4_X_202611, V4_Y, V4_DZ)


# 第 4 の孔(model202611 の第 4 の座標でのワールドの角度。valve_row.VALVE4_HOLES_WORLD と同じ書き方)。
#   2 階(202611 の Z 34、ここでは Z 51): 右上 45° をやめて左上 135° に(2026-12-20 ユーザー指示)
#   1 階(202611 の Z 17、ここでは Z 34): 右下 315° をやめて右上 45° に(2026-12-20 ユーザー指示)
V4_HOLES_WORLD = {"F1": [45.0, 135.0, 225.0], "F2": [135.0, 225.0, 315.0]}

# 2 階左上(135°)の枝管: 1 本目(軸から S_START 〜 角 c_d1())、そこから右(時計回り)へ C 字に曲がって +X を向く円弧、その先に直線
C_ARC_R = 10.0  # 円弧の半径(芯線)。9 → 10(2026-12-20 ユーザー指示)
C_ARC_TURN = 135.0  # 曲がる角(135° → 0°)
C_TAIL = 5.0  # 円弧の先の直線
C_EXIT_Y = 25.0  # (c_d1 の既定値。今の 1 本目は C_D1 で決める)第 3 の C 字の枝管の出口の端面の中心のワールドの Y(第 3 の軸は y = 0)。1 本目の長さで合わせ、第 4 も同じ形(出口は第 4 の軸から +25)。
# 2026-12-20 ユーザー指示。それまでは第 4 の出口を Y 62 にしていた(1 本目 13.711)。45° 枝管と同じ 14.142 では第 4 で 62.305


def c_d1(exit_y=C_EXIT_Y, r=C_ARC_R, y0=0.0):
    """出口の Y が exit_y になる 1 本目の長さ(軸から角まで)。1 本目は 135° 向き、角から円弧の中心は (+s, +s)·r、出口は中心の +Y 側 r。
    y = y0 + s·d1 + s·r + r(s = √2/2、y0 は植込の軸の Y。第 3 は 0)。"""
    s = math.sqrt(0.5)
    return (exit_y - y0 - r - s * r) / s


def v4_case():
    """第 4 のケース(孔 6 個、model202611 の第 4 の位置)。valve_row.valve4_case と同じ変換(反転して x = 70 に置く)。"""
    from build123d import Pos, Rot

    from valve_case import valve_case
    from valve_row import Z_TOP

    to_local = lambda angs: [(180.0 - a) % 360.0 for a in angs]
    case = valve_case(openings={Z_TOP - 17.0: to_local(V4_HOLES_WORLD["F1"]), Z_TOP - 34.0: to_local(V4_HOLES_WORLD["F2"])})
    return Pos(V4_X_202611, 0, Z_TOP) * Rot(0, 180, 0) * case


V4_F1_225_EXIT_Y = V4_Y - 10.0  # 第 4 の 1 階左下の 45° 枝管(-X 向き)の出口の端面の中心の Y(第 4 の軸から -10)
C_D1 = c_d1(exit_y=V4_F1_225_EXIT_Y)  # 1 本目の長さ: 第 3 の出口の Y を第 4 の 1 階左下の出口の Y(26.941)にそろえる(2026-12-20 ユーザー指示)。
# 第 4 の C 字の枝管も同じ形。それまで: R 9 で第 3 の出口の Y = 25 になる 13.627(R 10 にしてもその長さのままで Y 26.707)


def c_knuckle(d1=None, r=C_ARC_R, turn=C_ARC_TURN, tail=C_TAIL):
    """局所座標(ケースの軸が原点、1 本目が +X)の C 字の枝管: 直線 S_START 〜 d1(既定は C_D1)、右(-Y 側)へ半径 r で turn 度曲がる円弧、直線 tail。
    外径 12.8 / 内径 12.0(knuckle と同じ)。"""
    from build123d import BuildLine, Circle, JernArc, Line, Plane, sweep

    from knuckle import ID, OD, S_START

    d1 = C_D1 if d1 is None else d1
    assert d1 > S_START
    with BuildLine() as bl:
        Line((S_START, 0), (d1, 0))
        a = JernArc(start=(d1, 0), tangent=(1, 0), radius=r, arc_size=-turn)
        e, t = a @ 1, a % 1
        Line(e, e + t * tail)
    pl = Plane(origin=(S_START, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    ring = pl * (Circle(OD / 2) - Circle(ID / 2))
    return sweep(ring, bl.wire())


def v4_c_knuckle():
    """2 階左上(135°)の C 字の枝管(model202611 の第 4 の位置)。"""
    from build123d import Pos, Rot

    return Pos(V4_X_202611, 0, 34.0) * Rot(0, 0, 135.0) * c_knuckle()


J_R = 12.0  # 第 4 の 2 階右下 ↔ 第 1 の 2 階右上の J 字の曲管の半径(芯線)。両方の出口の YZ の間隔 √(16.941² + 17²) = 24 の半分
J_SHORT = 5.0  # J 字の曲管の第 4 側の直線(2026-12-20 ユーザー指示)


def plusx_knuckle_exit(x0, y0, z, upper):
    """+X を向く 45° 枝管(1 本目 45° または 315°)の出口の端面の中心(ワールド)。upper: 右上(45°)なら True、右下(315°)なら False。"""
    from knuckle import D1, L2

    c = D1 * math.sqrt(0.5)
    return (x0 + c + L2, y0 + (c if upper else -c), z)


def j_tube(r=J_R, short=J_SHORT):
    """第 4 の 2 階右下の出口(+X 向き)から直線 short、180° の円弧、-X 向きの直線で第 1 の 2 階右上の出口へ(J 字、2026-12-20)。
    両方の出口はどちらも +X を向き、X 軸を含む平面の中で U を描く。外径 12.8 / 内径 12.0。"""
    from build123d import Circle, Line, Plane, ThreePointArc, Vector, Wire, sweep

    from knuckle import ID, OD

    a = Vector(*plusx_knuckle_exit(V4_X, V4_Y, 34.0 + V4_DZ, upper=False))
    b = Vector(*plusx_knuckle_exit(V1_X, 0.0, 34.0, upper=True))
    pitch = math.hypot(a.Y - b.Y, a.Z - b.Z)
    assert abs(pitch - 2 * r) < 1e-6, pitch
    x1 = a.X + short
    p1, p2 = Vector(x1, a.Y, a.Z), Vector(x1, b.Y, b.Z)
    mid = Vector(x1 + r, (a.Y + b.Y) / 2, (a.Z + b.Z) / 2)
    path = Wire([Line(a, p1), ThreePointArc(p1, mid, p2), Line(p2, b)])
    pl = Plane(origin=a, z_dir=(1, 0, 0))
    return sweep(pl * (Circle(OD / 2) - Circle(ID / 2)), path)


def c_knuckle_exit(x0, y0, z):
    """C 字の枝管(植込の軸 (x0, y0)、1 本目 135°)の出口の端面の中心(ワールド)。+X を向く。"""
    sq = math.sqrt(0.5)
    return (x0 - sq * C_D1 + sq * C_ARC_R + C_TAIL, y0 + sq * C_D1 + sq * C_ARC_R + C_ARC_R, z)


def minusx_knuckle_exit(x0, y0, z):
    """-X を向く 45° 枝管(1 本目 225°)の出口の端面の中心(ワールド)。"""
    from knuckle import D1, L2

    c = D1 * math.sqrt(0.5)
    return (x0 - c - L2, y0 - c, z)


def v3_v4_straight():
    """第 3 の 2 階左上の C 字の出口(+X 向き)から第 4 の 1 階左下の出口(-X 向き)へのまっすぐな管(2026-12-20)。
    2 つの出口は Y・Z が同じ(C_D1 でそろえてある)。外径 12.8 / 内径 12.0。"""
    from build123d import Align, Cylinder, Plane

    from knuckle import ID, OD

    a = c_knuckle_exit(-PITCH, 0.0, 34.0)
    b = minusx_knuckle_exit(V4_X, V4_Y, 17.0 + V4_DZ)
    assert abs(a[1] - b[1]) < 1e-6 and abs(a[2] - b[2]) < 1e-6, (a, b)
    pl = Plane(origin=a, z_dir=(1, 0, 0))
    length = b[0] - a[0]
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    return pl * (Cylinder(OD / 2, length, align=al) - Cylinder(ID / 2, length, align=al))


# レバー支持台(2026-12-20 ユーザー指示「レバー支持台を設置。a103と同じ」): model_a103 の valve_layout と同じく、第 1–2・第 2–3 の
# F の階をつなぐ所(v12_F・v23_F、植込は model202611 と同じ位置)の桂 L8(飾り線は両側、幅の中央を継ぎ目に)に cad/lever_base を付け、
# 桂を掴む部分は桂の形で切る。板の長さは a103 と同じ 33.5(cad/lever_base は 9)。
LEVER_JOINTS = {
    "v12_F": ((17.5, 10.0, 17.0), (1.0, 0.0, 0.0)),
    "v23_F": ((-17.5, 10.0, 17.0), (1.0, 0.0, 0.0)),
}
LEVER_FERRULE_L = 8
LEVER_FERRULE_OVER = 4.0  # 桂が継ぎ目から上流の側にかぶる長さ(a103 の VALVE_FERRULE_OVER)
LEVER_BASE_BAR_L = 33.5


def lever_bases() -> dict:
    """{名前: 形}: 桂 2 つとレバー支持台 2 つ。"""
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_base/ocp"))
    import ferrule as FE
    import lever_base as LB

    f = FE.ferrule(LEVER_FERRULE_L, beads=[FE.BEAD_OFFSET_BOTH, LEVER_FERRULE_L - FE.BEAD_OFFSET_BOTH])
    LB.BAR_L = LEVER_BASE_BAR_L
    out = {}
    for k, (p, t) in LEVER_JOINTS.items():
        o = tuple(p[i] - LEVER_FERRULE_OVER * t[i] for i in range(3))
        out[f"ferrule_{k}"] = Location(Plane(origin=Vector(*o), z_dir=Vector(*t))) * f
        b = LB.placed(p) - out[f"ferrule_{k}"]
        out[f"lever_base_{k}"] = b.solids()[0] if len(b.solids()) == 1 else b
    return out


def lever_holder_location():
    """第 1〜3 のレバーホルダの Location(a103 の levers123_holder_location と同じ: レバー支持台の孔の中心、板の −Z の面の上)。"""
    sys.path.insert(0, str(ROOT / "cad/lever_base/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever_base as LB
    import lever_holder as LH

    LB.BAR_L = LEVER_BASE_BAR_L
    holes = sorted((LB.placed_hole(p) for p, _ in LEVER_JOINTS.values()), key=lambda h: h[0][0])
    seat = [c - LB.BAR_T / 2 * a for c, a in holes]
    return LH.placed_location(seat[0], seat[1], -holes[0][1])


def build():
    """(形のリスト, 名前のリスト)。"""
    from all_slides import V4_NAMES, valve4_knuckles
    from valve_row import VALVE4_X, build_row_cached

    import bore_cut
    import valve4_knuckle as V
    from build123d import Plane, Pos, Rot

    from knuckle import knuckle

    assert VALVE4_X == V4_X_202611
    T = v4_move()
    parts, names = [], []
    for v, (case, ks, nms) in build_row_cached().items():
        if v == "valve4":
            case, ks = v4_case(), []
        if v == "valve3":  # 2 階左上(135°、Z 34)の 45° 枝管を、第 4 と同じ C 字の枝管に替える(2026-12-20 ユーザー指示)
            ks, nms = list(ks), list(nms)
            i = nms.index("valve3_knuckle_L1_45")
            ks[i] = bore_cut.cut([Pos(-PITCH, 0, 34.0) * Rot(0, 0, 135.0) * c_knuckle()], -PITCH)[0]
            nms[i] = "valve3_knuckle_F2_135_c_plusx"
        if v == "valve1":  # 2 階右上(45°、Z 34)のまっすぐな管を、+X を向く 45° 枝管に替える(2026-12-20 ユーザー指示)
            ks, nms = list(ks), list(nms)
            i = nms.index("valve1_tube_F2_45")
            ks[i] = bore_cut.cut([Pos(PITCH, 0, 34.0) * Rot(0, 0, 45.0) * knuckle(45.0).mirror(Plane.XZ)], PITCH)[0]
            nms[i] = "valve1_knuckle_F2_45_45deg_plusx"
        parts += [T * case] if v == "valve4" else [case]
        parts += list(ks)
        names += [f"{v}_case"] + list(nms)
    ks4, nms4 = list(valve4_knuckles()), list(V4_NAMES)
    # 2 階右下(315°)は +X を向く 45° 枝管にする(2026-12-20 ユーザー指示。202611 はねじった枝管 mirrored_twisted_knuckle_2f)
    i = nms4.index("valve4_knuckle_F2_315_twisted_mirror")
    ks4[i] = bore_cut.cut([V.knuckle_2f_right()], V4_X_202611)[0]
    nms4[i] = "valve4_knuckle_F2_315_45deg_plusx"
    # 1 階左下(225°)は -X を向く 45° 枝管にする(2026-12-20 ユーザー指示。202611 はねじった枝管 twisted_knuckle)。
    # 1 本目 225°、時計回りに 45° 折れて 2 本目が 180°。knuckle() は反時計回りに折れるので局所 XZ 平面で鏡映する(valve_assy.place_knuckle と同じ)
    i = nms4.index("valve4_knuckle_F1_225_twisted")
    ks4[i] = bore_cut.cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 225.0) * knuckle(45.0).mirror(Plane.XZ)], V4_X_202611)[0]
    nms4[i] = "valve4_knuckle_F1_225_45deg_minusx"
    # 1 階左上(135°、1番管につながる)は 45° 斜め(135° 向き)のまっすぐな管にする。出口の端面は第 4 の中心から 17.5(2026-12-20 ユーザー指示。
    # 202611 は −X を向く 45° 枝管 connect_knuckle)
    from knuckle import S_START, straight_tube

    i = nms4.index("valve4_knuckle_F1_135_45deg")
    ks4[i] = bore_cut.cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 135.0) * straight_tube(S_START, V4_F1_135_TUBE_END)], V4_X_202611)[0]
    nms4[i] = "valve4_tube_F1_135"
    # 1 階右下(315°)の孔はやめ、右上(45°)の +X を向く 45° 枝管にする(2026-12-20 ユーザー指示)。1 本目 45°、時計回りに 45° 折れて 0°
    i = nms4.index("valve4_knuckle_F1_315_45deg_plusx")
    ks4[i] = bore_cut.cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 45.0) * knuckle(45.0).mirror(Plane.XZ)], V4_X_202611)[0]
    nms4[i] = "valve4_knuckle_F1_45_45deg_plusx"
    # 2 階右上(45°)の孔はやめ、左上(135°)の C 字の枝管にする(2026-12-20 ユーザー指示)
    i = nms4.index("valve4_knuckle_F2_45_twisted")
    ks4[i] = bore_cut.cut([v4_c_knuckle()], V4_X_202611)[0]
    nms4[i] = "valve4_knuckle_F2_135_c_plusx"
    parts += [T * k for k in ks4]
    names += nms4
    parts += [j_tube(), v3_v4_straight(), he_tube()]
    names += ["j_tube_v4f2_v1f2", "straight_v3c_v4f1", "he_tube_v4f1_135"]
    for n, sh in lever_bases().items():
        parts.append(sh)
        names.append(n)
    return parts, names


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts, names = build()
    show(*parts, names=names, reset_camera=Camera.KEEP)
    print(f"第 4: x = {V4_X:.3f}, y = {V4_Y:.3f}, 階 Z = {17 + V4_DZ:.0f} / {34 + V4_DZ:.0f}")


if __name__ == "__main__":
    main()
