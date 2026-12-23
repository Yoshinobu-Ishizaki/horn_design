"""model_horner の植込の並び(2026-12-20、仮)。

第 1〜3: model202611 と同じ植込のユニット(cad/valves/ocp/valve_row.py)をそのまま置く。
  ワールドの座標は model202611 と同じ: 第 3 / 第 2 / 第 1 が x = -35 / 0 / +35、軸は Z、ケースの開口(蓋)の側が Z = 0 の面、
  枝管の階は F 管が Z 17・B♭ 管が Z 34。抜差は -Y 側へ伸びる。
第 4: 形は model202611 と同じ(ケースと枝管 6 本。cad/valves/ocp/valve_row.py・all_slides.valve4_knuckles)。
  ケースは反転せずに置く(ネック・フランジ = レバー側が −Z、蓋の側が +Z。2026-12-22。枝管の位置と向きはそのままで、孔の階と角度をケースの座標で付け替え、
  枝管の内端は反転しないケースの内径で切り直す。v4_case・v4_bore_cut)。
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


V4_CASE_DZ = 4.0  # 反転しないケースの座標の z → model202611 の第 4 の座標の Z(ケースの下の段 z 13 → 1 階 Z 17、上の段 z 30 → 2 階 Z 34)


def v4_case():
    """第 4 のケース(孔 6 個、model202611 の第 4 の位置)。
    2026-12-22 ユーザー指示「第 4 植込の Z 方向を反転。植込組立から見た枝管の位置や向きは変えない。バルブケースのみ」:
    第 1〜3(と 202611 の第 4)はケースを反転して置く(ネック・フランジ = レバー側が +Z)が、第 4 は反転せずに置く(レバー側が −Z、
    蓋の側が +Z)。Z まわりに 180° 回して、ストッパーの取付けの穴は前と同じ 135°・225° に置く(ワールドの角度 φ はケースの角度 φ − 180°)。
    階はケースの z 13 / 30 が 1 階(Z 17)/ 2 階(Z 34)。ケースは Z −7(ネックの先)〜 51(上端)、horner では +17 で Z 10 〜 68。
    (それまでは valve_row.valve4_case と同じ変換: 反転して x = 70 に置き、1 階がケースの z 30、2 階が z 13)"""
    from build123d import Pos, Rot

    from valve_case import valve_case

    to_local = lambda angs: [(a - 180.0) % 360.0 for a in angs]
    case = valve_case(openings={17.0 - V4_CASE_DZ: to_local(V4_HOLES_WORLD["F1"]), 34.0 - V4_CASE_DZ: to_local(V4_HOLES_WORLD["F2"])})
    return Pos(V4_X_202611, 0, V4_CASE_DZ) * Rot(0, 0, 180) * case


def v4_flip():
    """反転したケース(valve_row の第 4 の置き方)→ 反転しないケース(v4_case)の、model202611 の第 4 の座標での剛体の変換(2026-12-22)。
    (x, y, z) → (x, −y, 47 + V4_CASE_DZ − z): 第 4 の軸(y = 0)を通り Z (47 + V4_CASE_DZ) / 2 = 25.5 の X 軸まわりの 180°。
    ローター・蓋・回転子などケースに付く部品をこれで動かすと、ケースと同じ関係のまま反対の側に付く。"""
    from build123d import Pos, Rot

    zc = (47.0 + V4_CASE_DZ) / 2
    return Pos(0, 0, zc) * Rot(180, 0, 0) * Pos(0, 0, -zc)


def v4_bore_cut(shapes):
    """第 4 の枝管(model202611 の第 4 の座標)から、反転しないケース(v4_case)の内径の内側を引く。
    bore_cut.bore_cone は反転したケースの向き(+Z へ細くなる)なので、ここでは +Z へ太くなる円錐台(両端は bore_cut.MARGIN 延ばす)。"""
    from build123d import Align, Cone, Pos

    import bore_cut
    import valve_case as VC

    m, tan = bore_cut.MARGIN, math.tan(math.radians(VC.TAPER_DEG))
    z0, z1 = VC.Z_BORE_END + V4_CASE_DZ, VC.Z_TOP + V4_CASE_DZ  # 3.5, 51
    r0, r1 = VC.R_BORE_END - m * tan, VC.R_TOP_IN + m * tan
    cone = Pos(V4_X_202611, 0, z0 - m) * Cone(r0, r1, z1 - z0 + 2 * m, align=(Align.CENTER, Align.CENTER, Align.MIN))
    out = []
    for k in shapes:
        c = k - cone
        out.append(c.solids()[0] if len(c.solids()) == 1 else c)
    return out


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
J_SHORT = 13.7  # J 字の曲管の第 4 側の直線(2026-12-20 ユーザー指示)。15 → 13.7(同日ユーザー指示「F 管 4 と干渉したので短く。近接距離 0.2 程度」: distance_to 13.7: 0.188、13.6: 0.266、15: 約 −0.81)。5 → 15(同日ユーザー指示「V1 から出ているピッチ 24 の J 字管の直線部を 10mm ずつ長くして U 部分を +X 側に移動することで全長を稼ぐ」。第 1 側の直線も同じだけ伸びる)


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


# F 管の迂回路(2026-12-20 ユーザー指示「植込周りレベルにします。F 管の迂回路を設計。まず、F 抜差 2 中管 2 の芯と同じ Y で z は 34 + 15 の位置
# x = −10 の位置に L8 桂を配置」): 桂の軸は X(F 抜差 2 の中管と平行)、x = −10 は桂の長さの中央、y は slides.f2_axes の中管 2 の芯
F_DETOUR_FERRULE_L = 8
F_DETOUR_FERRULE_X, F_DETOUR_FERRULE_Z = -10.0, 34.0 + 15.0
# 桂と同じ軸で、左右に F 管 1・2 の直線部(2026-12-20 ユーザー指示「軸をそろえて左右に F 管 1,2 のそれぞれのストレート部を作ります。−X 側は −52.5 まで、
# + 側は 45 まで」): 外径 12.8・内径 12.0(tubes.OD・ID)。どちらも桂の中央(x −10)まで差し込む
# 呼び名の入れ替え(2026-12-21 ユーザー指示「V3 の 1 階左上から出る C 字型のほうを F 管 2 と呼び、F 抜差 2 中管 2 につながる S 字に曲げたのを F 管 1 と呼ぶべきだった」):
# 第 3 からの C 字 + 桂の左の直線 = F 管 2(f_tube_2_*、F2_V3_STRAIGHT・F2_CURVE)、桂の右の直線 + S 字 + 中管 2 の手前の直線 = F 管 1(f_tube_1_*、F1_SLIDE_*・F1_S_CTRL7)。
# 下の説明の「F 管 1」「F 管 2」は入れ替える前の呼び名(指示の引用のまま)
F_DETOUR_STRAIGHT_X = (-52.5, 44.5)  # F 管 1(−X 側)の左端、F 管 2(+X 側)の右端。45 → 44.5(2026-12-20 ユーザー指示「Bb 第 1 外管の右側との距離が 1.5 程度に
# なるように左側の直線長さを短くする」: S 字の下りと Bb1_outer_tube_R(外面 R 6.8)の距離 1.65 → 1.49、scratch f2_gap.py)
# F 管 1 の曲がり(2026-12-20 ユーザー指示「F 管 1、V3 の 1 階の左斜め上の出口に 5mm の直線をもうけ、そこから x = −52.5 の位置まで C 字型で Z を上げながら
# G2 連続曲線。R25 相当ぐらいで」): 第 3 の 1 階左上(135°、z 17)のまっすぐな管の出口(中心から 17.5)から 135° へ直線 F1_V3_STRAIGHT、その先から
# 直線部の左端(+X 向き)まで 7 次ベジェ(両端 G2: 両端の 2 点ずつは直線の延長、間隔 a・b)、中の 2 点は自由。K2 最小・最小の曲げ半径 25 以上
# (scratch f1_curve.py): K2 3.944、最小 R 24.98、芯線 115.44、x −91.4〜−50.9、z 17 → 49(終わりの手前で 0.03 上に出て戻る)
F2_V3_STRAIGHT = 5.0
# F 管 2 の F 抜差 2 側の直線(2026-12-20 ユーザー指示「F 管 2、F 管抜差 2 中管 2 の先端と 1mm 隙間を設けて −X 方向に 10mm の直管」): 中管 2 と同じ軸(X)
F1_SLIDE_GAP, F1_SLIDE_STRAIGHT = 1.0, 5.0  # 直管 10 → 5(2026-12-20 ユーザー指示「右側の直線長さを 5mm に」)
# 間の S 字(2026-12-20 ユーザー指示「軸同士の中間を S 字状に G2 連続で結ぶ。Y に直交する面内のカーブにする」): F 管 2 の直線部の +X 端から
# F 抜差 2 側の直管の −X 端まで(どちらも +X 向き、y は同じ)の 5 次ベジェ、両端 G2(両端の 2 点ずつは直線の延長、間隔 F2_S_A、左右対称)。
# F2_S_A はベジェの K2 最小(scratch f2_s.py): 直線の右端 45 のとき 3.3584(K2 1.333、最小 R 9.76)、44.5 で 3.4206(K2 1.306、最小 R 10.16、芯線 24.88)、
# 右の直管を 5 にして(S 字の終わり x 67.5 → 72.5)4.0526(K2 1.086、最小 R 14.57、芯線 29.56)。
# 2026-12-20 ユーザー指示「中間部、K2 を最小化。X 範囲は変更しない」: 7 次ベジェ(両端 G2: 両端の 2 点ずつは直線の延長、間隔 a・b、中の 2 点 P3・P4 は
# y 一定の面内で自由)、x は 44.5〜72.5 の中で単調(scratch f2_s7.py): K2 1.041、最小 R 13.73、芯線 29.55(左右対称の解 a = b)
F1_S_CTRL7 = (1.0637, 1.0637, (61.2278, 48.6627), (55.7722, 40.7803))  # (a, b, P3 (x, z), P4 (x, z))
F2_CURVE = (19.2935, 38.1393, (-95.3173, 22.3349, 28.4696), (-108.6561, 44.1359, 22.8181))  # (a, b, P3, P4)。2026-12-21: C 字 146.724(F 管の全長を Dahlia に合わせる)、XY 投影が円弧に見えるように(中 70% の円からのずれ RMS 0.037、R 26.2。前は 1.207)。K2 4.173、最小 R 27.59、1番管との距離 5.96。前は (10.7489, 17.6113, (-115.8971, 69.0395, 15.906), (-144.8599, -14.2308, 57.0259))


def v3_f1_135_exit():
    """第 3 の 1 階左上(135°、z 17)のまっすぐな管の出口の端面の中心と外向きの軸(第 3 の中心から 17.5)。"""
    a = math.radians(135.0)
    return (-PITCH + 17.5 * math.cos(a), 17.5 * math.sin(a), 17.0), (math.cos(a), math.sin(a), 0.0)


def f_tube_2_curve(y_end) -> dict:
    """{名前: 形}: F 管 2 の、第 3 の出口からの直線と C 字の曲がり(直線部の左端 (F_DETOUR_STRAIGHT_X[0], y_end, F_DETOUR_FERRULE_Z) まで)。"""
    import numpy as np
    from build123d import Bezier, Line

    import tubes as TB

    p, d = (np.array(v) for v in v3_f1_135_exit())
    s0 = p + F2_V3_STRAIGHT * d
    e, de = np.array([F_DETOUR_STRAIGHT_X[0], y_end, F_DETOUR_FERRULE_Z]), np.array([1.0, 0.0, 0.0])
    a, b, p3, p4 = F2_CURVE
    T = lambda v: tuple(float(x) for x in v)  # noqa: E731
    Q = [s0, s0 + a * d, s0 + 2 * a * d, np.array(p3), np.array(p4), e - 2 * b * de, e - b * de, e]
    return {"f_tube_2_v3_straight": TB._sweep_tube(Line(T(p), T(s0))), "f_tube_2_curve": TB._sweep_tube(Bezier(*[T(q) for q in Q]))}


def f_detour_parts() -> dict:
    """{名前: 形}: F 管の迂回路の部品(今は桂 1 つ)。"""
    from build123d import Location, Plane

    import slides as SL

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    import ferrule as FE

    from build123d import Align, Cylinder

    import tubes as TB

    y = float(SL.f2_axes()[1][0][1])
    L = F_DETOUR_FERRULE_L
    f = FE.ferrule(L)
    o = (F_DETOUR_FERRULE_X - L / 2, y, F_DETOUR_FERRULE_Z)
    out = {"f_detour_ferrule_1": Location(Plane(origin=o, z_dir=(1.0, 0.0, 0.0))) * f}

    def straight(x0, x1):
        a = (Align.CENTER, Align.CENTER, Align.MIN)
        t = Cylinder(TB.OD / 2, x1 - x0, align=a) - Cylinder(TB.ID / 2, x1 - x0, align=a)
        return Location(Plane(origin=(x0, y, F_DETOUR_FERRULE_Z), z_dir=(1.0, 0.0, 0.0))) * t

    xl, xr = F_DETOUR_STRAIGHT_X
    out.update(f_tube_2_curve(y))
    out["f_tube_2_straight"] = straight(xl, F_DETOUR_FERRULE_X)
    out["f_tube_1_straight"] = straight(F_DETOUR_FERRULE_X, xr)
    p2, _ = SL.f2_axes()[1]  # F 抜差 2 の中管 2 の開いた端(−X の端)の中心
    x1 = float(p2[0]) - F1_SLIDE_GAP
    a = (Align.CENTER, Align.CENTER, Align.MIN)
    t = Cylinder(TB.OD / 2, F1_SLIDE_STRAIGHT, align=a) - Cylinder(TB.ID / 2, F1_SLIDE_STRAIGHT, align=a)
    out["f_tube_1_slide_straight"] = Location(Plane(origin=(x1 - F1_SLIDE_STRAIGHT, float(p2[1]), float(p2[2])), z_dir=(1.0, 0.0, 0.0))) * t
    from build123d import Bezier

    pa, pb = (xr, y, F_DETOUR_FERRULE_Z), (x1 - F1_SLIDE_STRAIGHT, float(p2[1]), float(p2[2]))
    assert abs(pa[1] - pb[1]) < 1e-9, "S 字の両端の y が違う"
    a_, b_, (p3x, p3z), (p4x, p4z) = F1_S_CTRL7
    Q = [pa, (pa[0] + a_, pa[1], pa[2]), (pa[0] + 2 * a_, pa[1], pa[2]), (p3x, pa[1], p3z), (p4x, pa[1], p4z),
         (pb[0] - 2 * b_, pb[1], pb[2]), (pb[0] - b_, pb[1], pb[2]), pb]
    out["f_tube_1_s"] = TB._sweep_tube(Bezier(*Q))
    return out


# 第 1〜3 の F・B♭ 抜差の外管(2026-12-20 ユーザー指示「F,Bb の第 1-3 抜差外管を配置」): model202611 共通の cad/valves の各抜差(build() の部品のうち
# outer_tube で始まるもの)。第 1〜3 植込の並び・座標は model202611 と同じ(model_a103 の _b_valve_slide_outers と同じ。a103 は B♭ 第 3 だけ別に作る)
VALVE_SLIDE_MODULES = {"Bb1": "valve1_bb1_slide", "Bb2": "valve2_bb2_slide", "Bb3": "valve3_bb3_slide",
                       "F1": "valve1_f1_slide", "F2": "valve2_f2_slide", "F3": "valve3_f3_slide"}


def _valve_slide_outers() -> dict:
    import importlib

    out = {}
    for tag, mod in VALVE_SLIDE_MODULES.items():
        parts = importlib.import_module(mod).build()[0]
        out.update({f"{tag}_{k}": v for k, v in parts.items() if k.startswith("outer_tube")})
    return out


def valve_slide_outers() -> dict:
    """{名前: 形}: 第 1〜3 の F・B♭ 抜差の外管(shape_cache)。"""
    from shape_cache import cached

    return cached("horner_valve_slide_outers", [VALVE_SLIDE_MODULES], __file__, _valve_slide_outers)


BB3_INNER_SHORT = 10.0  # 第 3 の B♭ 抜差の中管を短くする量。その長さのムダ管を外管の奥に入れ、差し込んだ姿(抜き量 0)で置く(model_a103 の _b_v3_bb_slide、model202611 と同じ)


def _valve_slide_inners() -> dict:
    import importlib

    import bb_slide as S
    import valve3_bb3_slide as V3
    from build123d import Pos, Rot
    from inner_tube import inner_tube
    from valve_row import VALVES

    out = {}
    for tag, mod in VALVE_SLIDE_MODULES.items():
        if tag == "Bb3":
            bow, _, j = S.trimmed_bow("b3bow", True)
            x = VALVES[V3.VALVE]
            parts, info = S.parts6(x, bow, j, V3.L_TUBE, 0.0)
            for nm, dx in (("L", -S.PITCH / 2), ("R", S.PITCH / 2)):
                parts[f"inner_tube_{nm}"] = Pos(x + dx, info["y_b"], S.Z_B) * Rot(-90, 0, 0) * inner_tube(V3.L_TUBE - BB3_INNER_SHORT)
                parts[f"dummy_tube_{nm}"] = Pos(x + dx, S.Y_STUB - BB3_INNER_SHORT, S.Z_B) * Rot(-90, 0, 0) * inner_tube(BB3_INNER_SHORT)
        else:
            parts = importlib.import_module(mod).build()[0]
        out.update({f"{tag}_{k}": v for k, v in parts.items() if not k.startswith("outer_tube")})
    return out


def valve_slide_inners() -> dict:
    """{名前: 形}: 第 1〜3 の F・B♭ 抜差の、外管のほかの部品(頭管・中管・桂・F 第 2 の止め・B♭ 第 3 のムダ管)。2026-12-23 ユーザー指示「F,Bb1-3には抜差をセット」。
    model202611・a103 と共通の cad/valves のまま、抜き量も同じ(B♭ 第 3 は差し込んだ姿)。外管は支柱が使うので valve_slide_outers に分けたまま。"""
    from shape_cache import cached

    return cached("horner_valve_slide_inners", [VALVE_SLIDE_MODULES], __file__, _valve_slide_inners)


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


# 植込組立の桂(2026-12-21 ユーザー指示「植込周りレベルでの桂も付けて」「V3 の C 字枝管とその先の直管、V4 の C 字枝管とその先の F 管 4 との接続部の桂も」):
# L8、飾り線は両側、幅の中央を継ぎ目に(model202611 の valve12_ferrules・a103 と同じ)。継ぎ目は、植込の枝管と管の端の円(外径 12.8)の中心が一致する所
# (scratch joints.py で求めた。第 1・2、第 2・3 の F の階はレバー支持台の桂 LEVER_JOINTS、F 管 1・2 の継ぎ目は f_detour_ferrule_1 があるので除く)。名前 → (点, 管軸)
VALVE_FERRULE_L = 8
VALVE_FERRULE_JOINTS = {
    "v23_B": ((-17.5, 10.0, 34.0), (1.0, 0.0, 0.0)),
    "v12_B": ((17.5, 10.0, 34.0), (1.0, 0.0, 0.0)),
    "v1_j_tube": ((52.5, 10.0, 34.0), (1.0, 0.0, 0.0)),
    "v1_f_tube_3": ((52.5, 10.0, 17.0), (1.0, 0.0, 0.0)),
    "v3c_straight": ((-32.798939, 26.941074, 34.0), (1.0, 0.0, 0.0)),
    "v3_f_tube_2": ((-47.374369, 12.374369, 17.0), (-0.707107, 0.707107, 0.0)),
    "v4_straight": ((52.5, 26.941074, 34.0), (1.0, 0.0, 0.0)),
    "v4c_f_tube_4": ((72.201061, 63.882149, 51.0), (1.0, 0.0, 0.0)),
    "v4_he_tube": ((57.625631, 49.315443, 34.0), (-0.707107, 0.707107, 0.0)),
    "v4_main_aux": ((58.621142, 19.356014, 55.211064), (0.0, -0.827494, 0.561475)),
    "v4_j_tube": ((87.5, 26.941074, 51.0), (1.0, 0.0, 0.0)),
}


def valve_ferrules() -> dict:
    """{名前: 形}: 植込組立の桂(VALVE_FERRULE_JOINTS)。v4_straight は −X 側へ伸ばして、端を第 4 レバーホルダの −X 側の面(幅 8)にそろえる
    (2026-12-23 ユーザー指示「ferrule-v4-straight は長さを伸ばしてその −X 側の端をホルダ 4 の −X 側に揃える」。ホルダはこの桂を掴む。飾り線は両端から 2)。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import ferrule as FE
    import fittings as FT
    import lever4_holder as L4H

    f = FE.ferrule(VALVE_FERRULE_L)
    out = {}
    for k, (p, t) in VALVE_FERRULE_JOINTS.items():
        t = np.array(t) / np.linalg.norm(t)
        o = np.array(p) - VALVE_FERRULE_L / 2 * t
        g = f
        if k == "v4_straight":  # 管軸は +X
            x1 = o[0] + VALVE_FERRULE_L
            o[0] = FT.LEVER4_HOLDER_X - L4H.DEPTH / 2
            n = float(x1 - o[0])
            g = FE.ferrule(n, beads=[FE.BEAD_OFFSET_BOTH, n - FE.BEAD_OFFSET_BOTH])
        out[f"ferrule_{k}"] = Location(Plane(origin=Vector(*o), z_dir=Vector(*t))) * g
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
    ks4[i] = v4_bore_cut([V.knuckle_2f_right()])[0]
    nms4[i] = "valve4_knuckle_F2_315_45deg_plusx"
    # 1 階左下(225°)は -X を向く 45° 枝管にする(2026-12-20 ユーザー指示。202611 はねじった枝管 twisted_knuckle)。
    # 1 本目 225°、時計回りに 45° 折れて 2 本目が 180°。knuckle() は反時計回りに折れるので局所 XZ 平面で鏡映する(valve_assy.place_knuckle と同じ)
    i = nms4.index("valve4_knuckle_F1_225_twisted")
    ks4[i] = v4_bore_cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 225.0) * knuckle(45.0).mirror(Plane.XZ)])[0]
    nms4[i] = "valve4_knuckle_F1_225_45deg_minusx"
    # 1 階左上(135°、1番管につながる)は 45° 斜め(135° 向き)のまっすぐな管にする。出口の端面は第 4 の中心から 17.5(2026-12-20 ユーザー指示。
    # 202611 は −X を向く 45° 枝管 connect_knuckle)
    from knuckle import S_START, straight_tube

    i = nms4.index("valve4_knuckle_F1_135_45deg")
    ks4[i] = v4_bore_cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 135.0) * straight_tube(S_START, V4_F1_135_TUBE_END)])[0]
    nms4[i] = "valve4_tube_F1_135"
    # 1 階右下(315°)の孔はやめ、右上(45°)の +X を向く 45° 枝管にする(2026-12-20 ユーザー指示)。1 本目 45°、時計回りに 45° 折れて 0°
    i = nms4.index("valve4_knuckle_F1_315_45deg_plusx")
    ks4[i] = v4_bore_cut([Pos(V4_X_202611, 0, 17.0) * Rot(0, 0, 45.0) * knuckle(45.0).mirror(Plane.XZ)])[0]
    nms4[i] = "valve4_knuckle_F1_45_45deg_plusx"
    # 2 階右上(45°)の孔はやめ、左上(135°)の C 字の枝管にする(2026-12-20 ユーザー指示)
    i = nms4.index("valve4_knuckle_F2_45_twisted")
    ks4[i] = v4_bore_cut([v4_c_knuckle()])[0]
    nms4[i] = "valve4_knuckle_F2_135_c_plusx"
    # 2 階左下(225°)は 202611 の枝管のまま(反転したケースの内径で切ってある)。反転しないケースの内径で切り直す(2026-12-22)
    i = nms4.index("valve4_knuckle_F2_225_twisted")
    ks4[i] = v4_bore_cut([ks4[i]])[0]
    parts += [T * k for k in ks4]
    names += nms4
    parts += [j_tube(), v3_v4_straight(), he_tube()]
    names += ["j_tube_v4f2_v1f2", "straight_v3c_v4f1", "he_tube_v4f1_135"]
    for n, sh in f_detour_parts().items():
        parts.append(sh)
        names.append(n)
    for n, sh in (valve_slide_outers() | valve_slide_inners()).items():
        parts.append(sh)
        names.append(n)
    for n, sh in lever_bases().items():
        parts.append(sh)
        names.append(n)
    for n, sh in valve_ferrules().items():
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
