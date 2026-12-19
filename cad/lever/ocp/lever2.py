"""2レバー(単品、2026-12-03)。

断面(XY 平面。厚さ THICK = 3 は Z に押し出す):
- 横にした U 字(⊂ の形で +X に開く)の中を埋めた形: 左端は R U_R = 4 の半円(中心が原点)、そこから上下の辺がまっすぐ U_STRAIGHT = 6。
  開いた側(右端 x = 6)はまっすぐ閉じる(このあと続きの形をつなぐ)。
- 全体を水平(+X)から TILT = 10° 傾ける(原点まわりに反時計回り)。
- R の中心(原点)に φ HOLE_D = 5 の通し孔(軸 Z)(2026-12-03)。
- 腕(2026-12-03): U の上の辺(傾けたあと、ビューアの edge5。向き 10°)の端の角(edge4、(5.214, 4.981))から、+Y へ ARM_DROP = 60
  下ろす S 字のカーブ(x は始点と同じ)。上の辺に G2 でつなぎ(曲率 0)、下の端では向きが +Y。
  カーブは 5 次ベジェ: 始点側の 3 点を上の辺の延長線上(間隔 ARM_A = 6、曲げを早く始める)、Q3 は自由(始点からの位置 ARM_Q3)、
  Q4 は終点から -Y へ ARM_B。ARM_B・ARM_Q3 は、左へ曲がる山と右へ曲がる山の曲率がそろい(S に見える)、その最大が最小になるよう探した値:
  曲げ半径は左・右とも 17.43、変曲点は始点から y + 40.3、右へのふくらみ 16.88(y + 18.9)、終点の曲率 -0.057。
  (最初は終点も曲率 0 の対称な作り方で a = 19.5・b = 5.5、最小 R 9.80 → 曲げが遅く S に見えにくいので変えた)
  付け根の直線(2026-12-03): 角から t0 の向きに ARM_STRAIGHT = 5 まっすぐ進んでから(腕の下の面が指板の上の面に 5 接する)、S 字が始まる。
  終点は前と同じ(角の x、+Y へ 60)。ARM_B・ARM_Q3(ベジェの始点から)は同じ決め方で探し直した: 曲げ半径は左・右とも 15.97、
  右へのふくらみ 20.68(角から)、終点の曲率 -0.063。(直線なしのときは R 17.43、ふくらみ 16.87)
  腕の幅 ARM_W = 6(3 → 4 → 6): カーブから進む向きの右側(U の内側の側)へ ARM_W ずらした線(OCC のオフセット)との間。
  始点では U の右端の辺の上側 ARM_W につながる。
  終点を +X へ ARM_SHIFT = 10 ずらした(2026-12-06。組立で先端の突起の軸の y を +10): 同じ決め方で探し直し(cad/lever/tools/fit_arm.py)、
  ARM_B 22.1560・ARM_Q3 (37.5675, 21.2804)、曲げ半径は左・右とも 18.89、終点の曲率 -0.053。
  ARM_DROP 60 → 60.3188799(2026-12-06)→ 60.8188799(2026-12-12、回転子の腕の先のボス +0.5 で玉が z 71.5 に。突起の軸 z 69.8 → 70.3。以前の決め方: 組立で突起の軸 z = 69.8: ローターの回転の両端で連絡棒の傾きの平均が 0 になる z を 0.1 刻みに丸めた。
  cad/lever_bearing/tools/link_motion.py)。探し直して ARM_B 22.2650・ARM_Q3 (37.7630, 21.2875)、曲げ半径 18.96。
- 腕の +Y 側の先端(2026-12-03): 幅 6 の端(y = 64.981、向き +Y に垂直)に、半径 TIP_R = 3 の半円を +Y へ足す(中心は端の中点)。
- 第 1・3 植込のレバーも同じ形で、先端の突起の高さと向き(+Z / -Z)だけ変える(lever2(boss_h, boss_side)、lever_assy.LEVERS)。
- 先端の突起(2026-12-03): 半円の中心を軸に、外径 BOSS_D = 5 の円柱を z = THICK の面から +Z へ高さ BOSS_H(2 → 3.5710678、2026-12-06)。

    uv run python cad/lever/ocp/lever2.py
"""

