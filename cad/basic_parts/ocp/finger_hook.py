"""指掛け(finger hook)。共通の部品。

芯線: C 型で +X 側(右)に開いた形(XY 平面)。半径 PATH_R(中心は原点)の -X 側の半円
(90° から 270° まで。端は (0, ±PATH_R, 0))と、その両端から +X 向きに接して伸びる直線
(+Y 側は長さ STRAIGHT_TOP、-Y 側は長さ STRAIGHT_BOTTOM)。

面: 半径 ARC_R・弧長 ARC_L の円弧を、円の中心が芯線を通るようにスイープした面(厚さなし)。
円弧は XY 平面に対して対称で、弧の中央は曲がりの内側(C の中心の側)。途中でねじらない。
+Y 側の直線を +X 側から見ると、上(+Y)に開いた弧。弧の中央が描く線は半径 PATH_R - ARC_R = 10 の C。
直線は円筒(半径 ARC_R)の面、半円は Z 軸まわりの回転(トーラスの面)で、3 枚を縫い合わせる。
両端(直線の先): 円弧に沿わせる前(展開した平らな形、幅 = 弧長 10)で半径 END_R の円弧になるように
R 状に切る(幅 10 = 2·END_R なので先端は半円)。先端の頂は直線の長さの位置(x = 5・13)のまま。
直線の面は円筒の (角度, 軸方向) で切り取る: 展開した半円は、円筒の媒介変数では楕円の pcurve。

ソリッド: 面を内側(芯線の側 = 断面の円の中心の側)へ THICK オフセットして厚さを付ける。
断面は半径 ARC_R - THICK 〜 ARC_R の円環の一部(角度は同じ)。

棒: φROD_D・長さ ROD_L の丸棒、+X 向き。-Y 側の直線(長さ 13)の内面(半径 ARC_R - THICK = 6 の円筒)に
内側から接する: 棒の軸は円筒の軸 (y = -PATH_R, z = 0) から C の内側(+Y)へ 6 - ROD_D/2 = 4.25
(y = -12.75, z = 0)。接する線は y = -11(弧の中央)。棒の先 ROD_IN が直線の部分に入る:
x = STRAIGHT_BOTTOM - ROD_IN 〜 その先 ROD_L(先端の頂 x = 13 まで接する)。
右(+X)の端は半球のドーム(半径 ROD_D/2)。全長 ROD_L は変えない(円柱 ROD_L - ROD_D/2 + 半球)。
左(-X)の端は斜めに切る: 軸に対して ROD_CUT_DEG の平面で、下側(-Y、指掛けと接する側の反対)を除く。
左端の面(x = STRAIGHT_BOTTOM - ROD_IN = 1)で残る厚さ(Y 方向)は ROD_TIP。接する線(y = -11)の側が残る。

回転用の球: φBALL_D、中央に X 方向の φBALL_HOLE の孔(棒が通る)。球の両側を X に垂直な平面で切り、
平らな面の間の距離(X 方向)を BALL_WIDTH にする(切る位置 ±BALL_WIDTH/2)。
球は棒に嵌める: 中心は棒の軸の上、棒の右端(半球の先)が球の右の平らな面から BALL_PROTRUDE 突き出る位置。

指掛け固定台(設計中): スケッチ = 棒の軸を通る XZ に平行な面(y = 棒の軸)の上の楕円。中心は球の中心、
X 方向の幅 BASE_W、Z 方向の幅 BASE_H(球の中心を通る X・Z の軸にそれぞれ対称)。
固定台: スケッチを -Y へ BASE_OFFSET 動かした面から、-Y へ BASE_T(暫定)押し出す。
台座(設計中): ベルの外面のコピーを含む。ブランクのスケッチ = 台の玉と反対側の面(台の底面、y = 棒の軸 − BASE_OFFSET
− BASE_T)の上の、中心を台に合わせた楕円(X 方向の幅 SEAT_W、Z 方向の長さ SEAT_L)。
球の受け: 固定台から φBALL_D の球(全球、中心は球の中心)を除く(球の面のくぼみ)。
棒の逃げ: さらに X 方向の φBASE_ROD_CUT の円(棒の軸と同軸)で貫通の押し出しカット。

蓋(設計中): スケッチの楕円を +Y へ LID_OFFSET 動かした面を底にして、+Y へ LID_T 押し出す。
球の面と棒の逃げは台と同じ(φBALL_D の全球、X 方向の φBASE_ROD_CUT の貫通カット)。
ドーム: 球の面を外側へオフセットした球の、蓋の上面より上の部分を蓋に足す(足してから逃げを切るので、
ドームは球の面から一定の厚さの殻になる)。オフセットは、ドームの裾(蓋の上面)の直径が楕円の X 幅 BASE_W に
なる値: 半径 √((BASE_W/2)² + 上面の高さ²)(lid_dome_t())。

ボルト孔: Y 方向の貫通孔 2 つ。x = 球の中心、z = ±BOLT_Z(球の中心から、Z 方向に対称)。
台は φBOLT_BASE_D、蓋は φBOLT_LID_D。

    uv run python cad/basic_parts/ocp/finger_hook.py
"""

