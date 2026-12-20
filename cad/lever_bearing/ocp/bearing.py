"""レバーのベアリング(2026-12-06、基本形状として確定)。レバーと植込の回転子をつなぐ部品。まず単品。

出発点: φ5(BALL_D、4 → 5)の球を、Z に垂直な 2 つの面で、上下の頂点からそれぞれ CUT = 0.5 の位置で切ったもの
(z = ±(2.5 - 0.5) = ±2、厚さ 4)。球の中心が原点。
外輪(outer): それを囲む φ7(OUTER_D)の球を z = ±1(OUTER_H)で切り、内側の φ5 の球を抜いたもの(内側の球面で内球と接する)。
  2026-12-06: φ8・±1.5 → φ6・±1 → φ7(内球 φ5 に合わせて)→ 厚さ 2.5(±1.25)。
  X 方向から見て、(y0 + 1 = 3.4495, ±1.25) から Y 軸に対して 30° の線で、軸の根元の角を切る(chamfer_cut。始点は 2026-12-06 に y0 から +1)。
  始点より手前(y0〜3.4495)の軸は、外輪と同じ厚さ ±1.25 で切る。
  軸(rod): +Y へ φ5(ROD_D)の円柱を y = ROD_END まで(軸は Y 軸)。根元は平らで、X 方向から見て φ7 の円に接する位置
    (y = √(3.5² - 2.5²) = 2.4495。根元の円が φ7 の球面に乗る)。外輪と一体。
    球面へなめらかにつなぐ首は、一旦なし(2026-12-06)。

    uv run python cad/lever_bearing/ocp/bearing.py
"""

from __future__ import annotations

BALL_D = 5.0  # 4 → 5(2026-12-06)
CUT = 0.5  # 上下の頂点から切る位置まで
BALL_H = BALL_D / 2 - CUT  # 内球の切り口の z(±)= 2
OUTER_D = 7.0  # 8 → 6 → 7(2026-12-06)
OUTER_H = 1.25  # 外輪を切る面の z(±)。厚さ 2 → 2.5(2026-12-06)
CHAMFER_DEG = 30.0  # X 方向から見た、外輪と軸の境界を切る線の角度(Y 軸から)
CHAMFER_SHIFT = 1.0  # 切る線の始点を、軸の根元 y0 から +Y へずらす量(2026-12-06)
ROD_D = 5.0  # 3 → 5(2026-12-06)
ROD_FLAT_W = 4.0  # 軸(⌀5)の二面カット: z = ±ROD_FLAT_W/2(球の中心から ±2)。外輪(±OUTER_H)はそのまま(2026-12-18 に a103 の第 4 で始め、
# 2026-12-20 ユーザー指示「レバーベアリングは共通で使う部品なので、個別化しない。」で全部のベアリングの基本形状に)
ROD_END = 12.0  # 軸の先端の y(球の中心から。10 → 15 → 12、2026-12-06。端面は後で変えるかもしれない)


def bearing():
    from build123d import Box, Sphere

    r = BALL_D / 2
    h = r - CUT  # 切る面の z(±)
    return Sphere(r) & Box(BALL_D, BALL_D, 2 * h)


def rod_start():
    """軸の平らな根元の y。X 方向から見て、根元の角(z = ±ROD_D/2)が φ7 の円に接する(根元の円が φ7 の球面に乗る)。"""
    import math

    return math.sqrt((OUTER_D / 2) ** 2 - (ROD_D / 2) ** 2)


def outer():
    from build123d import Box, Sphere

    from build123d import Align, Cylinder, Pos, Rot

    ring = Sphere(OUTER_D / 2) & Box(OUTER_D, OUTER_D, 2 * OUTER_H)
    y0 = rod_start()
    rod = Pos(0, y0, 0) * Rot(-90, 0, 0) * Cylinder(ROD_D / 2, ROD_END - y0, align=(Align.CENTER, Align.CENTER, Align.MIN))  # Z → +Y、y = y0〜ROD_END
    return ((ring + rod) - Sphere(BALL_D / 2) - chamfer_cut()) & Box(2 * ROD_END + OUTER_D, 2 * ROD_END + OUTER_D, ROD_FLAT_W)  # 軸の二面カット


def chamfer_cut():
    """X 方向から見て、始点より手前は z = ±OUTER_H で、(軸の根元 y0 + CHAMFER_SHIFT, ±OUTER_H) から、Y 軸に対して CHAMFER_DEG の線より外を切る(X 方向に押し出した形)。"""
    import math

    from build123d import Plane, Polygon, extrude

    y0, h, t = rod_start() + CHAMFER_SHIFT, OUTER_H, math.tan(math.radians(CHAMFER_DEG))
    y1, big = ROD_END + 5, 50.0
    out = None
    for sgn in (1, -1):
        ya = -OUTER_D  # 線の始点より手前(軸の根元を含む)は、厚さ ±OUTER_H で切る
        pts = [(ya, sgn * h), (y0, sgn * h), (y1, sgn * (h + (y1 - y0) * t)), (y1, sgn * big), (ya, sgn * big)]
        prof = Plane.YZ * Polygon(*pts, align=None)  # YZ 面(局所 x = Y、y = Z)
        c = extrude(prof, big, both=True)  # X の両側へ(輪郭の向きによらない)
        out = c if out is None else out + c
    return out


def main():
    import math

    from ocp_vscode import Camera

    from claude_cad.viewer import show

    b = bearing()
    r, h = BALL_D / 2, BALL_D / 2 - CUT
    exp = math.pi * (2 * h * r * r - 2 * h**3 / 3)  # 球の帯の体積
    bb = b.bounding_box()
    print(f"bearing: valid {b.is_valid}、体積 {b.volume:.4f}(計算 {exp:.4f})、外形 z {bb.min.Z:.3f}〜{bb.max.Z:.3f}、"
          f"切り口の円の径 {2 * math.sqrt(r * r - h * h):.4f}")
    o = outer()
    R = OUTER_D / 2
    H = OUTER_H
    exp_ring = math.pi * (2 * H * R * R - 2 * H**3 / 3) - math.pi * (2 * H * r * r - 2 * H**3 / 3)
    bo = o.bounding_box()
    print(f"outer: valid {o.is_valid}、体積 {o.volume:.4f}(外輪だけの計算 {exp_ring:.4f})、solid {len(o.solids())}、外形 x {bo.min.X:.3f}〜{bo.max.X:.3f}、z {bo.min.Z:.3f}〜{bo.max.Z:.3f}、"
          f"y {bo.min.Y:.3f}〜{bo.max.Y:.3f}、上下の面の外径 {2 * math.sqrt(R * R - H * H):.4f}・内径 {2 * math.sqrt(r * r - H * H):.4f}、内球との重なり {(o & b).volume:.2e}")
    show(b, o, names=["bearing", "bearing_outer"], colors=["#c8c8c8", "#d4b060"], alphas=[1.0, 0.6], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
