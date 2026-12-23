"""第 4 レバーホルダ(単品、2026-12-06)。

断面(奥行きの方向 X から見た YZ): コの字、開きは +Y。
- 溝の内のり GAP = 18(Z)、厚さ T = 3(底の板と 2 枚の足)。外のりは 24。
- 高さ HEIGHT = 11(y = 0 が底の外面、y = 11 が足の先)。第 1〜3 のレバーホルダと同じ高さ。
- 奥行き DEPTH = 8(X に押し出す)。
- 足の先の半円(2026-12-06、第 1〜3 のホルダと同じ): 2 枚の足それぞれの先(y = HEIGHT)に、R TOP_R = 4 の半円(奥行き 8 いっぱい)を +Y に足す。
  半円の中心は (x = 0、y = HEIGHT)、厚さは足と同じ 3(Z)。先端は y = 15。
- 軸の孔(2026-12-07): 足の先の R4 の中心を軸(Z)に、φ PIN_D = 3 の孔を 2 枚の足に貫通させる。
単品の座標: 奥行きの中央が x = 0、溝の中央が z = 0、底の外面が y = 0。
- 桂へつなぐ板(2026-12-06、組立の形だけ): 桂の中央の高さ(z = 34)の面で、第 1 の 2 階の補助管の桂(ferrule_bbr_v1、管軸は水平)へ、
  厚さ PLATE_T = 3(Z、z = 32.5〜35.5)の板を伸ばす。桂を掴む部分はレバーベース(cad/lever_base)と同じ: C(φ13.6 を 160° で掴む、
  厚さ中央 3・端 0.5)、幅 8(管軸方向、中央を桂の中央に)、管軸と直交する方向から見た笹葉形(先端 R1)、厚さ 3 の板(Z)が
  C の中央から管軸と直交する水平の向き(ホルダの側)へ出る。板はどこでも幅 8: +X 側は掴む部分の角から +Y にまっすぐ、
  -X 側はくの字(角から板の向きに伸ばし、R KINK_R = 8 で折って +Y にまっすぐ)。ホルダの底の板の中へ 1 入れて一体にする。
  掴む部分はレバーベースと共通(笹葉の円弧 R12.1753 は C の頂点で幅 8 の側面に接する。2026-12-06 から楕円(lever_base.CUT)で、
  楕円も C の頂点で側面に接するので、板のつなぎ方は同じ)。板は C の頂点の辺から始める(はみ出しなし)。
組立(placed、2026-12-06): 半円の中心を y = 34 に(35 → 40 → 35 → 34。指板とベルを 1 以上離すため)。x は、桂を掴む部分の角(側面と C の頂点、z = 34)から +Y にまっすぐ出した線に
コの字の +X の側面がそろう値(holder_x。桂を渡さないときは X_ASSY = 42.5)。溝(内のり 18)の中央を z = 40 に置く(34 → 40 2026-12-06。板は桂の中央の高さ z = 34 のまま、ホルダの底の板(z 28〜52)の中へ入る)。向きは単品のまま(開きは +Y)。

    uv run python cad/lever_holder/ocp/lever4_holder.py
"""

from __future__ import annotations

GAP, T = 18.0, 3.0
HEIGHT = 11.0
DEPTH = 8.0
TOP_R = 4.0  # 足の先の半円
PIN_D = 3.0  # 足の先の R4 の中心を通る軸(Z)の貫通孔(2026-12-07)
PLATE_T = 3.0  # 桂へつなぐ板の厚さ(Z)
KINK_R = 8.0  # 板の -X 側のくの字の折れの R
X_ASSY, Y_ASSY, Z_ASSY = 42.5, 34.0, 40.0  # 組立での半円の中心の x・y、溝の中央の z(y 35 → 40 → 35 → 34、z 34 → 40 2026-12-06)