from __future__ import annotations

import math

PATH_R = 17.0  # 芯線の半円の半径
STRAIGHT_TOP = 5.0  # +Y 側の直線の長さ
STRAIGHT_BOTTOM = 13.0  # -Y 側の直線の長さ
ARC_R = 7.0  # スイープする円弧の半径
ARC_L = 10.0  # スイープする円弧の弧長(XY 平面に対して対称)
END_R = 5.0  # 両端の R(展開した形での半径)
THICK = 1.0  # 板厚(芯線の側へ)
ROD_D = 3.5  # 棒の直径
ROD_L = 46.0  # 棒の長さ
ROD_IN = 12.0  # 棒が -Y 側の直線に入る長さ
ROD_CUT_DEG = 15.0  # 左端の斜めの切り口の角度(軸に対して)
ROD_TIP = 0.5  # 左端の先端の厚さ(Y 方向)
BALL_D = 6.5  # 回転用の球の直径
BALL_HOLE = 3.5  # 球の孔の直径(X 方向)
BALL_WIDTH = 5.0  # 球の X 方向の平らな面の間の距離
BALL_PROTRUDE = 15.0  # 球の右の面から棒の右端(半球の先)までの長さ
BASE_W = 8.0  # 固定台のスケッチの楕円の X 方向の幅
BASE_H = 24.0  # 固定台のスケッチの楕円の Z 方向の幅
BASE_OFFSET = 0.5  # スケッチから押し出しの始まりまで(-Y へ)
BASE_T = 4.0  # 固定台の厚さ(-Y へ、暫定)
SEAT_W = 16.0  # 台座のブランクの楕円の X 方向の幅
SEAT_L = 24.0  # 台座のブランクの楕円の Z 方向の長さ
BASE_ROD_CUT = 5.0  # 固定台の X 方向の押し出しカットの円の直径(棒の軸と同軸)
LID_OFFSET = 0.5  # スケッチから蓋の底まで(+Y へ)
LID_T = 2.5  # 蓋の厚さ(+Y へ)
BOLT_Z = 7.5  # ボルト孔の z(球の中心から ±)
BOLT_BASE_D = 3.0  # 台のボルト孔の直径
BOLT_LID_D = 3.5  # 蓋のボルト孔の直径


def centerline():
    """芯線: +Y 側の直線 → 中心 (0, 0, 0)・半径 PATH_R の -X 側の半円 → -Y 側の直線。+X 側が開く。"""
    from build123d import Edge, Line, Plane, Wire

    r = PATH_R
    top = Line((STRAIGHT_TOP, r), (0, r))
    arc = Edge.make_circle(r, Plane.XY, start_angle=90, end_angle=270)
    bottom = Line((0, -r), (STRAIGHT_BOTTOM, -r))
    return Wire([top, arc, bottom])


