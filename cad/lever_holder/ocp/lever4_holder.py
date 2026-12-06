"""第 4 レバーホルダ(単品、2026-12-06)。

断面(奥行きの方向 X から見た YZ): コの字、開きは +Y。
- 溝の内のり GAP = 18(Z)、厚さ T = 3(底の板と 2 枚の足)。外のりは 24。
- 高さ HEIGHT = 11(y = 0 が底の外面、y = 11 が足の先)。第 1〜3 のレバーホルダと同じ高さ。
- 奥行き DEPTH = 8(X に押し出す)。
- 足の先の半円(2026-12-06、第 1〜3 のホルダと同じ): 2 枚の足それぞれの先(y = HEIGHT)に、R TOP_R = 4 の半円(奥行き 8 いっぱい)を +Y に足す。
  半円の中心は (x = 0、y = HEIGHT)、厚さは足と同じ 3(Z)。先端は y = 15。
単品の座標: 奥行きの中央が x = 0、溝の中央が z = 0、底の外面が y = 0。
組立では、奥行きの中央を x = 42.5、溝の中央を z = 34 に置く(y の位置は未定)。

    uv run python cad/lever_holder/ocp/lever4_holder.py
"""

from __future__ import annotations

GAP, T = 18.0, 3.0
HEIGHT = 11.0
DEPTH = 8.0
TOP_R = 4.0  # 足の先の半円
X_ASSY, Z_ASSY = 42.5, 34.0  # 組立での奥行きの中央の x、溝の中央の z


def lever4_holder():
    from build123d import Align, Box, Cylinder, Pos

    a = (Align.CENTER, Align.MIN, Align.CENTER)
    out = Box(DEPTH, HEIGHT, GAP + 2 * T, align=a)
    out = out - Pos(0, T, 0) * Box(DEPTH + 2, HEIGHT, GAP, align=a)  # 溝
    disc = Cylinder(TOP_R, T, align=(Align.CENTER, Align.CENTER, Align.MIN)) & Box(2 * TOP_R, TOP_R, T, align=(Align.CENTER, Align.MIN, Align.MIN))
    for z0 in (GAP / 2, -GAP / 2 - T):  # 足の先の半円(+Y)
        out = out + Pos(0, HEIGHT, z0) * disc
    return out.solids()[0]


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    h = lever4_holder()
    bb = h.bounding_box()
    print(f"lever4_holder: valid {h.is_valid}, volume {h.volume:.4f}, box x {bb.min.X:g}..{bb.max.X:g} y {bb.min.Y:g}..{bb.max.Y:g} z {bb.min.Z:g}..{bb.max.Z:g}")
    show(h, names=["lever4_holder"], colors=["#c0c0c8"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