def lever4_holder(gap=None):
    """gap: 溝の内のり(None なら GAP)。モジュールの GAP を書き換えずに内のりを変えるときに渡す(書き換えると shape_cache の判定で値が合わず毎回作り直しになる。2026-12-21)。"""
    from build123d import Align, Box, Cylinder, Pos

    gap = GAP if gap is None else gap
    a = (Align.CENTER, Align.MIN, Align.CENTER)
    out = Box(DEPTH, HEIGHT, gap + 2 * T, align=a)
    out = out - Pos(0, T, 0) * Box(DEPTH + 2, HEIGHT, gap, align=a)  # 溝
    disc = Cylinder(TOP_R, T, align=(Align.CENTER, Align.CENTER, Align.MIN)) & Box(2 * TOP_R, TOP_R, T, align=(Align.CENTER, Align.MIN, Align.MIN))
    for z0 in (gap / 2, -gap / 2 - T):  # 足の先の半円(+Y)
        out = out + Pos(0, HEIGHT, z0) * disc
    out = out - Pos(0, HEIGHT, 0) * Cylinder(PIN_D / 2, gap + 2 * T + 2)  # R4 の中心の軸の孔(2 枚の足を貫通)
    return out.solids()[0]


def placed_location(x=X_ASSY):
    """x: 奥行きの中央(半円の中心)の x。"""
    from build123d import Pos

    return Pos(x, Y_ASSY - HEIGHT, Z_ASSY)


def grip_corner(p, t):
    """掴む部分の、幅 8 の側面(管軸の向きで手前、x の大きい側)と C の頂点(単品の y = 9.8)の角の z = 34 の面での点(組立)。
    笹葉の側面の円弧がこの点で側面に接する。"""
    import numpy as np
    from build123d import Pos

    import lever_base as LB

    loc = grip_location(p, t)
    q = loc * Pos(0, LB.TUBE_D / 2 + LB.C_T_MID, 0)
    return np.array(list(q.position))


def holder_x(p, t):
    """コの字の x(2026-12-06): 掴む部分の角(grip_corner)から +Y にまっすぐ出した線に、コの字の +X の側面がそろう x。"""
    return float(grip_corner(p, t)[0]) - DEPTH / 2