def _straight(length: float, side: int):
    """直線の部分の面(円筒の一部、先端は展開で R END_R)。side = +1: +Y 側、-1: -Y 側。
    円筒の軸は +X 向き、(0, side·PATH_R, 0) を通る。u: 角度(0 が曲がりの内側 = 弧の中央)、v: x。"""
    from build123d import Face
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepLib import BRepLib
    from OCP.Geom import Geom_CylindricalSurface
    from OCP.Geom2d import Geom2d_Ellipse, Geom2d_Line, Geom2d_TrimmedCurve
    from OCP.gp import gp_Ax2d, gp_Ax3, gp_Dir, gp_Dir2d, gp_Elips2d, gp_Pnt, gp_Pnt2d

    surf = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, side * PATH_R, 0), gp_Dir(1, 0, 0), gp_Dir(0, -side, 0)), ARC_R)
    a = ARC_L / (2 * ARC_R)  # 幅の半分の角度
    vc = length - END_R  # 先端の R の中心(v)
    if vc < -1e-9:
        raise ValueError(f"直線の長さ {length} が END_R {END_R} より短い")

    def seg(p, q):
        return Geom2d_TrimmedCurve(Geom2d_Line(gp_Pnt2d(*p), gp_Dir2d(q[0] - p[0], q[1] - p[1])), 0.0, math.dist(p, q))

    # 楕円: 主軸 v 方向 END_R、副軸 u 方向 END_R/ARC_R(展開で R END_R の円)。t = -π/2 → u = +a、π/2 → u = -a
    el = Geom2d_Ellipse(gp_Elips2d(gp_Ax2d(gp_Pnt2d(0, vc), gp_Dir2d(0, 1)), END_R, END_R / ARC_R))
    edges = [BRepBuilderAPI_MakeEdge(seg((-a, 0), (a, 0)), surf).Edge()]
    if vc > 1e-9:
        edges.append(BRepBuilderAPI_MakeEdge(seg((a, 0), (a, vc)), surf).Edge())
    edges.append(BRepBuilderAPI_MakeEdge(el, surf, -math.pi / 2, math.pi / 2).Edge())
    if vc > 1e-9:
        edges.append(BRepBuilderAPI_MakeEdge(seg((-a, vc), (-a, 0)), surf).Edge())
    mw = BRepBuilderAPI_MakeWire()
    for e in edges:
        mw.Add(e)
    w = mw.Wire()
    BRepLib.BuildCurves3d_s(w, 1e-8)  # 3 次元の曲線を細かく(半円の部分と縫い合わせる)
    return Face(BRepBuilderAPI_MakeFace(surf, w, True).Face())


def surface():
    """円弧のスイープ面(Shell。直線 2 枚 + 半円 1 枚を縫い合わせる)。"""
    from build123d import Axis, Face, Shell, ThreePointArc
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing

    b = ARC_L / (2 * ARC_R)  # 半角
    # +Y 側の端 (0, PATH_R, 0) の断面(x = 0 の面): 弧の中央は y = PATH_R - ARC_R、両端は z = ±ARC_R·sin b
    yc, ye, ze = PATH_R - ARC_R, PATH_R - ARC_R * math.cos(b), ARC_R * math.sin(b)
    top_arc = ThreePointArc((0, ye, -ze), (0, yc, 0), (0, ye, ze))
    mid = Face.revolve(top_arc, 180, Axis.Z)  # (0, +y) から +Z まわりに -X 側を通って (0, -y) へ
    sew = BRepBuilderAPI_Sewing(1e-6)
    for f in (_straight(STRAIGHT_TOP, 1), mid, _straight(STRAIGHT_BOTTOM, -1)):
        sew.Add(f.wrapped)
    sew.Perform()
    return Shell(sew.SewedShape())


def body():
    """指掛けのソリッド。面を芯線の側へ THICK 厚くする(thicken の向きは -: 面の法線は芯線と反対向き)。"""
    from build123d import Solid

    return Solid.thicken(surface(), -THICK)


