"""2レバー(単品、2026-12-03)。

断面(XY 平面。厚さ THICK = 3 は Z に押し出す):
- 横にした U 字(⊂ の形で +X に開く)の中を埋めた形: 左端は R U_R = 4 の半円(中心が原点)、そこから上下の辺がまっすぐ U_STRAIGHT = 6。
  開いた側(右端 x = 6)はまっすぐ閉じる(このあと続きの形をつなぐ)。
- 全体を水平(+X)から TILT = 10° 傾ける(原点まわりに反時計回り)。
- R の中心(原点)に φ HOLE_D = 5 の通し孔(軸 Z)(2026-12-03)。

    uv run python cad/lever/ocp/lever2.py
"""

from __future__ import annotations

THICK = 3.0
U_R, U_STRAIGHT = 4.0, 6.0  # R: 3 → 4、直線: 3 → 6(2026-12-03)
TILT = 10.0
HOLE_D = 5.0  # R の中心の孔


def section():
    """断面の面(傾ける前)。"""
    from build123d import CenterArc, Circle, Face, Line, Wire

    r, s = U_R, U_STRAIGHT
    return Face(Wire([CenterArc((0, 0), r, 90, 180), Line((0, -r), (s, -r)), Line((s, -r), (s, r)), Line((s, r), (0, r))])) - Circle(HOLE_D / 2)


def lever2():
    from build123d import Rot, extrude

    return Rot(0, 0, TILT) * extrude(section(), THICK, dir=(0, 0, 1))


def main():
    import math

    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    lv = lever2()
    bb = lv.bounding_box()
    expected = (math.pi * U_R**2 / 2 + 2 * U_R * U_STRAIGHT - math.pi * (HOLE_D / 2) ** 2) * THICK
    print(f"lever2: U R {U_R:g}, straight {U_STRAIGHT:g}, tilt {TILT:g} deg, thickness {THICK:g}; valid {lv.is_valid}, volume {lv.volume:.4f} (expected {expected:.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(lv, names=["lever2"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
