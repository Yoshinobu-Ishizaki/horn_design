"""レバーホルダ(単品、2026-12-03)。いずれレバーベース(cad/lever_base)の上に乗せる。

奥行きの方向(X)から見た断面(XY): U を逆さまにした形が 3 つつながった、くし形。
- 足: 厚さ LEG_T = 3 が N_LEG = 4 本、間 GAP = 18 が 3 つ。奥行き = 18·3 + 3·4 = 66(x = 0〜66)。
- 高さ HEIGHT = 11(y = 0 が足の下端、y = 11 が天井の上面)。天井の厚さ TOP_T = 3(2026-12-03 確定)。
- 幅 WIDTH = 8(Z に押し出す、z = 0〜8)。
- 壁(足)の頂点の半円(2026-12-03): 4 枚の壁それぞれの先(足の下端 y = 0)に、R TOP_R = 4 の半円(幅 8 いっぱい)を下向きに足す。
  半円の中心は (y = 0、z = 4)、厚さは壁と同じ 3(X)。下端は y = -4。(最初は天井の上に足したが、向きが逆だった)
- 孔(2026-12-03): 半円の中心(y = 0、z = 4)に軸 X の φ HOLE_D = 3 の孔を、4 枚の壁すべてに通す(1 本の円筒で抜く)。
- 取付けの孔(2026-12-03): 1 番目と 3 番目の溝(幅 18)の底(天井の板、y = 8〜11)に、軸 Y の φ MOUNT_D = 4.5 の通し孔。
  位置は奥行きの中央(x = 33)から ±MOUNT_OFFSET = 17.5(x = 15.5、50.5)、z は幅の中央。間隔 35 は 2 つのレバーベースの間隔と同じ。
- 組立(placed): 天井の外側の面(y = HEIGHT)をレバーベースの板の上面に載せ、取付けの孔の中心をレバーベースの孔の中心に合わせる。
  足は相手と反対の側(上)へ向く(植込組立、2026-12-03。最初は溝の底を載せたが、載せ方が逆だった)。

    uv run python cad/lever_holder/ocp/lever_holder.py
"""

from __future__ import annotations

LEG_T, N_LEG, GAP = 3.0, 4, 18.0
HEIGHT, TOP_T = 11.0, 3.0
WIDTH = 8.0
TOP_R = 4.0  # 壁(足)の先の半円
HOLE_D = 3.0  # 半円の中心を通る孔
MOUNT_D, MOUNT_OFFSET = 4.5, 17.5  # 溝の底の取付けの孔(奥行きの中央から ±)
DEPTH = N_LEG * LEG_T + (N_LEG - 1) * GAP


def half_disc():
    """足の先の半円: 中心が原点、y ≤ 0 の半円(半径 TOP_R、YZ 面)を X に LEG_T 押し出す。"""
    from build123d import Align, Box, Cylinder, Pos, Rot

    disc = Rot(0, 90, 0) * Cylinder(TOP_R, LEG_T, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 軸 X、x = 0〜LEG_T
    return disc & Pos(0, -TOP_R, -TOP_R) * Box(LEG_T, TOP_R, 2 * TOP_R, align=(Align.MIN, Align.MIN, Align.MIN))


def lever_holder():
    from build123d import Align, Box, Cylinder, Pos, Rot

    a = (Align.MIN, Align.MIN, Align.MIN)
    out = Pos(0, HEIGHT - TOP_T, 0) * Box(DEPTH, TOP_T, WIDTH, align=a)  # 天井
    for i in range(N_LEG):
        out = out + Pos(i * (LEG_T + GAP), 0, 0) * Box(LEG_T, HEIGHT - TOP_T, WIDTH, align=a)  # 足
        out = out + Pos(i * (LEG_T + GAP), 0, WIDTH / 2) * half_disc()  # 足の先の半円(下向き)
    out = out - Pos(-1, 0, WIDTH / 2) * Rot(0, 90, 0) * Cylinder(HOLE_D / 2, DEPTH + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 孔
    for x in mount_xs():
        out = out - Pos(x, 0, WIDTH / 2) * Rot(-90, 0, 0) * Cylinder(MOUNT_D / 2, HEIGHT + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 軸 +Y
    return out.solids()[0] if len(out.solids()) == 1 else out


def mount_xs():
    return [DEPTH / 2 - MOUNT_OFFSET, DEPTH / 2 + MOUNT_OFFSET]


def placed_location(c1, c2, up):
    """組立に置いたレバーホルダの位置(Location)。c1・c2: 取付けの孔(x 小・大の順)の中心を合わせる点(相手の座面の上)、up: 相手からホルダへ向かう向き。
    天井の外側の面(単品の y = HEIGHT)を座面に、孔の中心を c1・c2 に合わせる。単品の X = c1 → c2、Y = -up(足は相手と反対の側へ)、Z = X × Y。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    c1, c2, up = (np.array(v, dtype=float) for v in (c1, c2, up))
    x = (c2 - c1) / np.linalg.norm(c2 - c1)
    y = -up / np.linalg.norm(up)
    z = np.cross(x, y)
    xs = mount_xs()
    if abs(np.linalg.norm(c2 - c1) - (xs[1] - xs[0])) > 1e-6:
        print(f"warning: hole pitch {np.linalg.norm(c2 - c1):.4f} != {xs[1] - xs[0]:g}")
    o = c1 - xs[0] * x - HEIGHT * y - WIDTH / 2 * z
    return Location(Plane(origin=Vector(*o), x_dir=Vector(*x), z_dir=Vector(*z)))


def placed(c1, c2, up):
    """組立に置いたレバーホルダ(位置の決め方は placed_location)。"""
    return placed_location(c1, c2, up) * lever_holder()


def slot_pivot(slot):
    """溝 slot(1〜3)の中央での孔の軸上の点(単品の座標)。軸は X。"""
    return ((slot - 1) * (LEG_T + GAP) + LEG_T + GAP / 2, 0.0, WIDTH / 2)


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    h = lever_holder()
    bb = h.bounding_box()
    import math

    expected = (DEPTH * TOP_T + N_LEG * LEG_T * (HEIGHT - TOP_T)) * WIDTH + N_LEG * math.pi * TOP_R**2 / 2 * LEG_T - N_LEG * math.pi * (HOLE_D / 2) ** 2 * LEG_T - 2 * math.pi * (MOUNT_D / 2) ** 2 * TOP_T
    print(f"lever holder: depth {DEPTH:g} (= {GAP:g}x{N_LEG - 1} + {LEG_T:g}x{N_LEG}), height {HEIGHT:g}, width {WIDTH:g}, top {TOP_T:g}; "
          f"solids {len(h.solids())}, valid {h.is_valid}, volume {h.volume:.4f} (expected {expected:.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    for x in mount_xs():
        k = int(x // (LEG_T + GAP))
        print(f"mount hole D {MOUNT_D:g} at x {x:g} (slot {k + 1}: x {k * (LEG_T + GAP) + LEG_T:g}..{(k + 1) * (LEG_T + GAP):g}, "
              f"edge to the walls {x - MOUNT_D / 2 - (k * (LEG_T + GAP) + LEG_T):g} / {(k + 1) * (LEG_T + GAP) - x - MOUNT_D / 2:g})")
    show(h, names=["lever_holder"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
