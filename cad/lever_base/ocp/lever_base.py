"""レバーベース(単品、2026-12-03)。

断面(XY 平面。幅 WIDTH = 8 は Z 方向に押し出す。管軸は Z):
- C 型: φ TUBE_D = 13.6 の円(中心は原点)を掴む。内側は半径 6.8 の円弧。円の中心から見て C が占める角度は C_ANGLE = 160°
  (中央は +Y、両端は +Y から ±80°。端面は中心からの放射線)。
- C の外形は 1 つの円(偏心円)。厚さは中央(+Y)で C_T_MID = 3 がいちばん厚く、両端で C_T_END = 0.5。
  外形の円の中心 (0, e)・半径 Ro は、中央で 6.8 + 3、端の放射線上で 6.8 + 1 になる条件から決める。
- 板: 厚さ BAR_T = 3(X 方向)の長方形で、C の中央から +Y へ放射方向にまっすぐ。長さ BAR_L = 24 は C の外形の頂点(y = 9.8)から測る。
  板の長方形は C の中まで下げて(y = BAR_ROOT)C と一体にする。

    uv run python cad/lever_base/ocp/lever_base.py
"""

from __future__ import annotations

import math

TUBE_D = 13.6
C_ANGLE = 160.0
C_T_MID, C_T_END = 3.0, 0.5
BAR_T, BAR_L = 3.0, 24.0
WIDTH = 8.0
BAR_ROOT = TUBE_D / 2 + 1.0  # 板の長方形の下端(C の中)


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


def lever_base():
    """C と板を、どちらも +Z へ WIDTH だけ押し出して 1 つにする(C の面は時計回りで法線が -Z なので、向きを指定する)。"""
    from build123d import extrude

    c, bar = section_faces()
    out = extrude(c, WIDTH, dir=(0, 0, 1)) + extrude(bar, WIDTH, dir=(0, 0, 1))
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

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
    s = lb & Plane.XY.offset(WIDTH / 2)  # 幅の中央の断面
    print(f"solids {len(lb.solids())}, section faces {len(s.faces())}, area {s.area:.4f}; part valid {lb.is_valid}, volume {lb.volume:.4f}, "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}; tip half-angle {math.degrees(a):g}")
    show(lb, names=["lever_base"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