def grip_location(p, t):
    """桂を掴む部分(レバーベースの単品の座標)を置く Location。p: 桂の中央、t: 管軸(水平)。
    単品の Z → t(幅の中央を p に)、単品の X(板の厚さ)→ +Z、単品の Y(板の向き)→ t × Z。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    import lever_base as LB

    p, t = np.asarray(p, float), np.asarray(t, float) / np.linalg.norm(t)
    return Location(Plane(origin=Vector(*(p - LB.WIDTH / 2 * t)), x_dir=Vector(0, 0, 1), z_dir=Vector(*t)))


def grip_and_plate(p, t, x=X_ASSY):
    """桂を掴む部分(レバーベースと共通)と、そこからホルダの底へつなぐ厚さ 3 の板(組立の座標)。
    t は、板の向き(t × Z)がホルダの側になる向きに渡す。"""
    import math

    import numpy as np
    from build123d import Face, Plane, Polyline, Pos, Rectangle, ThreePointArc, Wire, extrude

    import lever_base as LB

    loc = grip_location(p, t)
    # 掴む部分: レバーベースと共通(C・板の付け根・X 方向から見たカット(LB.CUT、2026-12-06 から楕円)。板は C の頂点まで、孔なし)
    c, _ = LB.section_faces()
    top = LB.TUBE_D / 2 + LB.C_T_MID  # C の頂点(単品の y)
    bar = Pos(0, (LB.BAR_ROOT + top) / 2) * Rectangle(LB.BAR_T, top - LB.BAR_ROOT)
    side = LB.side_face()
    g = loc * ((extrude(c, LB.WIDTH, dir=(0, 0, 1)) + extrude(bar, LB.WIDTH, dir=(0, 0, 1))) & extrude(side, LB.TUBE_D, both=True))
    # 板(桂の中央の高さ z = 34 の面、組立の XY)は C の頂点の辺から: +X 側は角から +Y にまっすぐホルダの底の +X 端へ、
    # -X 側はくの字(角から板の向きに、ホルダの -X の側面の x まで、そこから +Y)
    y_in = Y_ASSY - HEIGHT + 1.0
    xy = lambda y, z: (lambda v: (v.X, v.Y))((loc * Pos(0, y, z)).position)  # noqa: E731
    lo = (loc * Pos(0, top, LB.WIDTH)).position  # -X 側の角
    k = (x - DEPTH / 2 - lo.X) / loc.y_axis.direction.X
    # くの字の折れは R KINK_R(2026-12-06): 板の向きの線と +Y の線の両方に接する円弧
    n = np.array([loc.y_axis.direction.X, loc.y_axis.direction.Y])
    kp = np.array(xy(top + k, LB.WIDTH))
    turn = math.acos(float(np.clip(n @ np.array([0.0, 1.0]), -1, 1)))
    d = KINK_R * math.tan(turn / 2)
    if d > k:
        print(f"warning: kink R{KINK_R:g} needs {d:.4f} along the grip direction but only {k:.4f} is there")
    t1, t2 = kp - d * n, kp + d * np.array([0.0, 1.0])
    oc = t1 + KINK_R * np.array([n[1], -n[0]])  # 中心(板の内側、+X 側)
    m = (t1 + t2) / 2 - oc
    km = oc + KINK_R * m / np.linalg.norm(m)
    P = lambda v: (float(v[0]), float(v[1]))  # noqa: E731
    lp = xy(top, LB.WIDTH)
    if abs(k - d) < 1e-3:  # 円弧の始まりが角(笹葉の円弧の接点)にちょうど来る(幅 8・折れ 45° で R8 のとき k = 8 tan 22.5° = d)
        t1 = np.array(lp)
    pts0 = [xy(top, 0.0), (x + DEPTH / 2, y_in), (x - DEPTH / 2, y_in), P(t2)]
    pts1 = ([P(t1)] if np.linalg.norm(t1 - np.array(lp)) >= 1e-3 else []) + [lp, pts0[0]]
    wire = Wire(Polyline(*pts0).edges() + [ThreePointArc(P(t2), P(km), P(t1))] + Polyline(*pts1).edges())
    plate = extrude(Plane.XY.offset(float(p[2])).location * Face(wire), PLATE_T / 2, both=True)
    return g + plate, None


def pivot(p=None, t=None):
    """組立での足の先の R4 の中心の軸上で、溝の中央の点(x, y, z)。軸は Z。第 4 レバーの鍵管・レバーの回転の中心。"""
    x = X_ASSY if p is None else holder_x(p, t)
    return (x, Y_ASSY, Z_ASSY)


def placed(p=None, t=None):
    """植込組立に置いた第 4 レバーホルダ。p・t(桂の中央と管軸)を渡すと、桂へつなぐ板と掴む部分も付ける。"""
    if p is None:
        return placed_location() * lever4_holder()
    x = holder_x(p, t)
    h = placed_location(x) * lever4_holder()
    gp, _ = grip_and_plate(p, t, x)
    out = h + gp
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    h = lever4_holder()
    bb = h.bounding_box()
    import math

    print(f"pin hole: D {PIN_D:g} on the R{TOP_R:g} centre axis (x 0, y {HEIGHT:g}, along Z) through both legs; "
          f"wall to the semicircle edge {TOP_R - PIN_D / 2:g}; removed {2 * math.pi / 4 * PIN_D**2 * T:.4f} (2 legs x pi d^2/4 x t)")
    print(f"lever4_holder: valid {h.is_valid}, volume {h.volume:.4f}, box x {bb.min.X:g}..{bb.max.X:g} y {bb.min.Y:g}..{bb.max.Y:g} z {bb.min.Z:g}..{bb.max.Z:g}")
    show(h, names=["lever4_holder"], colors=["#c0c0c8"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