from __future__ import annotations

THICK = 3.0
U_R, U_STRAIGHT = 4.0, 6.0  # R: 3 → 4、直線: 3 → 6(2026-12-03)
TILT = 10.0
HOLE_D = 5.0  # R の中心の孔
ARM_DROP, ARM_W = 60.8188799, 6.0  # 腕: +Y へ下ろす量(60 → 59.924924 → 60.3188799、2026-12-06 → 60.8188799、2026-12-12 回転子のボス +0.5。組立で突起の軸 z = 70.3(前は 69.8): cad/lever_bearing/tools/link_motion.py solve)、幅(3 → 4 → 6)
ARM_SHIFT = 10.0  # 腕の終点の x を、角の x から +X へずらす量(2026-12-06。組立では先端の突起の軸の y が +10)
ARM_STRAIGHT = 5.0  # 腕の付け根の直線(指板と接する長さ、2026-12-03)
ARM_A, ARM_B = 6.0, 22.2650  # ベジェの制御点の間隔(始点側 Q1・Q2、終点側 Q4)。ARM_B・ARM_Q3 は cad/lever/tools/fit_arm.py で探す
ARM_Q3 = (37.7630, 21.2875)  # Q3 の、ベジェの始点からの位置(2026-12-06、終点を +X へ 10 ずらし、ARM_DROP を 60.3188799 にして探し直した。前は 23.5415・(38.4508, 25.8042))
ARM_CTRL7 = None  # 腕のカーブを 7 次ベジェにする (a, b, Q3, Q4)(arm_curve)。None = 5 次(model202611)。model_a103 は上書きする(2026-12-17)
ARM_ARCS = None  # (R1, R2): 腕のカーブをベジェの代わりに 円弧 R1(左)+ 直線 + 円弧 R2(右)にする(arc_line_arc)。None = ベジェ(model202611)。model_a103 は上書きする(2026-12-19)
ARM_TOP_STRAIGHT = 0.0  # 腕の先端の手前の直線(終点から −Y、組立では先端の突起から −Z)。0 = なし(model202611)。model_a103 は上書きする(2026-12-17)
TIP_R = 3.0  # 腕の先端の半円
BOSS_D, BOSS_H = 5.0, 3.5  # 先端の R の中心の突起(+Z 側、2026-12-03)。高さ 2 → 3.5710678 → 3.5(2026-12-06、第 1〜3 のレバーで統一)


def section():
    """断面の面(傾ける前)。"""
    from build123d import CenterArc, Circle, Face, Line, Wire

    r, s = U_R, U_STRAIGHT
    return Face(Wire([CenterArc((0, 0), r, 90, 180), Line((0, -r), (s, -r)), Line((s, -r), (s, r)), Line((s, r), (0, r))])) - Circle(HOLE_D / 2)


def arm_curve():
    """腕の上の輪郭のカーブ(傾けたあとの座標、XY): 5 次ベジェの制御点の並び。始点は角 p0 から t0 へ ARM_STRAIGHT 進んだ点。"""
    import math

    import numpy as np

    th = math.radians(TILT)
    t0 = np.array([math.cos(th), math.sin(th)])
    p0 = U_STRAIGHT * t0 + U_R * np.array([-math.sin(th), math.cos(th)])  # 上の辺の端の角
    p5 = p0 + np.array([ARM_SHIFT, ARM_DROP - ARM_TOP_STRAIGHT])  # ベジェの終点(x は角 p0 から ARM_SHIFT。その先に直線 ARM_TOP_STRAIGHT)
    t5 = np.array([0.0, 1.0])
    ps = p0 + ARM_STRAIGHT * t0  # 直線の終わり = カーブの始まり
    if ARM_CTRL7 is not None:  # 7 次(2026-12-17、model_a103): 始点側 2 点は付け根の直線の延長(間隔 a)、終点側 2 点は先端の直線の延長(間隔 b)、中の 2 点は始点から
        a, b, q3, q4 = ARM_CTRL7
        return [ps, ps + a * t0, ps + 2 * a * t0, ps + np.array(q3), ps + np.array(q4), p5 - 2 * b * t5, p5 - b * t5, p5]
    return [ps, ps + ARM_A * t0, ps + 2 * ARM_A * t0, ps + np.array(ARM_Q3), p5 - ARM_B * t5, p5]


