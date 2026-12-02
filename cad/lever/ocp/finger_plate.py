"""レバー指板(単品、2026-12-03)。2レバー(lever2.py)の腕の付け根の下の内角(ビューアの lever2 の face6・face9)にはめる。

- face6: U の右端の面のうち腕の下に残った部分(辺に沿って 2 × 厚さ 3、法線は 10° 方向 t0)。
  face9: 腕の内側の輪郭(オフセット)の始まりの面(始点での向きは t0)。2 面の境の線は点 pa = 腕の内側の輪郭の始点(z = 0〜3)。
- 指板は平らな板、厚さ PLATE_T = 2(face6 の高さと同じ)。上の面が face9 に(pa の線で接し、その先は腕が上へ曲がるので離れる)、
  端の面が face6 に重なる。face9 を正面から見る向き(法線 -n0 の側から)で +X 側(t0 の向き)へ長さ PLATE_L = 50(暫定)。
- 正面から見た形は涙型: 遠い端は R TIP_R = 6 の半円(幅 12)、face6 の側の端は幅 NARROW_W = 3(レバーの厚さ、z = 0〜3)で face6 と同じ。
  2 つの端は、円に接する直線で結ぶ。

    uv run python cad/lever/ocp/finger_plate.py
表示は 2レバーと一緒。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PLATE_T, PLATE_L = 2.0, 50.0  # 長さは暫定
TIP_R = 6.0  # 遠い端の半円(涙の幅 12)
NARROW_W = 3.0  # face6 の側の端の幅(レバーの厚さ)


def outline():
    """正面から見た涙型(局所 (u, w): u は face6 から t0 の向き、w はレバーの厚さ方向で中央が 0)。"""
    from build123d import CenterArc, Face, Line, Wire

    c = PLATE_L - TIP_R  # 半円の中心の u
    h = NARROW_W / 2
    # (0, h) から円 (c, 0)・R に接する直線: 接点の角 φ(円の中心から見て、+w 側)
    d = math.hypot(c, h)
    phi = math.atan2(h, -c) - math.acos(TIP_R / d)  # 接点の向き(中心から)
    phi = math.atan2(math.sin(phi), math.cos(phi))
    tp = (c + TIP_R * math.cos(phi), TIP_R * math.sin(phi))
    if tp[1] < 0:  # 反対の解
        phi = math.atan2(h, -c) + math.acos(TIP_R / d)
        tp = (c + TIP_R * math.cos(phi), TIP_R * math.sin(phi))
    a0 = math.degrees(math.atan2(tp[1], tp[0] - c))
    w = Wire([
        Line((0, -h), (0, h)),
        Line((0, h), tp),
        CenterArc((c, 0), TIP_R, a0, -2 * a0),  # 上の接点 → 下の接点(+u の側を回る)
        Line((tp[0], -tp[1]), (0, -h)),
    ])
    return Face(w), tp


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
          f"tangent point (u, w) ({tp[0]:.4f}, {tp[1]:.4f}); outline area {f.area:.4f}; valid {fp.is_valid}, volume {fp.volume:.4f} (expected {f.area * PLATE_T:.4f}); "
          f"distance to the lever {fp.distance_to(lv):.2e}, overlap {x.volume if x is not None else 0:.2e}; "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(lv, fp, names=["lever2", "finger_plate"], colors=["#d4b060", "#c8c8c8"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
