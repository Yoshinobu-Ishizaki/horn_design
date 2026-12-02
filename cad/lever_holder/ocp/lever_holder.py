"""レバーホルダ(単品、2026-12-03)。いずれレバーベース(cad/lever_base)の上に乗せる。

奥行きの方向(X)から見た断面(XY): U を逆さまにした形が 3 つつながった、くし形。
- 足: 厚さ LEG_T = 3 が N_LEG = 4 本、間 GAP = 18 が 3 つ。奥行き = 18·3 + 3·4 = 66(x = 0〜66)。
- 高さ HEIGHT = 11(y = 0 が足の下端、y = 11 が天井の上面)。天井の厚さ TOP_T = 3(仮。指定がないため)。
- 幅 WIDTH = 8(Z に押し出す、z = 0〜8)。
- 壁(足)の頂点の半円(2026-12-03): 4 枚の壁それぞれの先(足の下端 y = 0)に、R TOP_R = 4 の半円(幅 8 いっぱい)を下向きに足す。
  半円の中心は (y = 0、z = 4)、厚さは壁と同じ 3(X)。下端は y = -4。(最初は天井の上に足したが、向きが逆だった)
- 孔(2026-12-03): 半円の中心(y = 0、z = 4)に軸 X の φ HOLE_D = 3 の孔を、4 枚の壁すべてに通す(1 本の円筒で抜く)。

    uv run python cad/lever_holder/ocp/lever_holder.py
"""

from __future__ import annotations

LEG_T, N_LEG, GAP = 3.0, 4, 18.0
HEIGHT, TOP_T = 11.0, 3.0  # TOP_T は仮
WIDTH = 8.0
TOP_R = 4.0  # 壁(足)の先の半円
HOLE_D = 3.0  # 半円の中心を通る孔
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
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    h = lever_holder()
    bb = h.bounding_box()
    import math

    expected = (DEPTH * TOP_T + N_LEG * LEG_T * (HEIGHT - TOP_T)) * WIDTH + N_LEG * math.pi * TOP_R**2 / 2 * LEG_T - N_LEG * math.pi * (HOLE_D / 2) ** 2 * LEG_T
    print(f"lever holder: depth {DEPTH:g} (= {GAP:g}x{N_LEG - 1} + {LEG_T:g}x{N_LEG}), height {HEIGHT:g}, width {WIDTH:g}, top {TOP_T:g} (provisional); "
          f"solids {len(h.solids())}, valid {h.is_valid}, volume {h.volume:.4f} (expected {expected:.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(h, names=["lever_holder"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