def arc_line_arc():
    """ARM_ARCS = (R1, R2) のとき、ベジェ(arm_curve)と同じ始点・始点の向き・終点・終点の向き(+Y)で、
    円弧 R1(左回り)→ 接する直線 → 円弧 R2(右回り)の S 字の edge の並び(2026-12-19、model_a103: OCC のオフセットが円弧と直線になり、面が細かく分かれない)。"""
    import math

    import numpy as np
    from build123d import Line, ThreePointArc

    P = arm_curve()
    ps, pe = np.array(P[0]), np.array(P[-1])
    t0 = (np.array(P[1]) - ps) / np.linalg.norm(np.array(P[1]) - ps)
    t5 = np.array([0.0, 1.0])
    left = lambda t: np.array([-t[1], t[0]])  # noqa: E731
    r1, r2 = ARM_ARCS[0], -ARM_ARCS[1]  # 符号つき(+ = 左回り、中心は進む向きの左)
    c1, c2 = ps + r1 * left(t0), pe + r2 * left(t5)
    d = c2 - c1
    dr = r2 - r1
    a = math.sqrt(d @ d - dr * dr)
    th = math.atan2(d[1], d[0]) - math.atan2(dr, a)
    tl = np.array([math.cos(th), math.sin(th)])
    q1, q2 = c1 - r1 * left(tl), c2 - r2 * left(tl)

    def arc(c, r, pa, pb):
        a0, a1 = math.atan2(*(pa - c)[::-1]), math.atan2(*(pb - c)[::-1])
        if r > 0:
            while a1 < a0:
                a1 += 2 * math.pi
        else:
            while a1 > a0:
                a1 -= 2 * math.pi
        am = (a0 + a1) / 2
        return ThreePointArc(tuple(pa), tuple(c + abs(r) * np.array([math.cos(am), math.sin(am)])), tuple(pb))

    return [arc(c1, r1, ps, q1), Line(tuple(q1), tuple(q2)), arc(c2, r2, q2, pe)]


def top_wire():
    """腕の上の輪郭: ベジェ(arm_curve)と、その先の直線 ARM_TOP_STRAIGHT(+Y、0 ならなし)。ARM_ARCS があればベジェの代わりに円弧 + 直線 + 円弧。"""
    from build123d import Bezier, Line, Wire

    if ARM_ARCS is not None:
        es = arc_line_arc()
        if not ARM_TOP_STRAIGHT:
            return Wire(es)
        e = es[-1].position_at(1)
        return Wire(es + [Line(e, (e.X, e.Y + ARM_TOP_STRAIGHT))])
    b = Bezier(*[(x, y) for x, y in arm_curve()])
    if not ARM_TOP_STRAIGHT:
        return Wire([b])
    e = b.position_at(1)
    return Wire([b, Line(e, (e.X, e.Y + ARM_TOP_STRAIGHT))])


def arm_face():
    """腕の断面(XY)。付け根の直線(長さ ARM_STRAIGHT、幅 ARM_W)+ 上の輪郭のベジェと、それを進む向きの右側へ ARM_W ずらした線(OCC のオフセット)の間。"""
    from build123d import Bezier, Face, Line, Side, ThreePointArc, Wire

    import math

    th = math.radians(TILT)
    p0 = (U_STRAIGHT * math.cos(th) - U_R * math.sin(th), U_STRAIGHT * math.sin(th) + U_R * math.cos(th))  # 上の辺の端の角
    q0 = (p0[0] + ARM_W * math.sin(th), p0[1] - ARM_W * math.cos(th))  # その ARM_W 内側(U の右端の辺の上)
    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)  # 始点側 → 終点側の向き
    a, b = top.position_at(0), top.position_at(1)
    pa, pb = inner.position_at(0), inner.position_at(1)
    m = (b + pb) / 2  # 先端の中点
    t = top.tangent_at(1)  # 先端の向き(+Y)
    tip = ThreePointArc(b, m + TIP_R * t, pb)  # 半径 TIP_R(= 幅の半分)の半円
    edges = [Line(p0, a), *top.edges(), tip] + list(reversed(inner.edges())) + [Line(pa, q0), Line(q0, p0)]
    return Face(Wire(edges))


