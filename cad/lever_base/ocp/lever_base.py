"""レバーベース(単品、2026-12-03)。

断面(XY 平面。幅 WIDTH = 8 は Z 方向に押し出す。管軸は Z):
- C 型: φ TUBE_D = 13.6 の円(中心は原点)を掴む。内側は半径 6.8 の円弧。円の中心から見て C が占める角度は C_ANGLE = 160°
  (中央は +Y、両端は +Y から ±80°。端面は中心からの放射線)。
- C の外形は 1 つの円(偏心円)。厚さは中央(+Y)で C_T_MID = 3 がいちばん厚く、両端で C_T_END = 0.5。
  外形の円の中心 (0, e)・半径 Ro は、中央で 6.8 + 3、端の放射線上で 6.8 + 1 になる条件から決める。
- 板: 厚さ BAR_T = 3(X 方向)の長方形で、C の中央から +Y へ放射方向にまっすぐ。長さ BAR_L = 24 は C の外形の頂点(y = 9.8)から測る。
  板の長方形は C の中まで下げて(y = BAR_ROOT)C と一体にする。
- 笹葉のカット(2026-12-03): X 方向から見て(YZ 面)、C の部分を、C の頂点 y = 9.8 から先端に向かって細くなる笹葉形に切る。
  左右の輪郭は幅 8 の側面(z = 0, 8)に y = 9.8 で接する円弧、先端は R LEAF_TIP_R = 1(円弧に接する)。先端の R の下端を C の先端の y
  (内側の円弧の端 6.8·cos 80° = 1.181)にそろえる。円弧の半径は、先端の R の中心との距離が R - 1 になる条件から決める。板の部分は幅 8 のまま。
- 楕円のカット(2026-12-06 採用。既定 CUT = "ellipse"。笹葉は cut="leaf" で残す): 笹葉の代わりに、X 方向から見て半楕円で切る。中心は (幅の中央, C の頂点 y = 9.8)、
  半軸は幅方向 WIDTH/2 = 4、y 方向 9.8 − C の先端の y(1.181)= 8.619。y = 9.8 で側面に接し(楕円のいちばん広い所)、下端が C の先端の y。
  先端の丸みは楕円そのもの(先端の曲率半径 4²/8.619 = 1.856)。`--compare` で笹葉と並べて表示する。
  第 4 レバーホルダの掴む部分も side_face() で同じカットを使う。
- 孔(2026-12-03): 板の先(C と反対の端)から HOLE_FROM_END = 4 の位置を中心に φ HOLE_D = 4 の通し孔。軸は X(板の厚さ方向)、z は幅の中央。
  実際は M4 のねじだが、簡略表示で円筒の孔にする。

    uv run python cad/lever_base/ocp/lever_base.py
"""

from __future__ import annotations

import math

TUBE_D = 13.6
C_ANGLE = 160.0
C_T_MID, C_T_END = 3.0, 0.5
BAR_T, BAR_L = 3.0, 9.0  # 長さ: 24 → 9(2026-12-05、指板の先をベルの曲げの内側の線に合わせるため 15 短く)
WIDTH = 8.0
BAR_ROOT = TUBE_D / 2 + 1.0  # 板の長方形の下端(C の中)
LEAF_TIP_R = 1.0  # X 方向から見た笹葉の先端の丸み
CUT = "ellipse"  # X 方向から見たカットの形: "ellipse"(2026-12-06 採用)または "leaf"
HOLE_D, HOLE_FROM_END = 4.0, 4.0  # 板の先の孔(M4 の簡略表示)


def outer_circle(ri=TUBE_D / 2, t_mid=C_T_MID, t_end=C_T_END, angle=C_ANGLE):
    """外形の円の中心の y(e)と半径 Ro。中央: Ro + e = ri + t_mid。端(+Y から angle/2 の放射線、距離 ρ = ri + t_end):
    ρ² - 2ρ e cos(a) + e² = Ro²。"""
    a = math.radians(angle / 2)
    top, rho = ri + t_mid, ri + t_end
    # Ro = top - e を代入: ρ² - 2ρ e cos a = top² - 2 top e
    e = (top**2 - rho**2) / (2 * top - 2 * rho * math.cos(a))
    return e, top - e


