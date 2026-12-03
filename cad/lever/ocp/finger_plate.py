"""レバー指板(単品、2026-12-03)。2レバー(lever2.py)の腕の付け根の下の内角(ビューアの lever2 の face6・face9)にはめる。

- face6: U の右端の面のうち腕の下に残った部分(辺に沿って 2 × 厚さ 3、法線は 10° 方向 t0)。
  face9: 腕の内側の輪郭(オフセット)の始まりの面(始点での向きは t0)。2 面の境の線は点 pa = 腕の内側の輪郭の始点(z = 0〜3)。
- 指板は平らな板、厚さ PLATE_T = 2(face6 の高さと同じ)。上の面が face9 に(pa の線で接し、その先は腕が上へ曲がるので離れる)、
  端の面が face6 に重なる。face9 を正面から見る向き(法線 -n0 の側から)で +X 側(t0 の向き)へ長さ PLATE_L = 50(暫定)。
- 正面から見た形は涙型: 遠い端は R TIP_R = 7.5 の半円(幅 15。2026-12-03 に R6 から変更)、face6 の側の端は幅 NARROW_W = 3(レバーの厚さ、z = 0〜3)で face6 と同じ。
  左右の輪郭(2026-12-03): レバーの edge8・9(U の下の直線、z = 0・3、向き t0。face6 の側の端の角で終わる)に G2 でつなぐ 5 次ベジェ。
  Q0〜Q2 を (0, ±1.5) から u の向きの直線上(間隔 SIDE_A、曲率 0)、Q5 = 半円の端 (42.5, ±7.5)・Q4 = Q5 - SIDE_B·u(向き +u)、
  Q3 は半円の曲率 1/R に合わせる位置(Q4 から -u へ SIDE_C、w を b²·5/(4R) 内側へ)。SIDE_A・B・C は、u = 20 で幅 6 の条件のもとで
  曲率の変化(∫(dκ/ds)² ds)が最小になるよう探した値(幅は 2R を超えない)。(最初は円に接する直線、次は条件なしの最小で首が長く、R6 のとき u = 20 で幅 6・4・5 も試した)

    uv run python cad/lever/ocp/finger_plate.py
表示は 2レバーと一緒。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PLATE_T, PLATE_L = 2.0, 50.0  # 長さは暫定
TIP_R = 7.5  # 遠い端の半円(涙の幅 15)
NARROW_W = 3.0  # face6 の側の端の幅(レバーの厚さ)
SIDE_A, SIDE_B, SIDE_C = 4.0011, 5.3647, 5.9314  # 左右の輪郭のベジェ(G2: edge8・9 と半円、u = 20 で幅 6)


def side_ctrl(sign=1.0):
    """左右の輪郭(5 次ベジェ)の制御点(局所 (u, w))。sign = +1 で +w 側。"""
    c, h, r = PLATE_L - TIP_R, NARROW_W / 2, TIP_R
    hh = SIDE_B**2 * 5 / (4 * r)  # 終点の曲率 1/r にする Q3 の内側へのずれ(5 次: κ = (4/5)·hh/b²)
    q = [(0, h), (SIDE_A, h), (2 * SIDE_A, h), (c - SIDE_B - SIDE_C, r - hh), (c - SIDE_B, r), (c, r)]
    return [(x, sign * y) for x, y in q]


def outline():
    """正面から見た涙型(局所 (u, w): u は face6 から t0 の向き、w はレバーの厚さ方向で中央が 0)。戻り値: (面, 半円の端)。"""
    from build123d import Bezier, Face, Line, ThreePointArc, Wire

    up, lo = side_ctrl(1.0), side_ctrl(-1.0)
    w = Wire([
        Line(lo[0], up[0]),
        Bezier(*up),
        ThreePointArc(up[-1], (PLATE_L, 0.0), lo[-1]),  # R6 の半円
        Bezier(*reversed(lo)),
    ])
    return Face(w), up[-1]


def frame():
    """(pa, t0, n0): face6 と face9 の境の点(z = 0)、板の長さの向き、上向きの法線(板は -n0 の側に厚さ)。"""
    import numpy as np

    import lever2 as L

    th = math.radians(L.TILT)
    t0 = np.array([math.cos(th), math.sin(th), 0.0])
    n0 = np.array([-math.sin(th), math.cos(th), 0.0])
    p0 = np.array([*(L.U_STRAIGHT * t0[:2] + L.U_R * n0[:2]), 0.0])  # 上の辺の端の角
    pa = p0 - L.ARM_W * n0  # 腕の内側の輪郭の始点
    return pa, t0, n0


def finger_plate():
    from build123d import Plane, Vector, extrude

    import lever2 as L

    pa, t0, n0 = frame()
    f, _ = outline()
    # 局所 x = u → t0、局所 y = w → +Z(中央は z = THICK/2)、局所 z(押し出し)→ -n0
    pl = Plane(origin=Vector(*(pa + [0, 0, L.THICK / 2])), x_dir=Vector(*t0), z_dir=Vector(*(-n0)))
    if (pl.y_dir - Vector(0, 0, 1)).length > 1e-9 and (pl.y_dir + Vector(0, 0, 1)).length > 1e-9:
        raise ValueError(f"unexpected plane y {pl.y_dir}")
    return extrude(pl.location * f, PLATE_T, dir=pl.z_dir)


def main():
    from ocp_vscode import Camera

    import lever2 as L
    from bope_claude_cad.viewer import show

    lv = L.lever2()
    fp = finger_plate()
    f, tp = outline()
    bb = fp.bounding_box()
    x = fp & lv
    print(f"finger plate: length {PLATE_L:g} (provisional), tip R {TIP_R:g} (width {2 * TIP_R:g}), narrow end {NARROW_W:g}, thickness {PLATE_T:g}; "
          f"semicircle ends (u, w) ({tp[0]:.4f}, ±{tp[1]:.4f}); outline area {f.area:.4f}; valid {fp.is_valid}, volume {fp.volume:.4f} (expected {f.area * PLATE_T:.4f}); "
          f"distance to the lever {fp.distance_to(lv):.2e}, overlap {x.volume if x is not None else 0:.2e}; "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(lv, fp, names=["lever2", "finger_plate"], colors=["#d4b060", "#c8c8c8"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