def tip_centre():
    """腕の先端の半円(R TIP_R)の中心(XY)。"""
    from build123d import Bezier, Side

    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)
    return (top.position_at(1) + inner.position_at(1)) / 2


def lever_face():
    """U 字と腕を 1 つの輪郭にした断面(XY、傾けたあと、孔あき)。U と腕を別々に押し出して融合すると、融合した形は正しくても、
    動かす(Location を掛ける)と BRepCheck で不正になった(2026-12-05)ので、1 枚の面にして 1 回で押し出す。
    U の上の辺と腕の付け根の直線は同じ直線なので 1 本にする。"""
    import math

    from build123d import Bezier, Circle, Face, Line, Side, ThreePointArc, Wire

    th = math.radians(TILT)

    def rot(x, y):
        return (x * math.cos(th) - y * math.sin(th), x * math.sin(th) + y * math.cos(th))

    r, s = U_R, U_STRAIGHT
    tl, bl, br, lm = rot(0, r), rot(0, -r), rot(s, -r), rot(-r, 0)
    q0 = rot(s, r - ARM_W)  # 腕の内側の付け根(U の右端の辺の上)
    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)
    a, b = top.position_at(0), top.position_at(1)
    pa, pb = inner.position_at(0), inner.position_at(1)
    m = (b + pb) / 2
    tip = ThreePointArc(b, m + TIP_R * top.tangent_at(1), pb)
    edges = ([Line(tl, a), *top.edges(), tip] + list(reversed(inner.edges()))
             + [Line(pa, q0), Line(q0, br), Line(br, bl), ThreePointArc(bl, lm, tl)])
    return Face(Wire(edges)) - Circle(HOLE_D / 2)


def lever2(boss_h=BOSS_H, boss_side=1):
    """boss_h: 先端の突起の高さ。boss_side: +1 なら z = THICK の面から +Z へ、-1 なら z = 0 の面から -Z へ(2026-12-06、第 1・3 のレバー用)。"""
    from build123d import Align, Cylinder, Pos, extrude

    out = extrude(lever_face(), THICK, dir=(0, 0, 1))
    m = tip_centre()
    if boss_side > 0:
        boss = Pos(m.X, m.Y, THICK) * Cylinder(BOSS_D / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    else:
        boss = Pos(m.X, m.Y, 0) * Cylinder(BOSS_D / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MAX))
    out = out + boss  # 先端の突起
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    import math

    from ocp_vscode import Camera

    from claude_cad.viewer import show

    lv = lever2()
    bb = lv.bounding_box()
    import numpy as np
    from build123d import Bezier

    q = arm_curve()
    top = Bezier(*[tuple(p) for p in q])
    us = np.linspace(0, 1, 401)
    from math import comb

    def der(k):
        D = np.array(q)
        for _ in range(k):
            D = (len(D) - 1) * (D[1:] - D[:-1])
        m = len(D) - 1
        return np.array([sum(comb(m, i) * t**i * (1 - t) ** (m - i) * D[i] for i in range(m + 1)) for t in us])

    d1, d2 = der(1), der(2)
    k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
    print(f"arm: start {np.round(q[0], 4).tolist()}, end {np.round(q[-1], 4).tolist()}, top curve length {top.length:.3f}, "
          f"curvature start {k[0]:.2e} end {k[-1]:.2e}, max |k| {abs(k).max():.5f} (min R {1 / abs(k).max():.3f}), width {ARM_W:g}")
    arm = arm_face()
    expected = (math.pi * U_R**2 / 2 + 2 * U_R * U_STRAIGHT - math.pi * (HOLE_D / 2) ** 2 + arm.area) * THICK + math.pi * (BOSS_D / 2) ** 2 * BOSS_H
    print(f"lever2: U R {U_R:g}, straight {U_STRAIGHT:g}, tilt {TILT:g} deg, thickness {THICK:g}; valid {lv.is_valid}, volume {lv.volume:.4f} (expected {expected:.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(lv, names=["lever2"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