def section_faces():
    """断面の面(XY 平面): (C, 板)。2 つは重なる(板の下端は C の中)。"""
    from build123d import CenterArc, Face, Line, Rectangle, Wire, Pos

    ri = TUBE_D / 2
    e, ro = outer_circle()
    a = math.radians(C_ANGLE / 2)
    # 端の放射線上の点(内側と外側)
    rho = ri + C_T_END
    pi_r, po_r = (ri * math.sin(a), ri * math.cos(a)), (rho * math.sin(a), rho * math.cos(a))
    pi_l, po_l = (-pi_r[0], pi_r[1]), (-po_r[0], po_r[1])
    deg_in = 90 - C_ANGLE / 2  # 内側の円弧: 右端の角度(x 軸から)
    deg_out = math.degrees(math.atan2(po_r[1] - e, po_r[0]))  # 外側の円弧: 外形の円の中心から見た右端の角度
    c = Face(Wire([
        CenterArc((0, 0), ri, deg_in, C_ANGLE),  # 内側(右端 → 左端)
        Line(pi_l, po_l),
        CenterArc((0, e), ro, 180 - deg_out, -(180 - 2 * deg_out)),  # 外側(左端 → 右端)
        Line(po_r, pi_r),
    ]))
    top = ri + C_T_MID
    bar = Pos(0, (BAR_ROOT + top + BAR_L) / 2) * Rectangle(BAR_T, top + BAR_L - BAR_ROOT)
    return c, bar


def leaf_side(r=LEAF_TIP_R):
    """X 方向から見た(YZ 面の)残す形の面と、円弧の半径。局所座標 (u, v) = (4 - z, y)(幅の中央が u = 0)、X 方向に押し出す前の面。"""
    from build123d import Face, Line, Plane, ThreePointArc, Wire

    b = WIDTH / 2
    top = TUBE_D / 2 + C_T_MID  # 円弧が側面に接する y(C の頂点)
    v_tip = TUBE_D / 2 * math.cos(math.radians(C_ANGLE / 2))  # C の先端の y
    f = (0.0, v_tip + r)  # 先端の R の中心
    R = ((b) ** 2 + (top - f[1]) ** 2 - r * r) / (2 * (b - r))  # (b - R)² + (top - f_v)² = (R - r)²
    c = (b - R, top)  # 右(u > 0)の円弧の中心
    d = (f[0] - c[0], f[1] - c[1])
    n = math.hypot(*d)
    t = (c[0] + R * d[0] / n, c[1] + R * d[1] / n)  # 円弧と先端の R の接点

    def mid(cc, p, q, rad):
        m = ((p[0] + q[0]) / 2 - cc[0], (p[1] + q[1]) / 2 - cc[1])
        k = rad / math.hypot(*m)
        return (cc[0] + m[0] * k, cc[1] + m[1] * k)

    hi = TUBE_D / 2 + C_T_MID + BAR_L + 1.0
    tl, cl = (-t[0], t[1]), (-c[0], c[1])
    w = Wire([
        Line((b, hi), (-b, hi)), Line((-b, hi), (-b, top)),
        ThreePointArc((-b, top), mid(cl, (-b, top), tl, R), tl),
        ThreePointArc(tl, (0.0, v_tip), t),
        ThreePointArc(t, mid(c, t, (b, top), R), (b, top)),
        Line((b, top), (b, hi)),
    ])
    pl = Plane(origin=(0, 0, b), x_dir=(0, 0, -1), z_dir=(1, 0, 0))  # 局所 x → -Z(u = 4 - z)、局所 y → +Y
    return pl.location * Face(w), R


def ellipse_side():
    """X 方向から見た(YZ 面の)残す形の面: 上は板まで幅 8 の長方形、下は半楕円(中心 (u, v) = (0, C の頂点)、
    半軸 WIDTH/2 と C の頂点 − C の先端の y)。局所座標は leaf_side と同じ。戻り値は (面, (半軸 u, 半軸 v))。"""
    from build123d import EllipticalCenterArc, Face, Line, Plane, Wire

    b = WIDTH / 2
    top = TUBE_D / 2 + C_T_MID
    v_tip = TUBE_D / 2 * math.cos(math.radians(C_ANGLE / 2))
    bv = top - v_tip
    hi = TUBE_D / 2 + C_T_MID + BAR_L + 1.0
    w = Wire([
        Line((b, hi), (-b, hi)), Line((-b, hi), (-b, top)),
        EllipticalCenterArc((0, top), b, bv, 180, arc_size=180),  # 左端 → 下端 → 右端
        Line((b, top), (b, hi)),
    ])
    pl = Plane(origin=(0, 0, b), x_dir=(0, 0, -1), z_dir=(1, 0, 0))
    return pl.location * Face(w), (b, bv)


def side_face(cut: str | None = None):
    """X 方向から見た残す形の面(CUT の形)。"""
    return ellipse_side()[0] if (cut or CUT) == "ellipse" else leaf_side()[0]


def lever_base(cut: str | None = None):
    """C と板を、どちらも +Z へ WIDTH だけ押し出して 1 つにし(C の面は時計回りで法線が -Z なので、向きを指定する)、
    X 方向から見た形(side_face。既定は CUT = 半楕円、cut="leaf" で笹葉)で切る。"""
    from build123d import extrude

    c, bar = section_faces()
    out = extrude(c, WIDTH, dir=(0, 0, 1)) + extrude(bar, WIDTH, dir=(0, 0, 1))
    side = side_face(cut)
    keep = extrude(side, TUBE_D, both=True)
    out = out & keep
    out = out - hole()
    return out.solids()[0] if len(out.solids()) == 1 else out