def rod():
    """棒(+X 向き)。-Y 側の直線の内面 R(ARC_R - THICK) に内側から接する。"""
    from build123d import Cylinder, Keep, Plane, Pos, Rot, Sphere, split

    r = ROD_D / 2
    yc = -PATH_R + (ARC_R - THICK - r)  # 軸の y
    x0 = STRAIGHT_BOTTOM - ROD_IN
    lc = ROD_L - r  # 円柱の長さ(残りが半球)
    cyl = Pos(x0 + lc / 2, yc, 0) * Rot(Y=90) * Cylinder(r, lc)
    dome = Pos(x0 + lc, yc, 0) * Sphere(r)
    # 左端の切り口: (x0, yc + r - ROD_TIP) を通り、+X へ行くほど下がる(-Y)平面。法線の側(上)を残す
    t = math.radians(ROD_CUT_DEG)
    cut = Plane(origin=(x0, yc + r - ROD_TIP, 0), x_dir=(math.cos(t), -math.sin(t), 0), z_dir=(math.sin(t), math.cos(t), 0))
    return split((cyl + dome).clean(), cut, keep=Keep.TOP)


def ball_x() -> float:
    """球の中心の x: 棒の右端 - BALL_PROTRUDE - 球の半幅。"""
    rod_end = STRAIGHT_BOTTOM - ROD_IN + ROD_L
    return rod_end - BALL_PROTRUDE - ball_half_width()


def ball_half_width() -> float:
    """球を切る平面の位置(中心から ±)。"""
    return BALL_WIDTH / 2


def ball():
    """回転用の球(X 方向の孔、両側を平らに切る)。中心は棒の軸の上、x = ball_x()。"""
    from build123d import Box, Cylinder, Pos, Rot, Sphere

    R = BALL_D / 2
    h = ball_half_width()
    b = Sphere(R) & Box(2 * h, BALL_D + 1, BALL_D + 1)
    b = b - Rot(Y=90) * Cylinder(BALL_HOLE / 2, 2 * R + 1)
    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    return Pos(ball_x(), yc, 0) * b.clean()


