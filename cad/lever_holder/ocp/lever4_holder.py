"""第 4 レバーホルダ(単品、2026-12-06)。

断面(奥行きの方向 X から見た YZ): コの字、開きは +Y。
- 溝の内のり GAP = 18(Z)、厚さ T = 3(底の板と 2 枚の足)。外のりは 24。
- 高さ HEIGHT = 11(y = 0 が底の外面、y = 11 が足の先)。第 1〜3 のレバーホルダと同じ高さ。
- 奥行き DEPTH = 8(X に押し出す)。
- 足の先の半円(2026-12-06、第 1〜3 のホルダと同じ): 2 枚の足それぞれの先(y = HEIGHT)に、R TOP_R = 4 の半円(奥行き 8 いっぱい)を +Y に足す。
  半円の中心は (x = 0、y = HEIGHT)、厚さは足と同じ 3(Z)。先端は y = 15。
単品の座標: 奥行きの中央が x = 0、溝の中央が z = 0、底の外面が y = 0。
- 桂へつなぐ板(2026-12-06、組立の形だけ): 溝の中央(z = 34)から、第 1 の 2 階の補助管の桂(ferrule_bbr_v1、管軸は水平)へ、
  厚さ PLATE_T = 3(Z、z = 32.5〜35.5)の板を伸ばす。桂を掴む部分はレバーベース(cad/lever_base)と同じ: C(φ13.6 を 160° で掴む、
  厚さ中央 3・端 0.5)、幅 8(管軸方向、中央を桂の中央に)、管軸と直交する方向から見た笹葉形(先端 R1)、厚さ 3 の板(Z)が
  C の中央から管軸と直交する水平の向き(ホルダの側)へ出る。板の形は、C の頂点の幅 8 の辺と、ホルダの底の外面(y = 24)の
  奥行き 8 の辺(z の中央)とを結ぶ四角形。ホルダの底の板の中へ 1 入れて一体にする。
組立(placed、2026-12-06 仮配置): 半円の中心を y = 35 に。x は、桂を掴む部分の角(側面と C の頂点、z = 34)から +Y にまっすぐ出した線に
コの字の +X の側面がそろう値(holder_x。桂を渡さないときは X_ASSY = 42.5)。溝(内のり 18)の中央を z = 34 に置く。向きは単品のまま(開きは +Y)。

    uv run python cad/lever_holder/ocp/lever4_holder.py
"""

from __future__ import annotations

GAP, T = 18.0, 3.0
HEIGHT = 11.0
DEPTH = 8.0
TOP_R = 4.0  # 足の先の半円
PLATE_T = 3.0  # 桂へつなぐ板の厚さ(Z)
X_ASSY, Y_ASSY, Z_ASSY = 42.5, 35.0, 34.0  # 組立での半円の中心の x・y、溝の中央の z(仮)


def lever4_holder():
    from build123d import Align, Box, Cylinder, Pos

    a = (Align.CENTER, Align.MIN, Align.CENTER)
    out = Box(DEPTH, HEIGHT, GAP + 2 * T, align=a)
    out = out - Pos(0, T, 0) * Box(DEPTH + 2, HEIGHT, GAP, align=a)  # 溝
    disc = Cylinder(TOP_R, T, align=(Align.CENTER, Align.CENTER, Align.MIN)) & Box(2 * TOP_R, TOP_R, T, align=(Align.CENTER, Align.MIN, Align.MIN))
    for z0 in (GAP / 2, -GAP / 2 - T):  # 足の先の半円(+Y)
        out = out + Pos(0, HEIGHT, z0) * disc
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
    """桂を掴む C(レバーベースと同じ断面・笹葉のカット、板は C の頂点まで)と、そこからホルダの底へつなぐ厚さ 3 の板(組立の座標)。
    t は、板の向き(t × Z)がホルダの側になる向きに渡す。"""
    from build123d import Face, Plane, Polyline, extrude

    import lever_base as LB

    loc = grip_location(p, t)
    c, _ = LB.section_faces()
    top = LB.TUBE_D / 2 + LB.C_T_MID  # C の頂点(単品の y)
    from build123d import Pos, Rectangle

    bar = Pos(0, (LB.BAR_ROOT + top) / 2) * Rectangle(LB.BAR_T, top - LB.BAR_ROOT)
    side, _ = LB.leaf_side()
    g = (extrude(c, LB.WIDTH, dir=(0, 0, 1)) + extrude(bar, LB.WIDTH, dir=(0, 0, 1))) & extrude(side, LB.TUBE_D, both=True)
    # 板: 単品の YZ 面(x = 0)の四角形。C の頂点の辺(z = 0〜8)と、ホルダの底の辺(底の外面から 1 入れた y)を結ぶ
    inv = loc.inverse()
    y_in = Y_ASSY - HEIGHT + 1.0
    q = [(inv * Pos(x + sx * DEPTH / 2, y_in, Z_ASSY)).position for sx in (-1, 1)]
    # C の中(BAR_ROOT)から C の頂点の角まで幅 8 のまま上げる。+X 側は角から +Y にまっすぐホルダの底の端へ。
    # -X 側(2026-12-06)はくの字: 角から板の向き(単品の +Y)に、ホルダの -X の側面の x に届くまで伸ばし、そこから +Y にまっすぐ。
    # どこでも幅 8(板の向きの部分は幅 8 の C のまま、+Y の部分はコの字の奥行き 8)
    lo = loc * Pos(0, top, LB.WIDTH)  # -X 側の角
    k = (x - DEPTH / 2 - lo.position.X) / loc.y_axis.direction.X  # 板の向きに伸ばす長さ
    hq = sorted(((v.Y, v.Z) for v in q), key=lambda yz: -yz[1])  # (-X 端, +X 端)
    pts = [(LB.BAR_ROOT, 0.0), (LB.BAR_ROOT, LB.WIDTH), (top + k, LB.WIDTH)] + hq + [(top, 0.0)]
    plane = Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))  # 局所 (u, v) → 単品の (Y, Z)
    plate = extrude(plane.location * Face(Polyline(*[(u, v) for u, v in pts], close=True)), PLATE_T / 2, both=True)
    return loc * (g + plate), [(round(v.X, 4), round(v.Y, 4), round(v.Z, 4)) for v in q]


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

    from bope_claude_cad.viewer import show

    h = lever4_holder()
    bb = h.bounding_box()
    print(f"lever4_holder: valid {h.is_valid}, volume {h.volume:.4f}, box x {bb.min.X:g}..{bb.max.X:g} y {bb.min.Y:g}..{bb.max.Y:g} z {bb.min.Z:g}..{bb.max.Z:g}")
    show(h, names=["lever4_holder"], colors=["#c0c0c8"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