def hole_centre():
    return (0.0, TUBE_D / 2 + C_T_MID + BAR_L - HOLE_FROM_END, WIDTH / 2)


def hole():
    """板の先の孔(軸 X の円筒)。"""
    from build123d import Cylinder, Pos, Rot

    return Pos(*hole_centre()) * Rot(0, 90, 0) * Cylinder(HOLE_D / 2, 4 * BAR_T)


def placed(p, tube_dir=(-1.0, 0.0, 0.0), thick_dir=(0.0, 0.0, 1.0)):
    """組立に置いたレバーベース。p: 管(桂)の中心の点。tube_dir: 単品の Z(管軸)を向ける向き、thick_dir: 単品の X(板の厚さ)を向ける向き。
    幅の中央(単品の z = WIDTH/2)を p に合わせる。板(単品の +Y)は thick_dir × ... の右手系で決まる(既定は +Y)。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    o = np.array(p, dtype=float) - WIDTH / 2 * np.array(tube_dir, dtype=float)
    return Location(Plane(origin=Vector(*o), x_dir=Vector(*thick_dir), z_dir=Vector(*tube_dir))) * lever_base()


def placed_hole(p, tube_dir=(-1.0, 0.0, 0.0), thick_dir=(0.0, 0.0, 1.0)):
    """placed() と同じ置き方での、孔の中心(板の厚さの中央)と孔の軸(= thick_dir)。"""
    import numpy as np

    t, x = np.array(tube_dir, dtype=float), np.array(thick_dir, dtype=float)
    y = np.cross(t, x)  # 単品の Y(板の向き)
    hc = hole_centre()
    o = np.array(p, dtype=float) - WIDTH / 2 * t
    return o + hc[0] * x + hc[1] * y + hc[2] * t, x


def compare(gap: float = 25.0):
    """笹葉(x = 0)と楕円(x = gap)のカットを並べて表示する。"""
    from build123d import Pos
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    shapes = []
    for i, cut in enumerate(("leaf", "ellipse")):
        lb = lever_base(cut)
        side = side_face(cut)
        bb = lb.bounding_box()
        extra = f"side arcs R {leaf_side()[1]:.4f}, tip R {LEAF_TIP_R:g}" if cut == "leaf" else \
            "semi-axes {:.4f} x {:.4f}, tip curvature R {:.4f}".format(*ellipse_side()[1], ellipse_side()[1][0] ** 2 / ellipse_side()[1][1])
        print(f"{cut}: valid {lb.is_valid}, solids {len(lb.solids())}, volume {lb.volume:.4f}; side face area {side.area:.4f}; {extra}; "
              f"bbox y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}; placed at x {i * gap:g}")
        shapes.append(Pos(i * gap, 0, 0) * lb)
    show(*shapes, names=["lever_base_leaf", "lever_base_ellipse"], colors=["#d4b060", "#60a0d4"], reset_camera=Camera.KEEP)


def main():
    import sys

    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    if "--compare" in sys.argv:
        compare()
        return

    e, ro = outer_circle()
    from build123d import Plane

    lb = lever_base()
    bb = lb.bounding_box()
    ri = TUBE_D / 2
    print(f"outer circle: centre (0, {e:.4f}), R {ro:.4f}")
    a = math.radians(C_ANGLE / 2)
    for deg in (0, 20, 40, 60, 80):  # 中央から deg の放射線上の厚さ
        t = math.radians(deg)
        u = (math.sin(t), math.cos(t))
        # 放射線 ρu と外形の円の交点: ρ² - 2ρ e cos t + e² = ro²
        b = -2 * e * u[1]
        rho = (-b + math.sqrt(b * b - 4 * (e * e - ro * ro))) / 2
        print(f"  thickness at {deg:>2} deg from the middle: {rho - ri:.4f}")
    _, leaf_r = leaf_side()
    print(f"leaf cut seen from X: side arcs R {leaf_r:.4f} tangent to z = 0, {WIDTH:g} at y = {TUBE_D / 2 + C_T_MID:g}, tip R {LEAF_TIP_R:g} "
          f"at y = {TUBE_D / 2 * math.cos(math.radians(C_ANGLE / 2)):.4f}")
    print(f"hole: D {HOLE_D:g} (M4 simplified), centre {hole_centre()}, axis X; edge to the bar end {HOLE_FROM_END - HOLE_D / 2:g}, to the sides {WIDTH / 2 - HOLE_D / 2:g}")
    s = lb & Plane.XY.offset(WIDTH / 2)  # 幅の中央の断面
    print(f"solids {len(lb.solids())}, section faces {len(s.faces())}, area {s.area:.4f}; part valid {lb.is_valid}, volume {lb.volume:.4f}, "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}; tip half-angle {math.degrees(a):g}")
    show(lb, names=["lever_base"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