def base_sketch():
    """固定台のスケッチ: 球の中心を中心とする XZ 平行面上の楕円(X 幅 BASE_W、Z 幅 BASE_H)。"""
    from build123d import Edge, Plane, Wire

    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    pl = Plane(origin=(ball_x(), yc, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return Wire([Edge.make_ellipse(BASE_W / 2, BASE_H / 2, pl)])


def _relief(solid):
    """台・蓋に共通の逃げ: φBALL_D の全球と X 方向の φBASE_ROD_CUT の円(棒の軸と同軸)で切る。"""
    from build123d import Cylinder, Pos, Rot, Sphere

    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    groove = Pos(ball_x(), yc, 0) * Rot(Y=90) * Cylinder(BASE_ROD_CUT / 2, BASE_W + 2)
    return (solid - Pos(ball_x(), yc, 0) * Sphere(BALL_D / 2) - groove).clean()


def _bolt_holes(solid, d: float):
    """Y 方向のボルト孔(x = 球の中心、z = ±BOLT_Z、直径 d)で切る。"""
    from build123d import Cylinder, Pos, Rot

    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    for z in (BOLT_Z, -BOLT_Z):
        solid = solid - Pos(ball_x(), yc, z) * Rot(X=90) * Cylinder(d / 2, 40)
    return solid.clean()


def seat_sketch():
    """台座のブランクのスケッチ: 台の底面の上の楕円(中心 = 台の中心、X 幅 SEAT_W、Z 長さ SEAT_L)。部品の座標。"""
    from build123d import Edge, Plane, Wire

    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    pl = Plane(origin=(ball_x(), yc - BASE_OFFSET - BASE_T, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    return Wire([Edge.make_ellipse(SEAT_W / 2, SEAT_L / 2, pl)])


def base():
    """固定台: 楕円を -Y へ BASE_OFFSET 動かし、そこから -Y へ BASE_T 押し出し、φBALL_D の全球で切る。"""
    from build123d import Face, Solid, Vector

    f = Face(base_sketch()).translate((0, -BASE_OFFSET, 0))
    return _bolt_holes(_relief(Solid.extrude(f, Vector(0, -BASE_T, 0))), BOLT_BASE_D)


def lid_dome_t() -> float:
    """ドームのオフセット(球の面から): 裾の直径が楕円の X 幅 BASE_W になる値。"""
    t = LID_OFFSET + LID_T  # 球の中心から蓋の上面まで
    return math.sqrt((BASE_W / 2) ** 2 + t * t) - BALL_D / 2


def lid():
    """蓋: 楕円を +Y へ LID_OFFSET 動かした面(底)から +Y へ LID_T 押し出し、上面にドームを足して、台と同じ逃げで切る。"""
    from build123d import Box, Face, Pos, Solid, Sphere, Vector

    f = Face(base_sketch()).translate((0, LID_OFFSET, 0))
    plate = Solid.extrude(f, Vector(0, LID_T, 0))
    yc = -PATH_R + (ARC_R - THICK - ROD_D / 2)
    rd = BALL_D / 2 + lid_dome_t()
    top = yc + LID_OFFSET + LID_T  # 蓋の上面の y
    dome = Pos(ball_x(), yc, 0) * Sphere(rd) & Pos(ball_x(), top + rd, 0) * Box(2 * rd + 2, 2 * rd, 2 * rd + 2)
    return _bolt_holes(_relief((plate + dome).clean()), BOLT_LID_D)


def plate_volume_numeric(y0: float, y1: float, n: int = 1000) -> float:
    """台・蓋の体積を (y, z) の格子で数値積分する。y0..y1 は球の中心からの y の範囲。
    x 方向の長さ = 楕円の弦 − 球の弦。φBASE_ROD_CUT の円の中は 0。"""
    a, b = BASE_W / 2, BASE_H / 2
    R, rg = BALL_D / 2, BASE_ROD_CUT / 2
    dy, dz = (y1 - y0) / n, 2 * b / n
    v = 0.0
    for i in range(n):
        y = y0 + (i + 0.5) * dy
        for k in range(n):
            z = -b + (k + 0.5) * dz
            if y * y + z * z < rg * rg:
                continue
            L = 2 * a * math.sqrt(max(0.0, 1 - (z / b) ** 2))
            q = R * R - y * y - z * z
            if q > 0:
                L -= 2 * math.sqrt(q)
            v += L * dy * dz
    return v


def lid_volume_expected() -> float:
    """蓋の体積: 板(数値積分)+ ドームの球の欠片 − 球の受けの欠片(どちらも蓋の上面より上。溝は上面に届かない前提)。"""
    t = LID_OFFSET + LID_T  # 球の中心から蓋の上面まで
    R, rd = BALL_D / 2, BALL_D / 2 + lid_dome_t()

    def cap(r, h):
        return math.pi * h * h * (3 * r - h) / 3 if h > 0 else 0.0

    return plate_volume_numeric(LID_OFFSET, t) + cap(rd, rd - t) - cap(R, R - t)


def expected_volume():
    """体積の式: 半円の部分はパップス(円環の扇形 × 図心の動く長さ)、直線は円筒の板(面積 × t × (1 - t/(2R)))。"""
    b = ARC_L / (2 * ARC_R)
    ro, ri = ARC_R, ARC_R - THICK
    area = b * (ro**2 - ri**2)
    g = 2 / 3 * math.sin(b) / b * (ro**3 - ri**3) / (ro**2 - ri**2)  # 円の中心から図心まで(C の内側へ)
    straight = sum(ARC_L * (L - END_R) + math.pi * END_R**2 / 2 for L in (STRAIGHT_TOP, STRAIGHT_BOTTOM))
    return math.pi * (PATH_R - g) * area + straight * THICK * (1 - THICK / (2 * ARC_R))


def expected_area():
    """面積の式: 半円の部分はパップス(弧長 × 図心の動く長さ)、直線は展開した形(長方形 + 半円)。"""
    b = ARC_L / (2 * ARC_R)
    g = ARC_R * math.sin(b) / b  # 円の中心から弧の図心まで(内側へ)
    straight = sum(ARC_L * (L - END_R) + math.pi * END_R**2 / 2 for L in (STRAIGHT_TOP, STRAIGHT_BOTTOM))
    return ARC_L * math.pi * (PATH_R - g) + straight


COLORS = {"finger_hook": "#d4b060", "finger_hook_rod": "#c8c8c8", "finger_hook_ball": "#b08040",
          "finger_hook_base": "#a0a0d0", "finger_hook_lid": "#90c0a0"}


def parts():
    """指掛けの部品 [(名前, 形, 色)](部品の座標。組立に置くときは Location を掛ける)。"""
    shapes = {"finger_hook": body(), "finger_hook_rod": rod(), "finger_hook_ball": ball(),
              "finger_hook_base": base(), "finger_hook_lid": lid()}
    return [(n, s, COLORS[n]) for n, s in shapes.items()]


def main() -> None:
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    cl = centerline()
    print(f"centerline: length={cl.length:.4f} (= pi*{PATH_R:g} + {STRAIGHT_TOP:g} + {STRAIGHT_BOTTOM:g} = "
          f"{math.pi * PATH_R + STRAIGHT_TOP + STRAIGHT_BOTTOM:.4f})")
    sf = surface()
    bb = sf.bounding_box()
    free = sum(1 for e in sf.edges() if sum(1 for f in sf.faces() if any(e.is_same(x) for x in f.edges())) == 1)
    print(f"surface: faces={len(sf.faces())}, valid={sf.is_valid}, area={sf.area:.4f} (expected {expected_area():.4f}), "
          f"edges {len(sf.edges())}, free edges {free}, "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f} y {bb.min.Y:.3f}..{bb.max.Y:.3f} z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    for f in sf.faces():
        fb = f.bounding_box()
        print(f"  face {f.geom_type}: area {f.area:.4f}, x {fb.min.X:.3f}..{fb.max.X:.3f}")
    bd = body()
    bb = bd.bounding_box()
    print(f"body: valid={bd.is_valid}, solids={len(bd.solids())}, faces={len(bd.faces())}, volume={bd.volume:.4f} "
          f"(expected {expected_volume():.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f} y {bb.min.Y:.3f}..{bb.max.Y:.3f} z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    rd = rod()
    rb = rd.bounding_box()
    yc = (rb.min.Y + rb.max.Y) / 2
    print(f"rod: valid={rd.is_valid}, volume={rd.volume:.4f} (cylinder + hemisphere = {math.pi * (ROD_D / 2) ** 2 * (ROD_L - ROD_D / 2) + 2 / 3 * math.pi * (ROD_D / 2) ** 3:.4f}), faces {len(rd.faces())}, "
          f"x {rb.min.X:.3f}..{rb.max.X:.3f}, axis y {yc:.3f} z {(rb.min.Z + rb.max.Z) / 2:.3f}, "
          f"axis to inner cylinder axis {yc + PATH_R:.3f} + r {ROD_D / 2:g} = {yc + PATH_R + ROD_D / 2:.3f} (inner R {ARC_R - THICK:g})")
    # 切り口で除いた体積(円の弓形の面積を x で積分)
    t = math.radians(ROD_CUT_DEG)
    r = ROD_D / 2
    n = 20000
    x_end = (ROD_D - ROD_TIP) / math.tan(t)
    removed = 0.0
    for i in range(n):
        h = ROD_D - ROD_TIP - (i + 0.5) / n * x_end * math.tan(t)  # 下から測った除く高さ
        d = r - h  # 円の中心から弦まで
        removed += (r * r * math.acos(d / r) - d * math.sqrt(r * r - d * d)) * x_end / n
    full = math.pi * r**2 * (ROD_L - r) + 2 / 3 * math.pi * r**3
    print(f"  cut: x {rb.min.X:.3f}..{rb.min.X + x_end:.3f}, tip y {rb.max.Y - ROD_TIP:.3f}..{rb.max.Y:.3f}, "
          f"expected volume {full - removed:.4f}")
    bl = ball()
    h = ball_half_width()
    R = BALL_D / 2
    bv = math.pi * (R * R * 2 * h - 2 * h**3 / 3) - math.pi * (BALL_HOLE / 2) ** 2 * 2 * h
    bbb = bl.bounding_box()
    flats = [f for f in bl.faces() if f.geom_type.name == "PLANE"]
    print(f"ball: valid={bl.is_valid}, volume={bl.volume:.4f} (expected {bv:.4f}), faces {len(bl.faces())}, "
          f"center x {ball_x():.4f}, x {bbb.min.X:.4f}..{bbb.max.X:.4f} (width {2 * h:.4f}), "
          f"rod end {rb.max.X:.4f} - ball right face = {rb.max.X - bbb.max.X:.4f}, "
          f"flat face area {flats[0].area:.4f} (annulus {math.pi * (R * R - h * h - (BALL_HOLE / 2) ** 2):.4f}, "
          f"outer d {2 * math.sqrt(R * R - h * h):.4f}, rim {math.sqrt(R * R - h * h) - BALL_HOLE / 2:.4f})")
    sk = base_sketch()
    sb = sk.bounding_box()
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint

    # 周長は GCPnts で測る(Wire.length = GProp は細長い楕円で 0.24 大きく出る)
    sk_len = GCPnts_AbscissaPoint.Length_s(BRepAdaptor_Curve(sk.edges()[0].wrapped), 1e-9)
    print(f"base sketch: {sk.edges()[0].geom_type.name}, closed={sk.is_closed}, perimeter={sk_len:.4f}, "
          f"x {sb.min.X:.4f}..{sb.max.X:.4f} "
          f"y {sb.min.Y:.4f}..{sb.max.Y:.4f} z {sb.min.Z:.4f}..{sb.max.Z:.4f}")
    bs = base()
    bsb = bs.bounding_box()
    print(f"base: valid={bs.is_valid}, solids {len(bs.solids())}, faces {len(bs.faces())}, volume={bs.volume:.4f} "
          f"(numerical {plate_volume_numeric(-BASE_OFFSET - BASE_T, -BASE_OFFSET) - 2 * math.pi * (BOLT_BASE_D / 2) ** 2 * BASE_T:.4f}), x {bsb.min.X:.4f}..{bsb.max.X:.4f} "
          f"y {bsb.min.Y:.4f}..{bsb.max.Y:.4f} z {bsb.min.Z:.4f}..{bsb.max.Z:.4f}")
    ld = lid()
    lb = ld.bounding_box()
    print(f"lid: valid={ld.is_valid}, solids {len(ld.solids())}, faces {len(ld.faces())}, volume={ld.volume:.4f} "
          f"(numerical {lid_volume_expected() - 2 * math.pi * (BOLT_LID_D / 2) ** 2 * LID_T:.4f}), x {lb.min.X:.4f}..{lb.max.X:.4f} "
          f"y {lb.min.Y:.4f}..{lb.max.Y:.4f} z {lb.min.Z:.4f}..{lb.max.Z:.4f}")
    t = LID_OFFSET + LID_T
    r_dome = BALL_D / 2 + lid_dome_t()
    print(f"  bolt holes: z ±{BOLT_Z:g}, ellipse half width x there {BASE_W / 2 * math.sqrt(1 - (BOLT_Z / (BASE_H / 2)) ** 2):.4f}, "
          f"base r {BOLT_BASE_D / 2:g} / lid r {BOLT_LID_D / 2:g}")
    print(f"  dome: offset {lid_dome_t():.4f} (radius {r_dome:.4f}), base radius {math.sqrt(r_dome * r_dome - t * t):.4f} on the lid top (ellipse half width x {BASE_W / 2:g}), "
          f"top hole radius of the ball cut {math.sqrt(max(0.0, (BALL_D / 2) ** 2 - t * t)):.4f}")
    names = list(COLORS)
    show(bd, rd, bl, bs, ld, names=names, colors=[COLORS[n] for n in names], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
